from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from .views import (
    PatientRegisterView,
    DoctorRegisterView,
    UserProfileView
)

from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer

class CustomTokenObtainPairView(TokenObtainPairView):

    serializer_class = CustomTokenObtainPairSerializer

urlpatterns = [

    # Registration
    path(
        'register/patient/',
        PatientRegisterView.as_view(),
        name='patient-register'
    ),

    path(
        'register/doctor/',
        DoctorRegisterView.as_view(),
        name='doctor-register'
    ),

    # Login
    path(
        'login/',
        CustomTokenObtainPairView.as_view(),
        name='login'
    ),

    # Refresh token
    path(
        'token/refresh/',
        TokenRefreshView.as_view(),
        name='token-refresh'
    ),

    # User profile
    path(
        'profile/',
        UserProfileView.as_view(),
        name='user-profile'
    ),
]
