import json
import base64
import requests
from datetime import datetime, date
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.conf import settings
from django.db.models import Count, Sum, Q
from .models import Route, Matatu, Schedule, Booking, MPesaTransaction
from .forms import BookingForm, ScheduleForm, RouteForm, MatatuForm
import openai
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json

openai.api_key = "YOUR_API_KEY"

# ─── PUBLIC VIEWS ─────────────────────────────────────────────────────────────

def index(request):
    routes = Route.objects.filter(is_active=True)[:6]
    total_bookings = Booking.objects.filter(status='confirmed').count()
    total_routes = Route.objects.filter(is_active=True).count()
    context = {
        'routes': routes,
        'total_bookings': total_bookings,
        'total_routes': total_routes,
    }
    return render(request, 'metro/index.html', context)


def book_ride(request):
    routes = Route.objects.filter(is_active=True)
    today = date.today().isoformat()
    context = {
        'routes': routes,
        'today': today,
    }
    return render(request, 'metro/book_ride.html', context)


def schedule(request):
    routes = Route.objects.filter(is_active=True)
    selected_route_id = request.GET.get('route')
    selected_day = request.GET.get('day', 'daily')
    schedules = []

    if selected_route_id:
        schedules = Schedule.objects.filter(
            route_id=selected_route_id,
            is_active=True
        ).select_related('matatu', 'route').order_by('departure_time')

    context = {
        'routes': routes,
        'schedules': schedules,
        'selected_route_id': selected_route_id,
        'selected_day': selected_day,
    }
    return render(request, 'metro/schedule.html', context)


def booking_success(request, ref):
    booking = get_object_or_404(Booking, booking_reference=ref)
    return render(request, 'metro/booking_success.html', {'booking': booking})


# ─── API ENDPOINTS ─────────────────────────────────────────────────────────────

def get_schedules_api(request):
    route_id = request.GET.get('route_id')
    travel_date = request.GET.get('date')

    if not route_id:
        return JsonResponse({'error': 'Route ID required'}, status=400)

    schedules = Schedule.objects.filter(
        route_id=route_id,
        is_active=True,
        available_seats__gt=0
    ).select_related('matatu').order_by('departure_time')

    data = []
    for s in schedules:
        data.append({
            'id': s.id,
            'departure': s.departure_time.strftime('%H:%M'),
            'arrival': s.arrival_time.strftime('%H:%M'),
            'matatu': s.matatu.plate_number,
            'seats': s.available_seats,
            'day_type': s.get_day_type_display(),
        })

    route = Route.objects.get(id=route_id)
    return JsonResponse({
        'schedules': data,
        'route': {
            'name': str(route),
            'fare': str(route.fare),
            'origin': route.origin,
            'destination': route.destination,
        }
    })


def _get_mpesa_token():
    """Get OAuth token from Safaricom Daraja API"""
    consumer_key = settings.MPESA_CONSUMER_KEY
    consumer_secret = settings.MPESA_CONSUMER_SECRET

    if settings.MPESA_ENV == 'sandbox':
        url = 'https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials'
    else:
        url = 'https://api.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials'

    credentials = base64.b64encode(f"{consumer_key}:{consumer_secret}".encode()).decode()
    headers = {'Authorization': f'Basic {credentials}'}

    try:
        response = requests.get(url, headers=headers, timeout=30)
        return response.json().get('access_token')
    except Exception as e:
        return None


