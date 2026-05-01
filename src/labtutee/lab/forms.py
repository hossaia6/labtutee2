from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.contrib.auth.models import User
from .models import LabSession, TutorWhitelist, LecturerWhitelist, Degree


LECTURER_DOMAIN = '@dcu.ie'
TUTOR_DOMAIN    = '@mail.dcu.ie'


class RegistrationEmailForm(forms.Form):
    email = forms.EmailField(
        label='DCU Email Address',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'yourname@dcu.ie or yourname@mail.dcu.ie',
            'autofocus': True,
        }),
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        # @mail.dcu.ie — student only (tutors use their @dcu.ie account)
        if email.endswith(TUTOR_DOMAIN):
            return email
        # @dcu.ie — must be on tutor whitelist OR lecturer whitelist
        if email.endswith(LECTURER_DOMAIN):
            on_tutor_wl    = TutorWhitelist.objects.filter(email__iexact=email).exists()
            on_lecturer_wl = LecturerWhitelist.objects.filter(email__iexact=email).exists()
            if not on_tutor_wl and not on_lecturer_wl:
                raise ValidationError(
                    "Your @dcu.ie email hasn't been approved for registration. "
                    "Contact the site administrator."
                )
            return email
        raise ValidationError(
            "Only @dcu.ie or @mail.dcu.ie addresses are accepted."
        )

    def get_role(self):
        email = self.cleaned_data.get('email', '')
        # student account
        if email.endswith(TUTOR_DOMAIN):
            return 'Students'
        # tutor whitelist checked before domain so @dcu.ie tutors
        # are not assigned as lecturers
        if TutorWhitelist.objects.filter(email__iexact=email).exists():
            return 'Tutors'
        return 'Lecturers'


class VerificationCodeForm(forms.Form):
    code = forms.CharField(
        max_length=6, min_length=6,
        label='Verification Code',
        widget=forms.TextInput(attrs={
            'class': 'form-control form-control-lg',
            'placeholder': '· · · · · ·',
            'style': 'text-align:center; letter-spacing:.35em; font-weight:700; font-size:1.25rem;',
            'autofocus': True,
            'inputmode': 'numeric',
            'pattern': '[0-9]{6}',
        }),
    )

    def clean_code(self):
        code = self.cleaned_data['code'].strip()
        if not code.isdigit():
            raise ValidationError("The code must be 6 digits.")
        return code


class CompleteRegistrationForm(UserCreationForm):
    # used for lecturers and tutors
    first_name = forms.CharField(max_length=100, required=True,
                                  widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name  = forms.CharField(max_length=100, required=True,
                                  widget=forms.TextInput(attrs={'class': 'form-control'}))

    class Meta:
        model  = User
        fields = ['first_name', 'last_name', 'username', 'password1', 'password2']
        widgets = {'username': forms.TextInput(attrs={'class': 'form-control'})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs['class'] = 'form-control'
        self.fields['password2'].widget.attrs['class'] = 'form-control'


class StudentCompleteRegistrationForm(UserCreationForm):
    # students also need to provide their student id and degree
    first_name = forms.CharField(max_length=100, required=True,
                                  widget=forms.TextInput(attrs={'class': 'form-control'}))
    last_name  = forms.CharField(max_length=100, required=True,
                                  widget=forms.TextInput(attrs={'class': 'form-control'}))
    student_id = forms.CharField(
        max_length=20,
        label='Student ID Number',
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'e.g. 12345678',
            'inputmode': 'numeric',
            'pattern': '[0-9]+',
        }),
    )
    degree = forms.ModelChoiceField(
        queryset=Degree.objects.filter(is_active=True).order_by('name'),
        label='Degree Programme',
        empty_label='— Select your degree —',
        widget=forms.Select(attrs={'class': 'form-control'}),
    )

    class Meta:
        model  = User
        fields = ['first_name', 'last_name', 'student_id', 'degree', 'username', 'password1', 'password2']
        widgets = {'username': forms.TextInput(attrs={'class': 'form-control'})}

    field_order = ['first_name', 'last_name', 'student_id', 'degree', 'username', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password1'].widget.attrs['class'] = 'form-control'
        self.fields['password2'].widget.attrs['class'] = 'form-control'

    def clean_student_id(self):
        sid = self.cleaned_data['student_id'].strip()
        if not sid.isdigit():
            raise ValidationError("Student ID must contain numbers only.")
        from .models import StudentProfile
        if StudentProfile.objects.filter(student_id=sid).exists():
            raise ValidationError("An account with this student ID already exists.")
        return sid


class TutorWhitelistForm(forms.Form):
    email = forms.EmailField(
        label='Tutor Email (@dcu.ie)',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'tutorname@dcu.ie',
        }),
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if not email.endswith('@dcu.ie'):
            raise ValidationError("Only @dcu.ie addresses can be whitelisted as tutors.")
        if TutorWhitelist.objects.filter(email__iexact=email).exists():
            raise ValidationError("This email is already on the whitelist.")
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email


class DegreeForm(forms.ModelForm):
    class Meta:
        model  = Degree
        fields = ['name', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. BSc Computer Science',
            }),
        }


class CreateSessionForm(forms.ModelForm):
    starts_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
        label='Start Time',
        input_formats=['%Y-%m-%dT%H:%M'],
    )
    ends_at = forms.DateTimeField(
        required=False,
        widget=forms.DateTimeInput(attrs={'type': 'datetime-local', 'class': 'form-control'}),
        label='End Time (session auto-closes at this time)',
        input_formats=['%Y-%m-%dT%H:%M'],
    )

    class Meta:
        model  = LabSession
        fields = ['session_name', 'starts_at', 'ends_at']
        labels = {'session_name': 'Session Name'}
        widgets = {
            'session_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'e.g. CSC1100_2026_W10',
                'autocomplete': 'off',
                'id': 'session-name-input',
            }),
        }

    def clean(self):
        cleaned = super().clean()
        starts  = cleaned.get('starts_at')
        ends    = cleaned.get('ends_at')
        if starts and ends and ends <= starts:
            raise ValidationError("End time must be after start time.")
        return cleaned