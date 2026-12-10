from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import Role, User


class SignUpForm(UserCreationForm):
    """Staff request an account here. It stays switched off until an admin approves it."""

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.is_active = False  # an admin must approve the request before the person can sign in
        if commit:
            user.save()
        return user


class StaffAuthenticationForm(AuthenticationForm):
    """Sign-in form that tells people whose account is not active yet why they cannot get in."""

    error_messages = {
        **AuthenticationForm.error_messages,
        "inactive": "Your account is not active yet. If you have just requested access, an administrator needs to approve it first.",
    }

    def clean(self):
        username = self.cleaned_data.get("username")
        password = self.cleaned_data.get("password")
        if username is not None and password:
            self.user_cache = authenticate(self.request, username=username, password=password)
            if self.user_cache is None:
                # Only reveal that the account is switched off when the password was right.
                candidate = User.objects.filter(username=username).first()
                if candidate is not None and not candidate.is_active and candidate.check_password(password):
                    raise forms.ValidationError(self.error_messages["inactive"], code="inactive")
                raise self.get_invalid_login_error()
            self.confirm_login_allowed(self.user_cache)
        return self.cleaned_data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")


class UserAdminForm(forms.ModelForm):
    """Lets an admin change someone's role or switch their account on or off."""

    class Meta:
        model = User
        fields = ("role", "is_active")
        labels = {"is_active": "Account active (can log in)"}

    def __init__(self, *args, acting_user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.acting_user = acting_user

    def clean(self):
        cleaned = super().clean()
        if self.acting_user is not None and self.instance.pk == self.acting_user.pk:
            if cleaned.get("role") != Role.ADMIN:
                self.add_error("role", "You cannot remove your own admin role.")
            if cleaned.get("is_active") is False:
                self.add_error("is_active", "You cannot deactivate your own account.")
        return cleaned