def _stk_push(phone, amount, booking_ref, description):
    """Initiate M-Pesa STK Push"""
    token = _get_mpesa_token()
    if not token:
        return {'success': False, 'error': 'Could not authenticate with M-Pesa'}

    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    shortcode = settings.MPESA_SHORTCODE
    passkey = settings.MPESA_PASSKEY
    password = base64.b64encode(f"{shortcode}{passkey}{timestamp}".encode()).decode()

    if settings.MPESA_ENV == 'sandbox':
        url = 'https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest'
    else:
        url = 'https://api.safaricom.co.ke/mpesa/stkpush/v1/processrequest'

    # Format phone: remove + and ensure starts with 254
    phone = phone.replace('+', '').replace(' ', '')
    if phone.startswith('0'):
        phone = '254' + phone[1:]
    if not phone.startswith('254'):
        phone = '254' + phone

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": int(amount),
        "PartyA": phone,
        "PartyB": shortcode,
        "PhoneNumber": phone,
        "CallBackURL": settings.MPESA_CALLBACK_URL,
        "AccountReference": booking_ref,
        "TransactionDesc": description,
    }

    headers = {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json',
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        data = response.json()
        if data.get('ResponseCode') == '0':
            return {
                'success': True,
                'checkout_request_id': data.get('CheckoutRequestID'),
                'merchant_request_id': data.get('MerchantRequestID'),
            }
        return {'success': False, 'error': data.get('errorMessage', 'STK push failed')}
    except Exception as e:
        return {'success': False, 'error': str(e)}


@require_POST
def initiate_payment(request):
    try:
        data = json.loads(request.body)
        route_id = data.get('route_id')
        schedule_id = data.get('schedule_id')
        passenger_name = data.get('passenger_name')
        passenger_phone = data.get('passenger_phone')
        passenger_email = data.get('passenger_email', '')
        id_number = data.get('id_number', '')
        travel_date = data.get('travel_date')
        num_passengers = int(data.get('num_passengers', 1))

        route = Route.objects.get(id=route_id)
        schedule_obj = Schedule.objects.get(id=schedule_id)

        total_fare = route.fare * num_passengers

        # Create pending booking
        booking = Booking.objects.create(
            passenger_name=passenger_name,
            passenger_phone=passenger_phone,
            passenger_email=passenger_email,
            id_number=id_number,
            route=route,
            schedule=schedule_obj,
            travel_date=travel_date,
            num_passengers=num_passengers,
            total_fare=total_fare,
            status='pending',
        )

        # Initiate STK push
        stk_result = _stk_push(
            phone=passenger_phone,
            amount=total_fare,
            booking_ref=booking.booking_reference,
            description=f"SuperMetro booking {booking.booking_reference}"
        )

        if stk_result['success']:
            # Record transaction
            MPesaTransaction.objects.create(
                booking=booking,
                merchant_request_id=stk_result.get('merchant_request_id', ''),
                checkout_request_id=stk_result.get('checkout_request_id', ''),
                amount=total_fare,
                phone_number=passenger_phone,
                status='initiated',
            )
            booking.mpesa_checkout_request_id = stk_result.get('checkout_request_id', '')
            booking.save()

            return JsonResponse({
                'success': True,
                'booking_ref': booking.booking_reference,
                'checkout_request_id': stk_result.get('checkout_request_id'),
                'amount': str(total_fare),
                'message': f'STK Push sent to {passenger_phone}. Enter your M-Pesa PIN to complete payment.',
            })
        else:
            # For demo: still create booking but mark payment issue
            return JsonResponse({
                'success': True,  # Demo mode - proceed anyway
                'booking_ref': booking.booking_reference,
                'demo_mode': True,
                'amount': str(total_fare),
                'message': f'[DEMO MODE] M-Pesa STK Push simulated for KES {total_fare}. Configure real API keys for live payments.',
            })

    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


def check_payment_status(request):
    booking_ref = request.GET.get('booking_ref')
    if not booking_ref:
        return JsonResponse({'error': 'Booking reference required'}, status=400)

    try:
        booking = Booking.objects.get(booking_reference=booking_ref)
        return JsonResponse({
            'status': booking.status,
            'booking_ref': booking.booking_reference,
            'passenger': booking.passenger_name,
            'route': str(booking.route),
            'date': booking.travel_date.isoformat(),
            'amount': str(booking.total_fare),
        })
    except Booking.DoesNotExist:
        return JsonResponse({'error': 'Booking not found'}, status=404)


@csrf_exempt
def mpesa_callback(request):
    """Handle M-Pesa STK Push callback"""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            stk_callback = data.get('Body', {}).get('stkCallback', {})
            result_code = stk_callback.get('ResultCode')
            checkout_request_id = stk_callback.get('CheckoutRequestID')

            try:
                transaction = MPesaTransaction.objects.get(
                    checkout_request_id=checkout_request_id
                )
                booking = transaction.booking

                if result_code == 0:
                    # Payment successful
                    items = stk_callback.get('CallbackMetadata', {}).get('Item', [])
                    receipt = next((i['Value'] for i in items if i['Name'] == 'MpesaReceiptNumber'), '')

                    transaction.status = 'success'
                    transaction.mpesa_receipt_number = receipt
                    transaction.result_code = str(result_code)
                    transaction.raw_response = data
                    transaction.save()

                    booking.status = 'confirmed'
                    booking.mpesa_transaction_id = receipt
                    booking.save()

                    # Update seat availability
                    schedule_obj = booking.schedule
                    if schedule_obj:
                        schedule_obj.available_seats = max(
                            0, schedule_obj.available_seats - booking.num_passengers
                        )
                        schedule_obj.save()
                else:
                    transaction.status = 'failed'
                    transaction.result_code = str(result_code)
                    transaction.result_description = stk_callback.get('ResultDesc', '')
                    transaction.raw_response = data
                    transaction.save()

                    booking.status = 'cancelled'
                    booking.save()

            except MPesaTransaction.DoesNotExist:
                pass

        except Exception as e:
            pass

    return JsonResponse({'ResultCode': 0, 'ResultDesc': 'Accepted'})


def ai_schedule_assistant(request):
    """AI-powered schedule assistant using Claude API"""
    query = request.GET.get('query', '')
    route_id = request.GET.get('route_id', '')

    if not query:
        return JsonResponse({'error': 'Query required'}, status=400)

    # Get schedule context
    schedule_context = ""
    if route_id:
        try:
            route = Route.objects.get(id=route_id)
            schedules = Schedule.objects.filter(
                route=route, is_active=True
            ).order_by('departure_time')

            schedule_lines = []
            for s in schedules:
                schedule_lines.append(
                    f"- Matatu {s.matatu.plate_number}: departs {s.departure_time.strftime('%H:%M')}, "
                    f"arrives {s.arrival_time.strftime('%H:%M')}, {s.available_seats} seats available"
                )
            schedule_context = f"\nRoute: {route}\nSchedules:\n" + "\n".join(schedule_lines)
        except Route.DoesNotExist:
            pass

    # All routes context
    all_routes = Route.objects.filter(is_active=True)
    routes_text = "\n".join([f"- {r.origin} to {r.destination} (KES {r.fare})" for r in all_routes])

    system_prompt = f"""You are SuperMetro's AI travel assistant for public transport in Kenya. 
You help passengers with route information, schedules, and travel advice.

Available routes:
{routes_text}
{schedule_context}

Current time in Nairobi: {datetime.now().strftime('%H:%M')}
Current date: {date.today().strftime('%A, %d %B %Y')}

Be helpful, concise, and specific. If asked about the next matatu, calculate based on current time.
Respond in 2-3 sentences max unless more detail is specifically requested.
Always be friendly and use Kenyan context (mention landmarks, areas, etc.)."""

    try:
        import anthropic
        client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        message = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=300,
            system=system_prompt,
            messages=[{"role": "user", "content": query}]
        )
        ai_response = message.content[0].text
    except Exception as e:
        # Fallback response if API key not configured
        now = datetime.now()
        if route_id:
            try:
                next_schedule = Schedule.objects.filter(
                    route_id=route_id,
                    is_active=True,
                    departure_time__gte=now.time()
                ).order_by('departure_time').first()
                if next_schedule:
                    ai_response = (
                        f"The next matatu ({next_schedule.matatu.plate_number}) departs at "
                        f"{next_schedule.departure_time.strftime('%H:%M')} with "
                        f"{next_schedule.available_seats} seats available. "
                        f"Configure your Anthropic API key for full AI assistance."
                    )
                else:
                    ai_response = "No more matatus scheduled for today on this route. Service resumes tomorrow from 5:30 AM."
            except:
                ai_response = "I can help you with schedule information once you select a route!"
        else:
            ai_response = "Please select a route and I'll help you find the best matatu for your journey!"

    return JsonResponse({'response': ai_response})


