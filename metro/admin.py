from django.contrib import admin
from .models import Route, Matatu, Schedule, Booking, MPesaTransaction


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ['name', 'origin', 'destination', 'fare', 'is_active']
    list_filter = ['is_active']
    search_fields = ['origin', 'destination']


@admin.register(Matatu)
class MatatuAdmin(admin.ModelAdmin):
    list_display = ['plate_number', 'route', 'driver_name', 'status', 'capacity']
    list_filter = ['status', 'route']


@admin.register(Schedule)
class ScheduleAdmin(admin.ModelAdmin):
    list_display = ['matatu', 'route', 'departure_time', 'arrival_time', 'day_type', 'available_seats', 'is_active']
    list_filter = ['is_active', 'day_type', 'route']


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ['booking_reference', 'passenger_name', 'passenger_phone', 'route', 'travel_date', 'status', 'total_fare']
    list_filter = ['status', 'travel_date']
    search_fields = ['booking_reference', 'passenger_name', 'passenger_phone']
    readonly_fields = ['booking_reference', 'created_at', 'updated_at']


@admin.register(MPesaTransaction)
class MPesaTransactionAdmin(admin.ModelAdmin):
    list_display = ['booking', 'phone_number', 'amount', 'status', 'transaction_date']
    list_filter = ['status']
    readonly_fields = ['transaction_date']
