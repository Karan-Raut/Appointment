
from rest_framework import serializers
from .models import Appointment


class AppointmentSerializer(serializers.ModelSerializer):

    doctor_name = serializers.CharField(
        source='slot.doctor.user.username',
        read_only=True
    )

    date = serializers.DateField(
        source='slot.date',
        read_only=True
    )

    start_time = serializers.TimeField(
        source='slot.start_time',
        read_only=True
    )

    end_time = serializers.TimeField(
        source='slot.end_time',
        read_only=True
    )

    patient_name = serializers.CharField(
        source='patient.username',
        read_only=True
    )

    class Meta:
        model = Appointment
        fields = [
            'id',
            'patient_name',
            'slot',
            'doctor_name',
            'date',
            'start_time',
            'end_time',
            'reason',
            'status',
            'created_at',
        ]

        read_only_fields = [
            'id',
            'patient_name',
            'doctor_name',
            'date',
            'start_time',
            'end_time',
            'status',
            'created_at',
        ]


class AppointmentBookingSerializer(serializers.Serializer):

    slot_id = serializers.IntegerField()
    reason = serializers.CharField(
        required=False,
        allow_blank=True
    )