# ─── ADMIN PANEL VIEWS ─────────────────────────────────────────────────────────

def admin_login(request):
    if request.user.is_authenticated and request.user.is_staff:
        return redirect('admin_dashboard')

    error = None
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        user = authenticate(request, username=username, password=password)
        if user and user.is_staff:
            login(request, user)
            return redirect('admin_dashboard')
        else:
            error = 'Invalid credentials or insufficient permissions.'

    return render(request, 'metro/admin_login.html', {'error': error})


def admin_logout(request):
    logout(request)
    return redirect('admin_login')


@login_required
def admin_dashboard(request):
    total_bookings = Booking.objects.count()
    confirmed_bookings = Booking.objects.filter(status='confirmed').count()
    pending_bookings = Booking.objects.filter(status='pending').count()
    today_bookings = Booking.objects.filter(
        created_at__date=date.today()
    ).count()
    total_revenue = Booking.objects.filter(
        status='confirmed'
    ).aggregate(total=Sum('total_fare'))['total'] or 0

    recent_bookings = Booking.objects.select_related('route').order_by('-created_at')[:10]
    popular_routes = Route.objects.annotate(
        booking_count=Count('booking')
    ).order_by('-booking_count')[:5]

    context = {
        'total_bookings': total_bookings,
        'confirmed_bookings': confirmed_bookings,
        'pending_bookings': pending_bookings,
        'today_bookings': today_bookings,
        'total_revenue': total_revenue,
        'recent_bookings': recent_bookings,
        'popular_routes': popular_routes,
    }
    return render(request, 'metro/admin_dashboard.html', context)


