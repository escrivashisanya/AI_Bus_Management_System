# 🚌 SuperMetro Kenya — AI-Powered Matatu Booking System

A full-stack Django web application for booking public transport (matatus) in Kenya, with M-Pesa STK Push integration, AI-powered scheduling assistant, and a complete admin panel.

---

## 📁 Project Structure

```
supermetro/
├── manage.py
├── requirements.txt
├── supermetro_project/
│   ├── settings.py          # Django settings (configure API keys here)
│   ├── urls.py              # Root URL config
│   └── wsgi.py
├── metro/
│   ├── models.py            # Route, Matatu, Schedule, Booking, MPesaTransaction
│   ├── views.py             # All views + API endpoints
│   ├── urls.py              # App URL patterns
│   ├── forms.py             # Django forms
│   ├── admin.py             # Django admin registrations
│   └── management/
│       └── commands/
│           └── seed_data.py # Sample data seeder
└── templates/
    └── metro/
        ├── base.html               # Public base layout
        ├── index.html              # Landing page
        ├── book_ride.html          # Booking form + M-Pesa payment
        ├── schedule.html           # Live schedule + AI assistant
        ├── booking_success.html    # Booking confirmation
        ├── admin_base.html         # Admin sidebar layout
        ├── admin_login.html        # Admin login
        ├── admin_dashboard.html    # Dashboard with stats
        ├── admin_bookings.html     # Bookings list
        ├── admin_booking_detail.html
        ├── admin_schedules.html    # Schedule management
        ├── admin_schedule_form.html
        ├── admin_routes.html       # Route management
        ├── admin_route_form.html
        └── admin_matatus.html      # Fleet management
```

---

## ⚙️ Setup Instructions

### 1. Create and activate virtual environment

```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure API Keys in `supermetro_project/settings.py`

```python
# M-Pesa Daraja API (Safaricom)
MPESA_CONSUMER_KEY = 'your_consumer_key'
MPESA_CONSUMER_SECRET = 'your_consumer_secret'
MPESA_SHORTCODE = '174379'  # Your paybill/till number
MPESA_PASSKEY = 'your_passkey'
MPESA_CALLBACK_URL = 'https://yourdomain.com/mpesa/callback/'
MPESA_ENV = 'sandbox'  # Change to 'production' for live

# Claude AI (Anthropic) — for AI schedule assistant
ANTHROPIC_API_KEY = 'your_anthropic_api_key'
```

> **M-Pesa Daraja API**: Register at https://developer.safaricom.co.ke  
> **Anthropic API**: Get key at https://console.anthropic.com

### 4. Run database migrations

```bash
python manage.py makemigrations
python manage.py migrate
```

### 5. Seed sample data

```bash
python manage.py seed_data
```
This creates sample routes, matatus, schedules and an admin user.

### 6. Run the development server

```bash
python manage.py runserver
```

---

## 🔗 Pages & URLs

| Page | URL |
|------|-----|
| Landing Page | `http://127.0.0.1:8000/` |
| Book a Ride | `http://127.0.0.1:8000/book/` |
| Live Schedule + AI | `http://127.0.0.1:8000/schedule/` |
| Admin Login | `http://127.0.0.1:8000/admin-panel/login/` |
| Admin Dashboard | `http://127.0.0.1:8000/admin-panel/dashboard/` |
| Admin Bookings | `http://127.0.0.1:8000/admin-panel/bookings/` |
| Admin Schedules | `http://127.0.0.1:8000/admin-panel/schedules/` |
| Admin Routes | `http://127.0.0.1:8000/admin-panel/routes/` |
| Admin Matatus | `http://127.0.0.1:8000/admin-panel/matatus/` |

**Admin credentials (after seeding):**
- Username: `admin`
- Password: `admin123`

---

## 💳 M-Pesa Integration (How It Works)

1. Passenger fills in booking form and clicks "Pay with M-Pesa"
2. Backend calls `views.initiate_payment()` which calls Safaricom Daraja STK Push API
3. Customer receives a payment prompt on their phone
4. Customer enters M-Pesa PIN to confirm
5. Safaricom sends a callback to `/mpesa/callback/`
6. Booking status updates to "Confirmed" automatically
7. Frontend polls `/api/check-payment-status/` every 5 seconds to show live update

**For demo/development**: Without real API keys, the system runs in demo mode — bookings are created and you see the simulated STK prompt flow.

---

## 🤖 AI Schedule Assistant

The schedule page includes a Claude-powered chat assistant that:
- Tells you the next available matatu for your route
- Helps you find the best departure time
- Answers general transport questions
- Uses real-time schedule data from the database

Without an Anthropic API key, it falls back to database-based automatic responses.

---

## 🗄️ Database Models

| Model | Description |
|-------|-------------|
| `Route` | Origin, destination, fare, distance |
| `Matatu` | Vehicle plate, driver, capacity, assigned route |
| `Schedule` | Departure/arrival times for each matatu |
| `Booking` | Passenger details, route, payment status |
| `MPesaTransaction` | STK push logs and M-Pesa receipts |

---

## 🚀 Deployment Notes

For production:
1. Set `DEBUG = False` in settings
2. Set `ALLOWED_HOSTS = ['yourdomain.com']`
3. Use a proper database (PostgreSQL recommended)
4. Collect static files: `python manage.py collectstatic`
5. Use Gunicorn: `gunicorn supermetro_project.wsgi:application`
6. Set `MPESA_ENV = 'production'` and update callback URL
7. Generate a strong `SECRET_KEY`
