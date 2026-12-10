from datetime import date, datetime, timedelta

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from appointments.forms import AppointmentBookingForm
from appointments.models import Appointment
from doctors.forms import (
    DoctorAvailabilityForm,
    DoctorProfileForm,
    SpecializationForm,
)
from doctors.models import (
    AppointmentSlot,
    DoctorAvailability,
    DoctorProfile,
    Specialization,
)


@login_required
def dashboard_home(request):

    user = request.user

    if user.is_superuser or user.role == 'admin':
        return redirect('admin-dashboard')

    elif user.role == 'doctor':
        return redirect('doctor-dashboard')

    elif user.role == 'patient':
        return redirect('patient-dashboard')

    return redirect('login')


@login_required
def patient_dashboard(request):

    if request.user.role != 'patient':
        return redirect('dashboard-home')

    appointments = Appointment.objects.filter(
        patient=request.user
    ).select_related(
        'slot__doctor__user'
    ).order_by('-created_at')

    context = {
        'total_appointments': appointments.count(),
        'pending_appointments': appointments.filter(
            status='pending'
        ).count(),
        'confirmed_appointments': appointments.filter(
            status='confirmed'
        ).count(),
        'recent_appointments': appointments[:5],
    }

    return render(
        request,
        'patient/dashboard.html',
        context
    )


@login_required
def patient_doctor_list(request):

    if request.user.role != 'patient':
        return redirect('dashboard-home')

    doctors = DoctorProfile.objects.filter(
        is_approved=True
    ).select_related(
        'user',
        'specialization'
    )

    search = request.GET.get('q', '').strip()
    specialization_id = request.GET.get(
        'specialization',
        ''
    )

    if search:
        doctors = doctors.filter(
            user__username__icontains=search
        )

    if specialization_id:
        doctors = doctors.filter(
            specialization_id=specialization_id
        )

    specializations = Specialization.objects.all().order_by('name')

    context = {
        'doctors': doctors,
        'specializations': specializations,
        'search': search,
        'selected_specialization': specialization_id,
    }

    return render(
        request,
        'patient/doctor_list.html',
        context
    )


@login_required
def patient_doctor_detail(request, pk):

    if request.user.role != 'patient':
        return redirect('dashboard-home')

    doctor = get_object_or_404(
        DoctorProfile.objects.select_related(
            'user',
            'specialization'
        ),
        pk=pk,
        is_approved=True
    )

    return render(
        request,
        'patient/doctor_detail.html',
        {'doctor': doctor}
    )


@login_required
def patient_book_appointment(request, pk):

    if request.user.role != 'patient':
        return redirect('dashboard-home')

    doctor = get_object_or_404(
        DoctorProfile,
        pk=pk,
        is_approved=True
    )

    if request.method == 'POST':

        form = AppointmentBookingForm(
            request.POST,
            doctor=doctor
        )

        if form.is_valid():

            slot_id = form.cleaned_data['slot'].pk
            reason = form.cleaned_data['reason']

            try:
                with transaction.atomic():

                    slot = AppointmentSlot.objects.select_for_update().get(
                        pk=slot_id,
                        doctor=doctor
                    )

                    if slot.is_booked:
                        messages.error(
                            request,
                            "This slot has already been booked."
                        )
                        return redirect(
                            'patient-book-appointment',
                            pk=doctor.pk
                        )

                    if slot.date < timezone.localdate():
                        messages.error(
                            request,
                            "You cannot book a past time slot."
                        )
                        return redirect(
                            'patient-book-appointment',
                            pk=doctor.pk
                        )

                    Appointment.objects.create(
                        patient=request.user,
                        slot=slot,
                        reason=reason,
                        status='pending'
                    )

                    slot.is_booked = True
                    slot.save(update_fields=['is_booked'])

                messages.success(
                    request,
                    "Your appointment request was submitted successfully."
                )

                return redirect('patient-appointment-history')

            except AppointmentSlot.DoesNotExist:
                messages.error(
                    request,
                    "The selected slot is no longer available."
                )

            except IntegrityError:
                messages.error(
                    request,
                    "This slot has already been booked."
                )

    else:
        form = AppointmentBookingForm(doctor=doctor)

    return render(
        request,
        'patient/book_appointment.html',
        {
            'doctor': doctor,
            'form': form,
        }
    )


@login_required
def patient_appointment_history(request):

    if request.user.role != 'patient':
        return redirect('dashboard-home')

    appointments = Appointment.objects.filter(
        patient=request.user
    ).select_related(
        'slot__doctor__user',
        'slot__doctor__specialization'
    )

    return render(
        request,
        'patient/appointment_history.html',
        {'appointments': appointments}
    )

