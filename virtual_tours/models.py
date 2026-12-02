from django.db import models
from django.utils.translation import gettext_lazy as _


class VirtualTour(models.Model):
    ACCURACY_CHOICES = [('verified', 'Verified'), ('reconstructed', 'Reconstructed'), ('illustrative', 'Illustrative')]
    cinema = models.OneToOneField('cinemas.Cinema', on_delete=models.CASCADE, related_name='tour')
    accuracy = models.CharField(_('точность'), max_length=15, choices=ACCURACY_CHOICES, default='illustrative')
    model_url = models.CharField(_('GLB-модель'), max_length=500, blank=True)
    scene = models.JSONField(_('сцена'), default=dict, blank=True)
    notes = models.TextField(_('заметки'), blank=True)
    sources = models.TextField(_('источники'), blank=True)

    def __str__(self):
        return f'{_("Тур")}: {self.cinema}'


class VirtualTourPoint(models.Model):
    KIND_CHOICES = [
        ('entrance', _('Вход')), ('lobby', _('Холл')), ('tickets', _('Кассы')), ('waiting', _('Зона ожидания')),
        ('corridor', _('Коридор')), ('stairs', _('Лестница')), ('hall_entry', _('Вход в зал')),
    ]
    tour = models.ForeignKey(VirtualTour, on_delete=models.CASCADE, related_name='points')
    floor = models.ForeignKey('cinemas.CinemaFloor', on_delete=models.SET_NULL, null=True, blank=True, related_name='tour_points')
    name = models.CharField(_('название'), max_length=100)
    kind = models.CharField(_('тип'), max_length=12, choices=KIND_CHOICES, default='lobby')
    x = models.FloatField(default=0)
    y = models.FloatField(default=0)
    z = models.FloatField(default=0)
    hall = models.ForeignKey('cinemas.CinemaHall', on_delete=models.SET_NULL, null=True, blank=True, related_name='tour_points')

    class Meta:
        ordering = ['tour', 'id']

    def __str__(self):
        return self.name
