from datetime import date as current_date
from datetime import datetime, timedelta

from django.db import transaction
from rest_framework import serializers

from .models import (
    AppointmentSlot,
    DoctorAvailability,
    DoctorProfile,
    Specialization,
)


class SpecializationSerializer(serializers.ModelSerializer):

    class Meta:
        model = Specialization
        fields = ['id', 'name', 'description']


class DoctorProfileSerializer(serializers.ModelSerializer):

    username = serializers.CharField(
        source='user.username',
        read_only=True
    )

    email = serializers.EmailField(
        source='user.email',
        read_only=True
    )

    specialization_name = serializers.CharField(
        source='specialization.name',
        read_only=True
    )

    class Meta:
        model = DoctorProfile

        fields = [
            'id',
            'username',
            'email',
            'specialization',
            'specialization_name',
            'qualification',
            'experience',
            'consultation_fee',
            'bio',
            'profile_image',
            'is_approved',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'username',
            'email',
            'is_approved',
            'created_at',
        ]

    def validate_consultation_fee(self, value):

        if value <= 0:
            raise serializers.ValidationError(
                "Consultation fee must be greater than zero."
            )

        return value

class DoctorAvailabilitySerializer(serializers.ModelSerializer):

    class Meta:
        model = DoctorAvailability

        fields = [
            'id',
            'date',
            'start_time',
            'end_time',
            'slot_duration',
            'created_at'
        ]

        read_only_fields = ['id', 'created_at']

    def validate_slot_duration(self, value):

        if value not in [15, 30, 60]:
            raise serializers.ValidationError(
                "Slot duration must be 15, 30 or 60 minutes."
            )

        return value

    def validate(self, attrs):

        start = attrs['start_time']
        end = attrs['end_time']
        selected_date = attrs['date']
        duration = attrs.get('slot_duration', 30)

        if selected_date < current_date.today():
            raise serializers.ValidationError(
                "Availability date cannot be in the past."
            )

        if start >= end:
            raise serializers.ValidationError(
                "End time must be later than start time."
            )

        start_datetime = datetime.combine(
            selected_date, start
        )

        end_datetime = datetime.combine(
            selected_date, end
        )

        total_minutes = (
            end_datetime - start_datetime
        ).total_seconds() / 60

        if total_minutes % duration != 0:
            raise serializers.ValidationError(
                "Working hours must be divisible by slot duration."
            )

        doctor = self.context['request'].user.doctor_profile

        overlapping = DoctorAvailability.objects.filter(
            doctor=doctor,
            date=selected_date,
            start_time__lt=end,
            end_time__gt=start
        )

        if self.instance:
            overlapping = overlapping.exclude(
                pk=self.instance.pk
            )

        if overlapping.exists():
            raise serializers.ValidationError(
                "You already have overlapping availability."
            )

        return attrs

    @transaction.atomic
    def create(self, validated_data):

        doctor = self.context['request'].user.doctor_profile

        availability = DoctorAvailability.objects.create(
            doctor=doctor,
            **validated_data
        )

        start = datetime.combine(
            availability.date,
            availability.start_time
        )

        end = datetime.combine(
            availability.date,
            availability.end_time
        )

        duration = timedelta(
            minutes=availability.slot_duration
        )

        slots = []

        while start + duration <= end:

            slot_end = start + duration

            slots.append(
                AppointmentSlot(
                    doctor=doctor,
                    availability=availability,
                    date=availability.date,
                    start_time=start.time(),
                    end_time=slot_end.time()
                )
            )

            start = slot_end

        AppointmentSlot.objects.bulk_create(slots)

        return availability

class AppointmentSlotSerializer(serializers.ModelSerializer):

    doctor_name = serializers.CharField(
        source='doctor.user.username',
        read_only=True
    )

    class Meta:
        model = AppointmentSlot

        fields = [
            'id',
            'doctor',
            'doctor_name',
            'date',
            'start_time',
            'end_time',
            'is_booked'
        ]