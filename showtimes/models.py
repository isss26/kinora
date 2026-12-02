from django.db import models
from django.utils.translation import gettext_lazy as _


class Showtime(models.Model):
    movie = models.ForeignKey('movies.Movie', on_delete=models.CASCADE, related_name='showtimes')
    cinema = models.ForeignKey('cinemas.Cinema', on_delete=models.CASCADE, related_name='showtimes')
    hall = models.ForeignKey('cinemas.CinemaHall', on_delete=models.SET_NULL, null=True, blank=True, related_name='showtimes')
    starts_at = models.DateTimeField(_('начало'))
    format = models.CharField(_('формат'), max_length=20, blank=True)
    language = models.CharField(_('язык'), max_length=30, blank=True)
    price = models.DecimalField(_('цена, TJS'), max_digits=8, decimal_places=2, null=True, blank=True)
    price_verified = models.BooleanField(_('цена подтверждена'), default=False)
    price_is_min = models.BooleanField(_('минимальная цена («от»)'), default=False)
    tickets_url = models.URLField(_('покупка билета'), max_length=500, blank=True)
    source = models.ForeignKey('integrations.DataSource', on_delete=models.SET_NULL, null=True, blank=True, related_name='showtimes')
    external_id = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['starts_at']
        constraints = [models.UniqueConstraint(fields=['cinema', 'movie', 'starts_at', 'hall'], name='unique_showtime')]
        indexes = [models.Index(fields=['starts_at'])]

    def __str__(self):
        return f'{self.movie} — {self.cinema} {self.starts_at:%d.%m %H:%M}'
