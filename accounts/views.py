from rest_framework import generics
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from .serializers import (
    PatientRegisterSerializer,
    DoctorRegisterSerializer
)


class PatientRegisterView(generics.CreateAPIView):

    serializer_class = PatientRegisterSerializer
    permission_classes = [AllowAny]


class DoctorRegisterView(generics.CreateAPIView):

    serializer_class = DoctorRegisterSerializer
    permission_classes = [AllowAny]


class UserProfileView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        return Response({
            'id': request.user.id,
            'username': request.user.username,
            'email': request.user.email,
            'role': request.user.role
        })