
from django.urls import path

from .views import (
    AppointmentBookingView,
    PatientAppointmentListView,
    DoctorAppointmentListView,
    AppointmentStatusUpdateView,
    PatientCancelAppointmentView,
)

urlpatterns = [
    path(
        'book/',
        AppointmentBookingView.as_view(),
        name='appointment-book'
    ),

    path(
        'patient/',
        PatientAppointmentListView.as_view(),
        name='patient-appointments'
    ),

    path(
        'doctor/',
        DoctorAppointmentListView.as_view(),
        name='doctor-appointments'
    ),

    path(
        '<int:pk>/status/',
        AppointmentStatusUpdateView.as_view(),
        name='appointment-status'
    ),

    path(
        '<int:pk>/cancel/',
        PatientCancelAppointmentView.as_view(),
        name='appointment-cancel'
    ),
]