@login_required
def admin_bookings(request):
    search = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    date_filter = request.GET.get('date', '')

    bookings = Booking.objects.select_related('route', 'schedule').order_by('-created_at')

    if search:
        bookings = bookings.filter(
            Q(booking_reference__icontains=search) |
            Q(passenger_name__icontains=search) |
            Q(passenger_phone__icontains=search)
        )
    if status_filter:
        bookings = bookings.filter(status=status_filter)
    if date_filter:
        bookings = bookings.filter(travel_date=date_filter)

    context = {
        'bookings': bookings,
        'search': search,
        'status_filter': status_filter,
        'date_filter': date_filter,
    }
    return render(request, 'metro/admin_bookings.html', context)


@login_required
def admin_booking_detail(request, pk):
    booking = get_object_or_404(Booking, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Booking.STATUS_CHOICES):
            booking.status = new_status
            booking.save()
            return redirect('admin_booking_detail', pk=pk)
    return render(request, 'metro/admin_booking_detail.html', {'booking': booking})


@login_required
def admin_schedules(request):
    schedules = Schedule.objects.select_related('matatu', 'route').order_by('route', 'departure_time')
    routes = Route.objects.filter(is_active=True)
    route_filter = request.GET.get('route', '')
    if route_filter:
        schedules = schedules.filter(route_id=route_filter)
    return render(request, 'metro/admin_schedules.html', {
        'schedules': schedules, 'routes': routes, 'route_filter': route_filter
    })


@login_required
def admin_schedule_add(request):
    form = ScheduleForm()
    if request.method == 'POST':
        form = ScheduleForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin_schedules')
    return render(request, 'metro/admin_schedule_form.html', {'form': form, 'action': 'Add'})


@login_required
def admin_schedule_edit(request, pk):
    schedule_obj = get_object_or_404(Schedule, pk=pk)
    form = ScheduleForm(instance=schedule_obj)
    if request.method == 'POST':
        form = ScheduleForm(request.POST, instance=schedule_obj)
        if form.is_valid():
            form.save()
            return redirect('admin_schedules')
    return render(request, 'metro/admin_schedule_form.html', {'form': form, 'action': 'Edit'})


@login_required
def admin_schedule_delete(request, pk):
    schedule_obj = get_object_or_404(Schedule, pk=pk)
    if request.method == 'POST':
        schedule_obj.delete()
        return redirect('admin_schedules')
    return render(request, 'metro/admin_schedule_confirm_delete.html', {'schedule': schedule_obj})


@login_required
def admin_routes(request):
    routes = Route.objects.annotate(booking_count=Count('booking')).order_by('origin')
    return render(request, 'metro/admin_routes.html', {'routes': routes})


@login_required
def admin_route_add(request):
    form = RouteForm()
    if request.method == 'POST':
        form = RouteForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin_routes')
    return render(request, 'metro/admin_route_form.html', {'form': form, 'action': 'Add'})


@login_required
def admin_route_edit(request, pk):
    route = get_object_or_404(Route, pk=pk)
    form = RouteForm(instance=route)
    if request.method == 'POST':
        form = RouteForm(request.POST, instance=route)
        if form.is_valid():
            form.save()
            return redirect('admin_routes')
    return render(request, 'metro/admin_route_form.html', {'form': form, 'action': 'Edit'})


@login_required
def admin_matatus(request):
    matatus = Matatu.objects.select_related('route').order_by('plate_number')
    form = MatatuForm()
    if request.method == 'POST':
        form = MatatuForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('admin_matatus')
    return render(request, 'metro/admin_matatus.html', {'matatus': matatus, 'form': form})



@csrf_exempt
def ai_chat(request):
    data = json.loads(request.body)
    message = data.get("message")

    response = openai.ChatCompletion.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an assistant for a bus transport system."},
            {"role": "user", "content": message}
        ]
    )

    reply = response.choices[0].message.content
    return JsonResponse({"reply": reply})
