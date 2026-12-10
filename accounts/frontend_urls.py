
from django.urls import path

from .frontend_views import (
    doctor_register,
    home_view,
    login_view,
    logout_view,
    patient_register,
)

urlpatterns = [
    path('', home_view, name='home'),

    path('login/', login_view, name='login'),

    path(
        'register/patient/',
        patient_register,
        name='patient-register'
    ),

    path(
        'register/doctor/',
        doctor_register,
        name='doctor-register'
    ),

    path('logout/', logout_view, name='logout'),
]
