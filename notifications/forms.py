from django import forms
from core.forms import FormStyleMixin
from .models import NotificationSettings


class NotificationSettingsForm(FormStyleMixin, forms.ModelForm):
    class Meta:
        model = NotificationSettings
        exclude = ['user']
