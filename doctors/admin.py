from django.contrib import admin
from .models import Specialization, DoctorProfile


@admin.register(Specialization)
class SpecializationAdmin(admin.ModelAdmin):

    list_display = ('id', 'name', 'created_at')

    search_fields = ('name',)


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'user',
        'specialization',
        'experience',
        'consultation_fee',
        'is_approved'
    )

    list_filter = ('is_approved', 'specialization')

    search_fields = ('user__username', 'qualification')

    list_editable = ('is_approved',)

from .models import (
    Specialization,
    DoctorProfile,
    DoctorAvailability,
    AppointmentSlot
)

@admin.register(DoctorAvailability)
class DoctorAvailabilityAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'doctor',
        'date',
        'start_time',
        'end_time',
        'slot_duration'
    )

    list_filter = ('date',)

    search_fields = ('doctor__user__username',)


@admin.register(AppointmentSlot)
class AppointmentSlotAdmin(admin.ModelAdmin):

    list_display = (
        'id',
        'doctor',
        'date',
        'start_time',
        'end_time',
        'is_booked'
    )

    list_filter = ('date', 'is_booked')

    search_fields = ('doctor__user__username',)