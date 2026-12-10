
from django.db import transaction, IntegrityError
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError
from django.utils import timezone
from doctors.models import AppointmentSlot
from .models import Appointment

from .serializers import (
    AppointmentSerializer,
    AppointmentBookingSerializer,
)


class AppointmentBookingView(APIView):

    permission_classes = [IsAuthenticated]

    def post(self, request):

        # Only patients can book appointments
        if request.user.role != 'patient':
            return Response(
                {"error": "Only patients can book appointments."},
                status=status.HTTP_403_FORBIDDEN
            )

        serializer = AppointmentBookingSerializer(
            data=request.data
        )
        serializer.is_valid(raise_exception=True)

        slot_id = serializer.validated_data['slot_id']
        reason = serializer.validated_data.get('reason', '')

        try:
            with transaction.atomic():

                # Lock this slot while booking
                slot = AppointmentSlot.objects.select_for_update().select_related(
                    'doctor__user'
                ).get(pk=slot_id)

                if slot.is_booked:
                    return Response(
                        {"error": "This slot is already booked."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if not slot.doctor.is_approved:
                    return Response(
                        {"error": "This doctor is not approved."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if slot.date < timezone.localdate():
                    return Response(
                        {"error": "You cannot book a past date."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                appointment = Appointment.objects.create(
                    patient=request.user,
                    slot=slot,
                    reason=reason,
                    status='pending'
                )

                slot.is_booked = True
                slot.save(update_fields=['is_booked'])

            return Response(
                {
                    "message": "Appointment booked successfully.",
                    "appointment": AppointmentSerializer(
                        appointment
                    ).data
                },
                status=status.HTTP_201_CREATED
            )

        except AppointmentSlot.DoesNotExist:
            return Response(
                {"error": "Appointment slot not found."},
                status=status.HTTP_404_NOT_FOUND
            )
        except IntegrityError:
            return Response(
                {"error": "This slot has already been booked."},
                status=status.HTTP_400_BAD_REQUEST
            )

class DoctorAppointmentListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != 'doctor':
            return Response(
                {"error": "Only doctors can view these appointments."},
                status=status.HTTP_403_FORBIDDEN
            )

        appointments = Appointment.objects.filter(
            slot__doctor__user=request.user
        ).select_related(
            'patient',
            'slot__doctor__user'
        )

        serializer = AppointmentSerializer(
            appointments,
            many=True
        )

        return Response(serializer.data)


class PatientAppointmentListView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != 'patient':
            return Response(
                {"error": "Only patients can view this history."},
                status=status.HTTP_403_FORBIDDEN
            )

        appointments = Appointment.objects.filter(
            patient=request.user
        ).select_related(
            'patient',
            'slot__doctor__user'
        )

        serializer = AppointmentSerializer(
            appointments,
            many=True
        )

        return Response(serializer.data)

class AppointmentStatusUpdateView(APIView):

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):

        if request.user.role != 'doctor':
            return Response(
                {"error": "Only doctors can update appointment status."},
                status=status.HTTP_403_FORBIDDEN
            )

        new_status = request.data.get('status')

        if new_status not in ['confirmed', 'rejected', 'completed']:
            return Response(
                {"error": "Invalid appointment status."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            with transaction.atomic():

                appointment = Appointment.objects.select_for_update().select_related(
                    'slot__doctor__user'
                ).get(
                    pk=pk,
                    slot__doctor__user=request.user
                )

                if appointment.status == 'pending':
                    if new_status not in ['confirmed', 'rejected']:
                        return Response(
                            {"error": "A pending appointment can only be confirmed or rejected."},
                            status=status.HTTP_400_BAD_REQUEST
                        )

                elif appointment.status == 'confirmed':
                    if new_status != 'completed':
                        return Response(
                            {"error": "A confirmed appointment can only be marked completed."},
                            status=status.HTTP_400_BAD_REQUEST
                        )

                else:
                    return Response(
                        {"error": "This appointment can no longer be updated."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                appointment.status = new_status
                appointment.save(update_fields=['status', 'updated_at'])

                if new_status == 'rejected':
                    slot = AppointmentSlot.objects.select_for_update().get(
                        pk=appointment.slot_id
                    )
                    slot.is_booked = False
                    slot.save(update_fields=['is_booked'])

            return Response({
                "message": f"Appointment {new_status} successfully.",
                "appointment": AppointmentSerializer(appointment).data
            })

        except Appointment.DoesNotExist:
            return Response(
                {"error": "Appointment not found."},
                status=status.HTTP_404_NOT_FOUND
            )

class PatientCancelAppointmentView(APIView):

    permission_classes = [IsAuthenticated]

    def patch(self, request, pk):

        if request.user.role != 'patient':
            return Response(
                {"error": "Only patients can cancel appointments."},
                status=status.HTTP_403_FORBIDDEN
            )

        try:
            with transaction.atomic():

                appointment = Appointment.objects.select_for_update().get(
                    pk=pk,
                    patient=request.user
                )

                if appointment.status not in ['pending', 'confirmed']:
                    return Response(
                        {"error": "This appointment cannot be cancelled."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                slot = AppointmentSlot.objects.select_for_update().get(
                    pk=appointment.slot_id
                )

                appointment.status = 'cancelled'
                appointment.save(update_fields=['status', 'updated_at'])

                slot.is_booked = False
                slot.save(update_fields=['is_booked'])

            return Response({
                "message": "Appointment cancelled successfully."
            })

        except Appointment.DoesNotExist:
            return Response(
                {"error": "Appointment not found."},
                status=status.HTTP_404_NOT_FOUND
            )