@login_required
def patient_cancel_appointment(request, pk):

    if request.user.role != 'patient':
        return redirect('dashboard-home')

    if request.method != 'POST':
        return redirect('patient-appointment-history')

    try:
        with transaction.atomic():

            appointment = Appointment.objects.select_for_update().get(
                pk=pk,
                patient=request.user
            )

            if appointment.status not in ['pending', 'confirmed']:
                messages.error(
                    request,
                    "This appointment cannot be cancelled."
                )
                return redirect('patient-appointment-history')

            slot = AppointmentSlot.objects.select_for_update().get(
                pk=appointment.slot_id
            )

            appointment.status = 'cancelled'
            appointment.save(
                update_fields=['status', 'updated_at']
            )

            slot.is_booked = False
            slot.save(update_fields=['is_booked'])

        messages.success(
            request,
            "Appointment cancelled successfully."
        )

    except Appointment.DoesNotExist:
        messages.error(
            request,
            "Appointment not found."
        )

    return redirect('patient-appointment-history')


@login_required
def doctor_dashboard(request):

    if request.user.role != 'doctor':
        return redirect('dashboard-home')

    try:
        doctor = request.user.doctor_profile
    except DoctorProfile.DoesNotExist:
        doctor = None

    appointments = Appointment.objects.filter(
        slot__doctor__user=request.user
    )

    context = {
        'doctor': doctor,
        'total_appointments': appointments.count(),
        'pending_appointments': appointments.filter(
            status='pending'
        ).count(),
        'confirmed_appointments': appointments.filter(
            status='confirmed'
        ).count(),
        'completed_appointments': appointments.filter(
            status='completed'
        ).count(),
        'recent_appointments': appointments.select_related(
            'patient',
            'slot'
        ).order_by('-created_at')[:5],
    }

    return render(
        request,
        'doctor/dashboard.html',
        context
    )

@login_required
def doctor_profile(request):

    if request.user.role != 'doctor':
        return redirect('dashboard-home')

    try:
        profile = request.user.doctor_profile
    except DoctorProfile.DoesNotExist:
        profile = None

    if request.method == 'POST':

        form = DoctorProfileForm(
            request.POST,
            request.FILES,
            instance=profile
        )

        if form.is_valid():

            with transaction.atomic():

                doctor_profile = form.save(commit=False)
                doctor_profile.user = request.user

                # Profile edits require admin reapproval
                if profile and form.has_changed():
                    doctor_profile.is_approved = False

                doctor_profile.save()

            messages.success(
                request,
                "Your doctor profile has been saved."
            )

            return redirect('doctor-profile')

    else:
        form = DoctorProfileForm(instance=profile)

    return render(
        request,
        'doctor/profile.html',
        {
            'form': form,
            'doctor': profile,
        }
    )

@login_required
def doctor_availability(request):

    if request.user.role != 'doctor':
        return redirect('dashboard-home')

    try:
        doctor = request.user.doctor_profile
    except DoctorProfile.DoesNotExist:
        messages.error(
            request,
            "Please complete your doctor profile first."
        )
        return redirect('doctor-profile')

    if request.method == 'POST':

        form = DoctorAvailabilityForm(request.POST)

        if form.is_valid():

            availability = form.save(commit=False)

            try:
                with transaction.atomic():

                    # Lock doctor profile to protect concurrent changes
                    DoctorProfile.objects.select_for_update().get(
                        pk=doctor.pk
                    )

                    overlapping = DoctorAvailability.objects.filter(
                        doctor=doctor,
                        date=availability.date,
                        start_time__lt=availability.end_time,
                        end_time__gt=availability.start_time
                    )

                    if overlapping.exists():
                        messages.error(
                            request,
                            "You already have overlapping working hours."
                        )
                        return redirect('doctor-availability')

                    availability.doctor = doctor
                    availability.save()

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
                                end_time=slot_end.time(),
                            )
                        )

                        start = slot_end

                    AppointmentSlot.objects.bulk_create(slots)

                messages.success(
                    request,
                    f"Availability added. {len(slots)} slots generated."
                )

                return redirect('doctor-availability')

            except Exception:
                messages.error(
                    request,
                    "Unable to create availability. Please check your details."
                )

    else:
        form = DoctorAvailabilityForm()

    availabilities = DoctorAvailability.objects.filter(
        doctor=doctor
    ).order_by('-date', '-start_time')

    return render(
        request,
        'doctor/availability.html',
        {
            'form': form,
            'availabilities': availabilities,
        }
    )


@login_required
def doctor_appointment_list(request):

    if request.user.role != 'doctor':
        return redirect('dashboard-home')

    appointments = Appointment.objects.filter(
        slot__doctor__user=request.user
    ).select_related(
        'patient',
        'slot',
    ).order_by('-created_at')

    return render(
        request,
        'doctor/appointments.html',
        {'appointments': appointments}
    )


