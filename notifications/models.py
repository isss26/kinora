from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class Notification(models.Model):
    CATEGORY_CHOICES = [
        ('new_movie', _('Новый фильм')), ('premiere', _('Премьера')), ('new_showtime', _('Новый сеанс')),
        ('watchlist_start', _('Фильм из «Хочу посмотреть» в прокате')), ('price_change', _('Изменение цены')),
        ('genre', _('Новинка любимого жанра')),
    ]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notifications')
    category = models.CharField(_('категория'), max_length=20, choices=CATEGORY_CHOICES)
    title = models.CharField(_('заголовок'), max_length=200)
    text = models.TextField(_('текст'), blank=True)
    url = models.CharField(max_length=500, blank=True)
    is_read = models.BooleanField(_('прочитано'), default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['user', 'is_read'])]

    def __str__(self):
        return f'{self.user}: {self.title}'


class NotificationSettings(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='notification_settings')
    new_movie = models.BooleanField(_('Новые фильмы'), default=True)
    premiere = models.BooleanField(_('Премьеры'), default=True)
    new_showtime = models.BooleanField(_('Новые сеансы'), default=True)
    watchlist_start = models.BooleanField(_('Фильмы из «Хочу посмотреть»'), default=True)
    price_change = models.BooleanField(_('Изменение цен'), default=True)
    genre = models.BooleanField(_('Новинки любимых жанров'), default=True)
    email_enabled = models.BooleanField(_('Дублировать на email'), default=False)

    def __str__(self):
        return f'{_("Настройки уведомлений")} {self.user}'
