from django import forms
from .models import Booking, Schedule, Route, Matatu


class BookingForm(forms.ModelForm):
    class Meta:
        model = Booking
        fields = ['passenger_name', 'passenger_phone', 'passenger_email',
                  'id_number', 'route', 'travel_date', 'num_passengers']
        widgets = {
            'travel_date': forms.DateInput(attrs={'type': 'date'}),
        }


class ScheduleForm(forms.ModelForm):
    class Meta:
        model = Schedule
        fields = ['matatu', 'route', 'departure_time', 'arrival_time',
                  'day_type', 'available_seats', 'is_active', 'notes']
        widgets = {
            'departure_time': forms.TimeInput(attrs={'type': 'time'}),
            'arrival_time': forms.TimeInput(attrs={'type': 'time'}),
            'notes': forms.Textarea(attrs={'rows': 3}),
        }


class RouteForm(forms.ModelForm):
    class Meta:
        model = Route
        fields = ['name', 'origin', 'destination', 'via', 'distance_km', 'fare', 'is_active']


class MatatuForm(forms.ModelForm):
    class Meta:
        model = Matatu
        fields = ['plate_number', 'route', 'capacity', 'status', 'driver_name', 'driver_phone']