@login_required
def doctor_update_appointment(request, pk):

    if request.user.role != 'doctor':
        return redirect('dashboard-home')

    if request.method != 'POST':
        return redirect('doctor-appointment-list')

    new_status = request.POST.get('status')

    if new_status not in ['confirmed', 'rejected', 'completed']:
        messages.error(request, "Invalid appointment status.")
        return redirect('doctor-appointment-list')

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
                    messages.error(
                        request,
                        "A pending appointment can only be confirmed or rejected."
                    )
                    return redirect('doctor-appointment-list')

            elif appointment.status == 'confirmed':
                if new_status != 'completed':
                    messages.error(
                        request,
                        "A confirmed appointment can only be marked completed."
                    )
                    return redirect('doctor-appointment-list')

            else:
                messages.error(
                    request,
                    "This appointment can no longer be updated."
                )
                return redirect('doctor-appointment-list')

            appointment.status = new_status
            appointment.save(update_fields=['status', 'updated_at'])

            if new_status == 'rejected':
                slot = AppointmentSlot.objects.select_for_update().get(
                    pk=appointment.slot_id
                )
                slot.is_booked = False
                slot.save(update_fields=['is_booked'])

        messages.success(
            request,
            f"Appointment {new_status} successfully."
        )

    except Appointment.DoesNotExist:
        messages.error(request, "Appointment not found.")

    return redirect('doctor-appointment-list')

def is_admin_user(user):
    return user.is_superuser or (
        user.is_staff and user.role == 'admin'
    )

@login_required
def admin_dashboard(request):

    if not is_admin_user(request.user):
        messages.error(request, "You are not authorized to access this page.")
        return redirect('dashboard-home')

    User = get_user_model()

    total_users = User.objects.count()

    total_patients = User.objects.filter(
        role='patient'
    ).count()

    total_doctors = DoctorProfile.objects.count()

    pending_doctors = DoctorProfile.objects.filter(
        is_approved=False
    ).count()

    approved_doctors = DoctorProfile.objects.filter(
        is_approved=True
    ).count()

    total_appointments = Appointment.objects.count()

    pending_appointments = Appointment.objects.filter(
        status='pending'
    ).count()

    confirmed_appointments = Appointment.objects.filter(
        status='confirmed'
    ).count()

    recent_appointments = Appointment.objects.select_related(
        'patient',
        'slot__doctor__user'
    ).order_by('-created_at')[:5]

    recent_doctors = DoctorProfile.objects.select_related(
        'user',
        'specialization'
    ).order_by('-created_at')[:5]

    context = {
        'total_users': total_users,
        'total_patients': total_patients,
        'total_doctors': total_doctors,
        'pending_doctors': pending_doctors,
        'approved_doctors': approved_doctors,
        'total_appointments': total_appointments,
        'pending_appointments': pending_appointments,
        'confirmed_appointments': confirmed_appointments,
        'recent_appointments': recent_appointments,
        'recent_doctors': recent_doctors,
    }

    return render(request, 'admin/dashboard.html', context)

@login_required
def admin_doctor_list(request):

    if not is_admin_user(request.user):
        messages.error(request, "Access denied.")
        return redirect('dashboard-home')

    doctors = DoctorProfile.objects.select_related(
        'user',
        'specialization'
    ).order_by('is_approved', '-created_at')

    return render(
        request,
        'admin/doctors.html',
        {'doctors': doctors}
    )

@login_required
@require_POST
def admin_approve_doctor(request, pk):

    if not is_admin_user(request.user):
        messages.error(request, "Access denied.")
        return redirect('dashboard-home')

    doctor = get_object_or_404(DoctorProfile, pk=pk)

    doctor.is_approved = True
    doctor.save(update_fields=['is_approved'])

    messages.success(
        request,
        f"{doctor.user.username}'s profile has been approved."
    )

    return redirect('admin-doctor-list')

@login_required
def admin_user_list(request):

    if not is_admin_user(request.user):
        messages.error(request, "Access denied.")
        return redirect('dashboard-home')

    User = get_user_model()

    users = User.objects.all().order_by('-date_joined')

    return render(
        request,
        'admin/users.html',
        {'users': users}
    )

@login_required
def admin_appointment_list(request):

    if not is_admin_user(request.user):
        messages.error(request, "Access denied.")
        return redirect('dashboard-home')

    appointments = Appointment.objects.select_related(
        'patient',
        'slot__doctor__user'
    ).order_by('-created_at')

    return render(
        request,
        'admin/appointments.html',
        {'appointments': appointments}
    )


@login_required
def admin_specialization_list(request):

    if not is_admin_user(request.user):
        messages.error(request, "Access denied.")
        return redirect('dashboard-home')

    if request.method == 'POST':
        form = SpecializationForm(request.POST)
        if form.is_valid():
            spec = form.save()
            messages.success(
                request,
                f"Specialization '{spec.name}' added successfully."
            )
            return redirect('admin-specialization-list')
    else:
        form = SpecializationForm()

    specializations = Specialization.objects.all().order_by('name')

    return render(
        request,
        'admin/specializations.html',
        {
            'form': form,
            'specializations': specializations,
        }
    )


@login_required
@require_POST
def admin_delete_specialization(request, pk):

    if not is_admin_user(request.user):
        messages.error(request, "Access denied.")
        return redirect('dashboard-home')

    spec = get_object_or_404(Specialization, pk=pk)

    try:
        name = spec.name
        spec.delete()
        messages.success(
            request,
            f"Specialization '{name}' deleted."
        )
    except ProtectedError:
        messages.error(
            request,
            f"Cannot delete '{spec.name}' because doctors are assigned to it."
        )

    return redirect('admin-specialization-list')