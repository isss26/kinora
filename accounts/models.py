from datetime import timedelta
from django.contrib.auth.hashers import check_password
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class User(AbstractUser):
    ROLE_CHOICES = [('user', _('Пользователь')), ('admin', _('Администратор'))]
    email = models.EmailField(_('email'), unique=True)
    role = models.CharField(_('роль'), max_length=10, choices=ROLE_CHOICES, default='user')

    def __str__(self):
        return self.get_full_name() or self.email or self.username


class UserProfile(models.Model):
    LANGUAGE_CHOICES = [('en', 'English'), ('ru', 'Русский'), ('tg', 'Тоҷикӣ')]
    THEME_CHOICES = [('dark', _('Тёмная')), ('light', _('Светлая'))]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(_('аватар'), upload_to='avatars/', blank=True)
    language = models.CharField(_('язык'), max_length=2, choices=LANGUAGE_CHOICES, default='ru')
    theme = models.CharField(_('тема'), max_length=5, choices=THEME_CHOICES, default='dark')
    favorite_genres = models.ManyToManyField('movies.Genre', blank=True, related_name='fans', verbose_name=_('любимые жанры'))

    def __str__(self):
        return f'{_("Профиль")} {self.user}'


class EmailCode(models.Model):
    LIFETIME_MINUTES = 10
    MAX_ATTEMPTS = 10
    RESEND_SECONDS = 30
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='email_code')
    code_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)

    def __str__(self):
        return f'{self.user} — {self.created_at:%d.%m %H:%M}'

    def is_expired(self):
        return timezone.now() > self.created_at + timedelta(minutes=self.LIFETIME_MINUTES)

    def can_resend(self):
        return timezone.now() > self.created_at + timedelta(seconds=self.RESEND_SECONDS)

    def check_code(self, code):
        return check_password(code, self.code_hash)
