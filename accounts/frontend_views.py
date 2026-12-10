from django.contrib import messages
from django.contrib.auth import (
    authenticate,
    login,
    logout,
)
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST

from appointments.models import Appointment
from doctors.models import DoctorProfile, Specialization

from .forms import RegistrationForm


def home_view(request):

    featured_doctors = DoctorProfile.objects.filter(
        is_approved=True
    ).select_related(
        'user',
        'specialization'
    ).order_by('-created_at')[:6]

    specializations = Specialization.objects.all().order_by('name')[:8]

    context = {
        'featured_doctors': featured_doctors,
        'specializations': specializations,
        'total_doctors': DoctorProfile.objects.filter(is_approved=True).count(),
        'total_specializations': Specialization.objects.count(),
        'total_appointments': Appointment.objects.count(),
    }

    return render(
        request,
        'home.html',
        context
    )


def redirect_dashboard(user):
    if user.is_superuser or user.role == 'admin':
        return redirect('admin-dashboard')

    if user.role == 'doctor':
        return redirect('doctor-dashboard')

    return redirect('patient-dashboard')


def login_view(request):

    if request.user.is_authenticated:
        return redirect_dashboard(request.user)

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()

            login(request, user)

            messages.success(
                request,
                "Login successful."
            )

            return redirect_dashboard(user)

        messages.error(
            request,
            "Invalid username or password."
        )

    else:
        form = AuthenticationForm()

    for field in form.fields.values():
        field.widget.attrs.update({
            'class': 'form-control',
            'placeholder': field.label,
        })

    return render(
        request,
        'accounts/login.html',
        {'form': form}
    )


def patient_register(request):

    if request.user.is_authenticated:
        return redirect_dashboard(request.user)

    if request.method == 'POST':

        form = RegistrationForm(request.POST)

        if form.is_valid():

            form.save(role='patient')

            messages.success(
                request,
                "Patient account created successfully. Please log in."
            )

            return redirect('login')

    else:
        form = RegistrationForm()

    return render(
        request,
        'accounts/patient_register.html',
        {'form': form}
    )


def doctor_register(request):

    if request.user.is_authenticated:
        return redirect_dashboard(request.user)

    if request.method == 'POST':

        form = RegistrationForm(request.POST)

        if form.is_valid():

            form.save(role='doctor')

            messages.success(
                request,
                "Doctor account created. Please log in and complete your doctor profile."
            )

            return redirect('login')

    else:
        form = RegistrationForm()

    return render(
        request,
        'accounts/doctor_register.html',
        {'form': form}
    )


@login_required
@require_POST
def logout_view(request):

    logout(request)

    messages.success(
        request,
        "You have logged out successfully."
    )

    return redirect('login')

