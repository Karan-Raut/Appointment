from datetime import date

from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated

from .models import (
    AppointmentSlot,
    DoctorAvailability,
    DoctorProfile,
    Specialization,
)
from .permissions import IsDoctor
from .serializers import (
    AppointmentSlotSerializer,
    DoctorAvailabilitySerializer,
    DoctorProfileSerializer,
    SpecializationSerializer,
)


# Create doctor profile
class DoctorProfileCreateView(generics.CreateAPIView):

    serializer_class = DoctorProfileSerializer

    permission_classes = [IsAuthenticated, IsDoctor]

    parser_classes = [MultiPartParser, FormParser]

    def perform_create(self, serializer):

        if hasattr(self.request.user, 'doctor_profile'):
            raise ValidationError(
                "You already have a doctor profile."
            )

        serializer.save(user=self.request.user)


# List approved doctors
class DoctorListView(generics.ListAPIView):

    serializer_class = DoctorProfileSerializer

    permission_classes = [AllowAny]

    def get_queryset(self):

        queryset = DoctorProfile.objects.filter(
            is_approved=True
        ).select_related('user', 'specialization')

        search = self.request.query_params.get('search')

        specialization = self.request.query_params.get(
            'specialization'
        )

        if search:
            queryset = queryset.filter(
                user__username__icontains=search
            ) | queryset.filter(
                qualification__icontains=search
            )

        if specialization:
            queryset = queryset.filter(
                specialization__name__iexact=specialization
            )

        return queryset.order_by('id')


# Doctor detail
class DoctorDetailView(generics.RetrieveAPIView):

    queryset = DoctorProfile.objects.filter(
        is_approved=True
    ).select_related('user', 'specialization')

    serializer_class = DoctorProfileSerializer

    permission_classes = [AllowAny]


# Doctor's own profile
class MyDoctorProfileView(generics.RetrieveUpdateAPIView):

    serializer_class = DoctorProfileSerializer

    permission_classes = [IsAuthenticated, IsDoctor]

    parser_classes = [MultiPartParser, FormParser]

    def get_object(self):

        return get_object_or_404(
            DoctorProfile,
            user=self.request.user
        )


# List specializations
class SpecializationListView(generics.ListAPIView):

    queryset = Specialization.objects.all().order_by('name')

    serializer_class = SpecializationSerializer

    permission_classes = [AllowAny]


class DoctorAvailabilityCreateView(generics.ListCreateAPIView):

    serializer_class = DoctorAvailabilitySerializer

    permission_classes = [IsAuthenticated, IsDoctor]

    parser_classes = [
        JSONParser,
        MultiPartParser,
        FormParser
    ]

    def get_queryset(self):

        return DoctorAvailability.objects.filter(
            doctor__user=self.request.user
        ).order_by('date', 'start_time')

    def create(self, request, *args, **kwargs):

        with transaction.atomic():

            # Lock the doctor's profile while creating availability
            try:
                DoctorProfile.objects.select_for_update().get(
                    user=request.user
                )
            except DoctorProfile.DoesNotExist:
                raise ValidationError(
                    "Doctor profile not found. Please create your profile first."
                )

            return super().create(request, *args, **kwargs)

class AvailableSlotListView(generics.ListAPIView):

    serializer_class = AppointmentSlotSerializer

    permission_classes = [AllowAny]

    def get_queryset(self):

        doctor_id = self.request.query_params.get('doctor_id')

        selected_date = self.request.query_params.get('date')

        if not doctor_id or not selected_date:
            raise ValidationError(
                "Both doctor_id and date are required."
            )

        try:
            selected_date = date.fromisoformat(selected_date)

        except ValueError:
            raise ValidationError(
                "Date must use YYYY-MM-DD format."
            )

        if selected_date < timezone.localdate():
            raise ValidationError(
                "Cannot view slots for a past date."
            )

        return AppointmentSlot.objects.filter(
            doctor_id=doctor_id,
            date=selected_date,
            doctor__is_approved=True,
            is_booked=False
        ).select_related(
            'doctor__user'
        ).order_by('start_time')