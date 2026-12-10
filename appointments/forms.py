
from django import forms
from doctors.models import AppointmentSlot


class AppointmentBookingForm(forms.Form):

    slot = forms.ModelChoiceField(
        queryset=AppointmentSlot.objects.none(),
        empty_label="Select an available time slot",
        widget=forms.Select(attrs={
            'class': 'form-select'
        })
    )

    reason = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 3,
            'placeholder': 'Describe your health concern'
        })
    )

    def __init__(self, *args, doctor=None, **kwargs):
        super().__init__(*args, **kwargs)

        if doctor:
            from django.utils import timezone

            self.fields['slot'].queryset = (
                AppointmentSlot.objects.filter(
                    doctor=doctor,
                    doctor__is_approved=True,
                    is_booked=False,
                    date__gte=timezone.localdate()
                ).order_by('date', 'start_time')
            )

    def clean_slot(self):
        slot = self.cleaned_data['slot']

        if slot.is_booked:
            raise forms.ValidationError(
                "This slot is no longer available."
            )

        return slot
