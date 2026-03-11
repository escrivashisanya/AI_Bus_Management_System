"""
Management command to seed the database with sample SuperMetro data.
Run: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from metro.models import Route, Matatu, Schedule
from datetime import time


class Command(BaseCommand):
    help = 'Seed the database with sample SuperMetro data'

    def handle(self, *args, **options):
        self.stdout.write('🌱 Seeding SuperMetro database...')

        # Create superuser
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser('admin', 'admin@supermetro.co.ke', 'admin123')
            self.stdout.write('✅ Created admin user (username: admin, password: admin123)')

        # Routes
        routes_data = [
            {'name': 'CBD – Westlands Express', 'origin': 'CBD (Kencom)', 'destination': 'Westlands', 'via': 'University Way, Waiyaki Way', 'distance_km': 8.5, 'fare': 50},
            {'name': 'CBD – Kasarani', 'origin': 'CBD (Archives)', 'destination': 'Kasarani', 'via': 'Thika Road, Roasters', 'distance_km': 15.2, 'fare': 80},
            {'name': 'CBD – Rongai', 'origin': 'CBD (Koja)', 'destination': 'Rongai', 'via': 'Lang\'ata Road, Karen', 'distance_km': 22.0, 'fare': 120},
            {'name': 'CBD – Ngong', 'origin': 'CBD (Koja)', 'destination': 'Ngong Town', 'via': 'Lang\'ata, Bomas, Ngong Road', 'distance_km': 28.0, 'fare': 150},
            {'name': 'CBD – Thika', 'origin': 'CBD (River Road)', 'destination': 'Thika Town', 'via': 'Thika Superhighway, Juja', 'distance_km': 45.0, 'fare': 200},
            {'name': 'CBD – Embakasi', 'origin': 'CBD (Railways)', 'destination': 'Embakasi', 'via': 'Mombasa Road, Airport', 'distance_km': 18.0, 'fare': 80},
            {'name': 'CBD – Kikuyu', 'origin': 'CBD (Kencom)', 'destination': 'Kikuyu Town', 'via': 'Waiyaki Way, Lower Kabete', 'distance_km': 20.0, 'fare': 100},
            {'name': 'Westlands – Kasarani', 'origin': 'Westlands', 'destination': 'Kasarani', 'via': 'Limuru Road, Muthaiga, Thika Rd', 'distance_km': 18.0, 'fare': 100},
        ]

        routes = []
        for data in routes_data:
            route, created = Route.objects.get_or_create(
                origin=data['origin'],
                destination=data['destination'],
                defaults=data
            )
            routes.append(route)
            if created:
                self.stdout.write(f'  ✅ Route: {route}')

        # Matatus
        matatus_data = [
            {'plate_number': 'KDB 123A', 'route': routes[0], 'capacity': 14, 'driver_name': 'James Mwangi', 'driver_phone': '0712345001'},
            {'plate_number': 'KDC 456B', 'route': routes[0], 'capacity': 14, 'driver_name': 'Peter Kamau', 'driver_phone': '0712345002'},
            {'plate_number': 'KDE 789C', 'route': routes[1], 'capacity': 14, 'driver_name': 'Samuel Ochieng', 'driver_phone': '0712345003'},
            {'plate_number': 'KDF 012D', 'route': routes[1], 'capacity': 14, 'driver_name': 'John Kipchoge', 'driver_phone': '0712345004'},
            {'plate_number': 'KDG 345E', 'route': routes[2], 'capacity': 33, 'driver_name': 'David Mutua', 'driver_phone': '0712345005'},
            {'plate_number': 'KDH 678F', 'route': routes[2], 'capacity': 33, 'driver_name': 'Michael Njoroge', 'driver_phone': '0712345006'},
            {'plate_number': 'KDI 901G', 'route': routes[3], 'capacity': 33, 'driver_name': 'Charles Waweru', 'driver_phone': '0712345007'},
            {'plate_number': 'KDJ 234H', 'route': routes[4], 'capacity': 33, 'driver_name': 'Robert Kariuki', 'driver_phone': '0712345008'},
            {'plate_number': 'KDK 567I', 'route': routes[5], 'capacity': 14, 'driver_name': 'Francis Otieno', 'driver_phone': '0712345009'},
            {'plate_number': 'KDL 890J', 'route': routes[6], 'capacity': 14, 'driver_name': 'George Kimani', 'driver_phone': '0712345010'},
        ]

        matatus = []
        for data in matatus_data:
            matatu, created = Matatu.objects.get_or_create(
                plate_number=data['plate_number'],
                defaults=data
            )
            matatus.append(matatu)
            if created:
                self.stdout.write(f'  🚌 Matatu: {matatu.plate_number}')

        # Schedules — generate times throughout the day
        schedule_times = [
            (time(5, 30), time(6, 0)),
            (time(6, 0), time(6, 45)),
            (time(6, 30), time(7, 15)),
            (time(7, 0), time(7, 45)),
            (time(7, 30), time(8, 15)),
            (time(8, 0), time(8, 45)),
            (time(9, 0), time(9, 45)),
            (time(10, 0), time(10, 45)),
            (time(12, 0), time(12, 45)),
            (time(13, 0), time(13, 45)),
            (time(14, 0), time(14, 45)),
            (time(15, 0), time(15, 45)),
            (time(16, 0), time(16, 45)),
            (time(17, 0), time(17, 50)),
            (time(17, 30), time(18, 20)),
            (time(18, 0), time(18, 50)),
            (time(19, 0), time(19, 45)),
            (time(20, 0), time(20, 45)),
        ]

        schedule_count = 0
        for i, matatu in enumerate(matatus[:6]):
            # Each matatu gets several schedule slots
            for j, (dep, arr) in enumerate(schedule_times[i*2:(i*2)+5]):
                _, created = Schedule.objects.get_or_create(
                    matatu=matatu,
                    departure_time=dep,
                    defaults={
                        'route': matatu.route,
                        'arrival_time': arr,
                        'day_type': 'daily',
                        'available_seats': matatu.capacity,
                        'is_active': True,
                    }
                )
                if created:
                    schedule_count += 1

        self.stdout.write(f'  📅 Created {schedule_count} schedules')
        self.stdout.write(self.style.SUCCESS('\n🎉 Database seeded successfully!'))
        self.stdout.write('\n📋 CREDENTIALS:')
        self.stdout.write('   Admin login: username=admin, password=admin123')
        self.stdout.write('   Admin panel: http://127.0.0.1:8000/admin-panel/login/')
        self.stdout.write('   Website:     http://127.0.0.1:8000/')
