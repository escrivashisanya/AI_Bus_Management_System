from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


class Route(models.Model):
    name = models.CharField(max_length=200)
    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    via = models.CharField(max_length=200, blank=True, help_text="Stops along the route")
    distance_km = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    fare = models.DecimalField(max_digits=8, decimal_places=2)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.origin} → {self.destination}"

    class Meta:
        ordering = ['origin', 'destination']


class Matatu(models.Model):
    STATUS_CHOICES = [
        ('on_route', 'On Route'),
        ('at_terminus', 'At Terminus'),
        ('maintenance', 'Under Maintenance'),
        ('off_duty', 'Off Duty'),
    ]
    plate_number = models.CharField(max_length=20, unique=True)
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, related_name='matatus')
    capacity = models.IntegerField(default=14)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='at_terminus')
    driver_name = models.CharField(max_length=100)
    driver_phone = models.CharField(max_length=15)

    def __str__(self):
        return f"{self.plate_number} - {self.route}"

    class Meta:
        verbose_name = 'Matatu'
        verbose_name_plural = 'Matatus'


class Schedule(models.Model):
    DAY_CHOICES = [
        ('weekday', 'Monday - Friday'),
        ('saturday', 'Saturday'),
        ('sunday', 'Sunday'),
        ('daily', 'Every Day'),
        ('public_holiday', 'Public Holiday'),
    ]
    matatu = models.ForeignKey(Matatu, on_delete=models.CASCADE, related_name='schedules')
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='schedules')
    departure_time = models.TimeField()
    arrival_time = models.TimeField()
    day_type = models.CharField(max_length=20, choices=DAY_CHOICES, default='daily')
    available_seats = models.IntegerField(default=14)
    is_active = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    def __str__(self):
        return f"{self.matatu.plate_number} | {self.route} | {self.departure_time.strftime('%H:%M')}"

    class Meta:
        ordering = ['departure_time']


class Booking(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending Payment'),
        ('confirmed', 'Confirmed'),
        ('cancelled', 'Cancelled'),
        ('completed', 'Completed'),
    ]
    SEAT_CHOICES = [(i, f'Seat {i}') for i in range(1, 15)]

    booking_reference = models.CharField(max_length=12, unique=True, blank=True)
    passenger_name = models.CharField(max_length=100)
    passenger_phone = models.CharField(max_length=15)
    passenger_email = models.EmailField(blank=True)
    id_number = models.CharField(max_length=20, blank=True, help_text="National ID or Passport")
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True)
    schedule = models.ForeignKey(Schedule, on_delete=models.SET_NULL, null=True)
    travel_date = models.DateField()
    seat_number = models.IntegerField(choices=SEAT_CHOICES, null=True, blank=True)
    num_passengers = models.IntegerField(default=1)
    total_fare = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    mpesa_transaction_id = models.CharField(max_length=50, blank=True)
    mpesa_checkout_request_id = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    notes = models.TextField(blank=True)

    def save(self, *args, **kwargs):
        if not self.booking_reference:
            import random, string
            self.booking_reference = 'SM' + ''.join(
                random.choices(string.ascii_uppercase + string.digits, k=8)
            )
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.booking_reference} - {self.passenger_name}"

    class Meta:
        ordering = ['-created_at']


class MPesaTransaction(models.Model):
    STATUS_CHOICES = [
        ('initiated', 'Initiated'),
        ('success', 'Success'),
        ('failed', 'Failed'),
        ('timeout', 'Timeout'),
    ]
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name='transactions')
    merchant_request_id = models.CharField(max_length=100, blank=True)
    checkout_request_id = models.CharField(max_length=100, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    phone_number = models.CharField(max_length=15)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='initiated')
    result_code = models.CharField(max_length=10, blank=True)
    result_description = models.TextField(blank=True)
    mpesa_receipt_number = models.CharField(max_length=50, blank=True)
    transaction_date = models.DateTimeField(auto_now_add=True)
    raw_response = models.JSONField(default=dict)

    def __str__(self):
        return f"{self.booking.booking_reference} | {self.status} | KES {self.amount}"

    class Meta:
        ordering = ['-transaction_date']
