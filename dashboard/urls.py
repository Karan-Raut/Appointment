
from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_home, name='dashboard-home'),

    path('patient/', views.patient_dashboard, name='patient-dashboard'),
    path('admin/', views.admin_dashboard, name='admin-dashboard'),
path('admin/doctors/', views.admin_doctor_list, name='admin-doctor-list'),
path('admin/doctors/<int:pk>/approve/', views.admin_approve_doctor, name='admin-approve-doctor'),
path('admin/users/', views.admin_user_list, name='admin-user-list'),
path('admin/appointments/', views.admin_appointment_list, name='admin-appointment-list'),
path('admin/specializations/', views.admin_specialization_list, name='admin-specialization-list'),
path('admin/specializations/<int:pk>/delete/', views.admin_delete_specialization, name='admin-delete-specialization'),
    

    path(
        'patient/doctors/',
        views.patient_doctor_list,
        name='patient-doctor-list'
    ),

    path(
        'patient/doctors/<int:pk>/',
        views.patient_doctor_detail,
        name='patient-doctor-detail'
    ),

    path(
        'patient/doctors/<int:pk>/book/',
        views.patient_book_appointment,
        name='patient-book-appointment'
    ),

    path(
        'patient/appointments/',
        views.patient_appointment_history,
        name='patient-appointment-history'
    ),

    path(
        'patient/appointments/<int:pk>/cancel/',
        views.patient_cancel_appointment,
        name='patient-cancel-appointment'
    ),

    path('doctor/', views.doctor_dashboard, name='doctor-dashboard'),

    path(
        'doctor/profile/',
        views.doctor_profile,
        name='doctor-profile'
    ),

    path(
        'doctor/availability/',
        views.doctor_availability,
        name='doctor-availability'
    ),

    path(
        'doctor/appointments/',
        views.doctor_appointment_list,
        name='doctor-appointment-list'
    ),

    path(
        'doctor/appointments/<int:pk>/status/',
        views.doctor_update_appointment,
        name='doctor-update-appointment'
    ),
]
