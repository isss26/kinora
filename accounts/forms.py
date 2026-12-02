from django import forms
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm, SetPasswordForm
from django.contrib.auth.password_validation import validate_password
from django.utils.translation import gettext_lazy as _
from core.forms import FormStyleMixin
from .models import User, UserProfile


class RegisterForm(FormStyleMixin, forms.Form):
    name = forms.CharField(label=_('Имя'), max_length=150)
    email = forms.EmailField(label=_('Email'))
    password1 = forms.CharField(label=_('Пароль'), widget=forms.PasswordInput)
    password2 = forms.CharField(label=_('Повторите пароль'), widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        active = User.objects.filter(is_active=True)
        if active.filter(email__iexact=email).exists() or active.filter(username__iexact=email).exists():
            raise forms.ValidationError(_('Пользователь с таким email уже есть'))
        return email

    def clean(self):
        cleaned = super().clean()
        password1, password2 = cleaned.get('password1'), cleaned.get('password2')
        if password1 and password1 != password2:
            self.add_error('password2', _('Пароли не совпадают'))
        elif password1:
            user = User(username=cleaned.get('email', ''), email=cleaned.get('email', ''), first_name=cleaned.get('name', ''))
            try:
                validate_password(password1, user)
            except forms.ValidationError as error:
                self.add_error('password1', error)
        return cleaned

    def save(self):
        data = self.cleaned_data
        User.objects.filter(email__iexact=data['email'], is_active=False).delete()
        return User.objects.create_user(username=data['email'], email=data['email'], password=data['password1'],
                                        first_name=data['name'], is_active=False)


class EmailCodeForm(FormStyleMixin, forms.Form):
    code = forms.CharField(label=_('Код из письма'), min_length=6, max_length=6,
                           widget=forms.TextInput(attrs={'inputmode': 'numeric', 'autocomplete': 'one-time-code',
                                                         'pattern': '[0-9]{6}', 'placeholder': '000000'}))

    def clean_code(self):
        code = self.cleaned_data['code'].strip()
        if not code.isdigit():
            raise forms.ValidationError(_('Код состоит из 6 цифр'))
        return code


class UserEditForm(FormStyleMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'email']
        labels = {'first_name': _('Имя'), 'email': _('Email')}

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError(_('Этот email уже занят'))
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.username = user.email
        if commit:
            user.save()
        return user


class ProfileEditForm(FormStyleMixin, forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['avatar', 'language', 'theme', 'favorite_genres']
        widgets = {'favorite_genres': forms.CheckboxSelectMultiple}

    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar and hasattr(avatar, 'size') and avatar.size > 2 * 1024 * 1024:
            raise forms.ValidationError(_('Аватар должен быть не больше 2 МБ'))
        return avatar


class StyledPasswordChangeForm(FormStyleMixin, PasswordChangeForm):
    pass


class StyledPasswordResetForm(FormStyleMixin, PasswordResetForm):
    pass


class StyledSetPasswordForm(FormStyleMixin, SetPasswordForm):
    pass
