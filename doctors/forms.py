from datetime import datetime

from django import forms
from django.utils import timezone

from .models import DoctorAvailability, DoctorProfile, Specialization


class SpecializationForm(forms.ModelForm):

    class Meta:
        model = Specialization
        fields = ['name', 'description']

        widgets = {
            'name': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'e.g. Cardiology',
                }
            ),
            'description': forms.Textarea(
                attrs={
                    'class': 'form-control',
                    'rows': 3,
                    'placeholder': 'Brief description of this specialty (optional)',
                }
            ),
        }

    def clean_name(self):
        name = self.cleaned_data['name'].strip()
        qs = Specialization.objects.filter(name__iexact=name)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError(
                "This specialization already exists."
            )
        return name


class DoctorProfileForm(forms.ModelForm):

    new_specialization = forms.CharField(
        required=False,
        max_length=100,
        label="Or Add New Specialization",
        widget=forms.TextInput(
            attrs={
                'class': 'form-control',
                'placeholder': 'Type a new specialization if not listed above',
            }
        ),
    )

    class Meta:
        model = DoctorProfile
        fields = [
            'specialization',
            'new_specialization',
            'qualification',
            'experience',
            'consultation_fee',
            'bio',
            'profile_image',
        ]

        widgets = {
            'specialization': forms.Select(
                attrs={'class': 'form-select'}
            ),
            'qualification': forms.TextInput(
                attrs={'class': 'form-control'}
            ),
            'experience': forms.NumberInput(
                attrs={'class': 'form-control', 'min': 0}
            ),
            'consultation_fee': forms.NumberInput(
                attrs={'class': 'form-control', 'min': 0.01, 'step': '0.01'}
            ),
            'bio': forms.Textarea(
                attrs={'class': 'form-control', 'rows': 4}
            ),
            'profile_image': forms.ClearableFileInput(
                attrs={'class': 'form-control'}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['specialization'].required = False
        self.fields['specialization'].empty_label = "Select specialization"
        self.fields['specialization'].queryset = Specialization.objects.all().order_by('name')

    def clean(self):
        cleaned_data = super().clean()
        specialization = cleaned_data.get('specialization')
        new_specialization = (cleaned_data.get('new_specialization') or '').strip()
        cleaned_data['new_specialization'] = new_specialization

        if not specialization and not new_specialization:
            self.add_error(
                'specialization',
                "Please select a specialization or enter a new one."
            )

        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        new_specialization = self.cleaned_data.get('new_specialization')

        if new_specialization:
            spec = Specialization.objects.filter(
                name__iexact=new_specialization
            ).first()
            if not spec:
                spec = Specialization.objects.create(name=new_specialization)
            instance.specialization = spec

        if commit:
            instance.save()
        return instance


class DoctorAvailabilityForm(forms.ModelForm):

    class Meta:
        model = DoctorAvailability
        fields = [
            'date',
            'start_time',
            'end_time',
            'slot_duration',
        ]

        widgets = {
            'date': forms.DateInput(
                attrs={
                    'class': 'form-control',
                    'type': 'date'
                }
            ),
            'start_time': forms.TimeInput(
                attrs={
                    'class': 'form-control',
                    'type': 'time'
                }
            ),
            'end_time': forms.TimeInput(
                attrs={
                    'class': 'form-control',
                    'type': 'time'
                }
            ),
            'slot_duration': forms.Select(
                choices=[
                    (15, '15 minutes'),
                    (30, '30 minutes'),
                    (60, '60 minutes'),
                ],
                attrs={'class': 'form-select'}
            ),
        }

    def clean(self):

        cleaned_data = super().clean()

        selected_date = cleaned_data.get('date')
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')
        duration = cleaned_data.get('slot_duration')

        if not all([
            selected_date,
            start_time,
            end_time,
            duration
        ]):
            return cleaned_data

        if selected_date < timezone.localdate():
            raise forms.ValidationError(
                "Availability date cannot be in the past."
            )

        if start_time >= end_time:
            raise forms.ValidationError(
                "End time must be later than start time."
            )

        start = datetime.combine(selected_date, start_time)
        end = datetime.combine(selected_date, end_time)

        total_minutes = (end - start).total_seconds() / 60

        if total_minutes % duration != 0:
            raise forms.ValidationError(
                "Working hours must be divisible by slot duration."
            )

        return cleaned_data
