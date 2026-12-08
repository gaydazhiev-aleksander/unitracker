from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from accounts.models import AppUser, Profile
from common.forms import BootstrapFormMixin


class RegisterForm(BootstrapFormMixin, UserCreationForm):
    DUPLICATE_EMAIL_MESSAGE = 'An account with this email already exists.'

    class Meta(UserCreationForm.Meta):
        model = AppUser
        fields = ('username', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['username'].label = 'Username'
        self.fields['username'].widget.attrs['placeholder'] = 'Choose a username'

        self.fields['email'].label = 'Email'
        self.fields['email'].widget.attrs['placeholder'] = 'you@example.com'
        self.fields['email'].help_text = "We'll send deadline reminders here."

        self.fields['password1'].label = 'Password'
        self.fields['password1'].widget.attrs['placeholder'] = 'Enter a password'

        self.fields['password2'].label = 'Confirm password'
        self.fields['password2'].widget.attrs['placeholder'] = 'Repeat the password'

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()

        if AppUser.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError(self.DUPLICATE_EMAIL_MESSAGE)

        return email


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields['username'].label = 'Username'
        self.fields['username'].widget.attrs['placeholder'] = 'Your username'

        self.fields['password'].label = 'Password'
        self.fields['password'].widget.attrs['placeholder'] = 'Your password'


class ProfileEditForm(BootstrapFormMixin, forms.ModelForm):
    username = forms.CharField(
        disabled=True,
        required=False,
        label='Username',
    )

    field_order = ('username', 'school', 'graduation_year', 'target_countries', 'bio', 'avatar')

    class Meta:
        model = Profile
        fields = ('school', 'graduation_year', 'target_countries', 'bio', 'avatar')
        labels = {
            'school': 'School',
            'graduation_year': 'Graduation year',
            'target_countries': 'Target countries',
            'bio': 'About you',
            'avatar': 'Profile picture',
        }
        widgets = {
            'school': forms.TextInput(attrs={'placeholder': 'e.g. 1st English Language School'}),
            'graduation_year': forms.NumberInput(attrs={'placeholder': 'e.g. 2027'}),
            'target_countries': forms.TextInput(attrs={'placeholder': 'e.g. UK, Netherlands'}),
            'bio': forms.Textarea(attrs={'rows': 4, 'placeholder': 'A few words about your goals'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance.pk:
            self.fields['username'].initial = self.instance.user.username