from django.urls import path
from .views import (
    DoctorAvailabilityCreateView,
    AvailableSlotListView
)
from .views import (
    DoctorProfileCreateView,
    DoctorListView,
    DoctorDetailView,
    MyDoctorProfileView,
    SpecializationListView
)

urlpatterns = [

    path(
        'profile/create/',
        DoctorProfileCreateView.as_view(),
        name='doctor-profile-create'
    ),

    path(
        'profile/me/',
        MyDoctorProfileView.as_view(),
        name='my-doctor-profile'
    ),

    path(
        '',
        DoctorListView.as_view(),
        name='doctor-list'
    ),

    path(
        '<int:pk>/',
        DoctorDetailView.as_view(),
        name='doctor-detail'
    ),

    path(
        'specializations/',
        SpecializationListView.as_view(),
        name='specialization-list'
    ),
    path(
    'availability/',
    DoctorAvailabilityCreateView.as_view(),
    name='doctor-availability'
),

path(
    'available-slots/',
    AvailableSlotListView.as_view(),
    name='available-slots'
),
]

    