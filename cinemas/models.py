from django.db import models
from django.urls import reverse
from django.utils.translation import gettext_lazy as _
from movies.models import make_slug


class Cinema(models.Model):
    name = models.CharField(_('название'), max_length=150)
    slug = models.SlugField(max_length=170, unique=True, blank=True)
    logo_url = models.URLField(_('логотип'), max_length=500, blank=True)
    address = models.CharField(_('адрес'), max_length=255, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    phone = models.CharField(_('телефон'), max_length=100, blank=True)
    email = models.EmailField(blank=True)
    website = models.URLField(_('сайт'), max_length=500, blank=True)
    tickets_url = models.URLField(_('покупка билетов'), max_length=500, blank=True)
    instagram = models.URLField(max_length=500, blank=True)
    description = models.TextField(_('описание'), blank=True)
    floors_count = models.PositiveSmallIntegerField(_('этажей'), null=True, blank=True)
    halls_count = models.PositiveSmallIntegerField(_('залов'), null=True, blank=True)
    formats = models.CharField(_('форматы'), max_length=100, blank=True)
    is_active = models.BooleanField(_('работает'), default=True)
    source = models.ForeignKey('integrations.DataSource', on_delete=models.SET_NULL, null=True, blank=True, related_name='cinemas')
    source_url = models.URLField(_('ссылка на источник'), max_length=500, blank=True)
    verified_at = models.DateTimeField(_('проверено'), null=True, blank=True)
    search_text = models.TextField(blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('cinemas:detail', args=[self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_slug(self.name, Cinema, self.pk)
        self.search_text = ' '.join([self.name, self.address]).lower()
        super().save(*args, **kwargs)


class CinemaPhoto(models.Model):
    KIND_CHOICES = [('exterior', _('Снаружи')), ('interior', _('Внутри')), ('hall', _('Зал')), ('plan', _('План'))]
    cinema = models.ForeignKey(Cinema, on_delete=models.CASCADE, related_name='photos')
    image_url = models.URLField(_('фото'), max_length=500)
    kind = models.CharField(_('тип'), max_length=10, choices=KIND_CHOICES, default='exterior')
    caption = models.CharField(_('подпись'), max_length=200, blank=True)
    source_url = models.URLField(_('источник'), max_length=500, blank=True)

    class Meta:
        ordering = ['cinema', 'kind', 'id']

    def __str__(self):
        return f'{self.cinema} — {self.get_kind_display()}'


class CinemaFloor(models.Model):
    cinema = models.ForeignKey(Cinema, on_delete=models.CASCADE, related_name='floors')
    number = models.SmallIntegerField(_('номер'))
    name = models.CharField(_('название'), max_length=100, blank=True)

    class Meta:
        ordering = ['cinema', 'number']
        constraints = [models.UniqueConstraint(fields=['cinema', 'number'], name='unique_cinema_floor')]

    def __str__(self):
        return self.name or f'{_("Этаж")} {self.number}'


class CinemaHall(models.Model):
    cinema = models.ForeignKey(Cinema, on_delete=models.CASCADE, related_name='halls')
    floor = models.ForeignKey(CinemaFloor, on_delete=models.SET_NULL, null=True, blank=True, related_name='halls')
    name = models.CharField(_('название'), max_length=100)
    rows = models.PositiveSmallIntegerField(_('рядов'), null=True, blank=True)
    seats_per_row = models.PositiveSmallIntegerField(_('мест в ряду'), null=True, blank=True)
    capacity = models.PositiveSmallIntegerField(_('вместимость'), null=True, blank=True)
    formats = models.CharField(_('форматы'), max_length=100, blank=True)
    is_vip = models.BooleanField('VIP', default=False)
    layout = models.JSONField(_('схема'), default=dict, blank=True)
    layout_verified = models.BooleanField(_('схема подтверждена'), default=False)

    class Meta:
        ordering = ['cinema', 'name']
        constraints = [models.UniqueConstraint(fields=['cinema', 'name'], name='unique_cinema_hall')]

    def __str__(self):
        return f'{self.cinema} — {self.name}'

    def build_seats(self):
        rows = (self.layout or {}).get('rows') or []
        if not rows and self.rows and self.seats_per_row:
            rows = [{'label': str(i), 'seats': self.seats_per_row} for i in range(1, self.rows + 1)]
        self.seats.all().delete()
        seats = []
        for index, row in enumerate(rows, start=1):
            label = str(row.get('label', index))
            row_number = int(label) if label.isdigit() else index
            for number in range(1, int(row.get('seats', 0)) + 1):
                seats.append(Seat(hall=self, row=row_number, number=number,
                                  category=row.get('category', 'standard'), price=row.get('price')))
        Seat.objects.bulk_create(seats)
        if seats and not self.capacity:
            self.capacity = len(seats)
            self.save(update_fields=['capacity'])
        return len(seats)


class Seat(models.Model):
    CATEGORY_CHOICES = [('standard', _('Стандарт')), ('vip', 'VIP'), ('love', _('Диван для двоих')), ('accessible', _('Для маломобильных'))]
    hall = models.ForeignKey(CinemaHall, on_delete=models.CASCADE, related_name='seats')
    row = models.PositiveSmallIntegerField(_('ряд'))
    number = models.PositiveSmallIntegerField(_('место'))
    category = models.CharField(_('категория'), max_length=12, choices=CATEGORY_CHOICES, default='standard')
    price = models.DecimalField(_('цена, TJS'), max_digits=8, decimal_places=2, null=True, blank=True)

    class Meta:
        ordering = ['hall', 'row', 'number']
        constraints = [models.UniqueConstraint(fields=['hall', 'row', 'number'], name='unique_hall_seat')]

    def __str__(self):
        return f'{_("Ряд")} {self.row}, {_("место")} {self.number}'
