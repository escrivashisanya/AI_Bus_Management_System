from django.urls import path
from . import views

urlpatterns = [
    # Public pages
    path('', views.index, name='index'),
    path('book/', views.book_ride, name='book_ride'),
    path('schedule/', views.schedule, name='schedule'),

    # Booking flow
    path('api/get-schedules/', views.get_schedules_api, name='get_schedules_api'),
    path('api/initiate-payment/', views.initiate_payment, name='initiate_payment'),
    path('api/check-payment-status/', views.check_payment_status, name='check_payment_status'),
    path('mpesa/callback/', views.mpesa_callback, name='mpesa_callback'),
    path('booking/success/<str:ref>/', views.booking_success, name='booking_success'),

    # AI endpoints
    path('api/ai-schedule-assistant/', views.ai_schedule_assistant, name='ai_schedule_assistant'),

    # Admin panel
    path('admin-panel/login/', views.admin_login, name='admin_login'),
    path('admin-panel/logout/', views.admin_logout, name='admin_logout'),
    path('admin-panel/dashboard/', views.admin_dashboard, name='admin_dashboard'),
    path('admin-panel/bookings/', views.admin_bookings, name='admin_bookings'),
    path('admin-panel/bookings/<int:pk>/', views.admin_booking_detail, name='admin_booking_detail'),
    path('admin-panel/schedules/', views.admin_schedules, name='admin_schedules'),
    path('admin-panel/schedules/add/', views.admin_schedule_add, name='admin_schedule_add'),
    path('admin-panel/schedules/<int:pk>/edit/', views.admin_schedule_edit, name='admin_schedule_edit'),
    path('admin-panel/schedules/<int:pk>/delete/', views.admin_schedule_delete, name='admin_schedule_delete'),
    path('admin-panel/routes/', views.admin_routes, name='admin_routes'),
    path('admin-panel/routes/add/', views.admin_route_add, name='admin_route_add'),
    path('admin-panel/routes/<int:pk>/edit/', views.admin_route_edit, name='admin_route_edit'),
    path('admin-panel/matatus/', views.admin_matatus, name='admin_matatus'),
    path("ai-chat/", views.ai_chat, name="ai_chat"),
]
