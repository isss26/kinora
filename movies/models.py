from django.db import models
from django.urls import reverse
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

TRANSLIT = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'е': 'e', 'ё': 'yo', 'ж': 'zh', 'з': 'z', 'и': 'i',
    'й': 'y', 'к': 'k', 'л': 'l', 'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't',
    'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts', 'ч': 'ch', 'ш': 'sh', 'щ': 'sch', 'ъ': '', 'ы': 'y', 'ь': '',
    'э': 'e', 'ю': 'yu', 'я': 'ya', 'ғ': 'gh', 'ӣ': 'i', 'қ': 'q', 'ӯ': 'u', 'ҳ': 'h', 'ҷ': 'j',
}


def make_slug(text, model, instance_pk=None, manager='objects'):
    base = slugify(''.join(TRANSLIT.get(ch, ch) for ch in text.lower()))[:200] or 'item'
    slug, n = base, 2
    qs = getattr(model, manager)
    while qs.filter(slug=slug).exclude(pk=instance_pk).exists():
        slug = f'{base}-{n}'
        n += 1
    return slug


class Genre(models.Model):
    name = models.CharField(_('название (en)'), max_length=60)
    name_ru = models.CharField(_('название (ru)'), max_length=60, blank=True)
    name_tg = models.CharField(_('название (tg)'), max_length=60, blank=True)
    slug = models.SlugField(unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name_ru or self.name

    def localized_name(self, lang):
        if lang == 'ru' and self.name_ru:
            return self.name_ru
        if lang == 'tg' and self.name_tg:
            return self.name_tg
        return self.name

    def get_absolute_url(self):
        return reverse('movies:genre', args=[self.slug])

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_slug(self.name, Genre, self.pk)
        super().save(*args, **kwargs)


class Person(models.Model):
    name = models.CharField(_('имя'), max_length=150, unique=True)
    photo_url = models.URLField(_('фото'), blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class MovieManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(is_deleted=False)


class Movie(models.Model):
    STATUS_CHOICES = [('now', _('В прокате')), ('soon', _('Скоро')), ('archive', _('Архив'))]
    title = models.CharField(_('название'), max_length=200)
    original_title = models.CharField(_('оригинальное название'), max_length=200, blank=True)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField(_('описание'), blank=True)
    poster_url = models.URLField(_('постер'), max_length=500, blank=True)
    backdrop_url = models.URLField(_('фон'), max_length=500, blank=True)
    trailer_url = models.URLField(_('трейлер'), max_length=500, blank=True)
    genres = models.ManyToManyField(Genre, blank=True, related_name='movies', verbose_name=_('жанры'))
    directors = models.ManyToManyField(Person, blank=True, related_name='directed', verbose_name=_('режиссёры'))
    cast = models.ManyToManyField(Person, blank=True, related_name='acted', verbose_name=_('в ролях'))
    year = models.PositiveSmallIntegerField(_('год'), null=True, blank=True)
    duration_min = models.PositiveSmallIntegerField(_('длительность, мин'), null=True, blank=True)
    country = models.CharField(_('страна'), max_length=100, blank=True)
    age_rating = models.CharField(_('возраст'), max_length=10, blank=True)
    languages = models.CharField(_('языки'), max_length=100, blank=True)
    formats = models.CharField(_('форматы'), max_length=100, blank=True)
    is_animation = models.BooleanField(_('мультфильм'), default=False)
    release_date = models.DateField(_('дата выхода'), null=True, blank=True)
    status = models.CharField(_('статус'), max_length=10, choices=STATUS_CHOICES, default='now')
    external_rating = models.DecimalField(_('внешний рейтинг'), max_digits=3, decimal_places=1, null=True, blank=True)
    external_rating_source = models.CharField(_('источник рейтинга'), max_length=100, blank=True)
    source = models.ForeignKey('integrations.DataSource', on_delete=models.SET_NULL, null=True, blank=True, related_name='movies')
    source_url = models.URLField(_('ссылка на источник'), max_length=500, blank=True)
    search_text = models.TextField(blank=True, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(_('удалён'), default=False)

    objects = MovieManager()
    all_objects = models.Manager()

    class Meta:
        ordering = ['-release_date', 'title']
        indexes = [models.Index(fields=['status', 'is_deleted'])]
        base_manager_name = 'all_objects'

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('movies:detail', args=[self.slug])

    def build_search_text(self):
        parts = [self.title, self.original_title, self.country]
        if self.pk:
            for g in self.genres.all():
                parts += [g.name, g.name_ru, g.name_tg]
            parts += [p.name for p in self.directors.all()] + [p.name for p in self.cast.all()]
        return ' '.join(p for p in parts if p).lower()

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = make_slug(self.title, Movie, self.pk, manager='all_objects')
        self.search_text = self.build_search_text()
        super().save(*args, **kwargs)

    def soft_delete(self):
        self.is_deleted = True
        self.save(update_fields=['is_deleted', 'updated_at'])

    def restore(self):
        self.is_deleted = False
        self.save(update_fields=['is_deleted', 'updated_at'])

    def delete(self, *args, **kwargs):
        self.soft_delete()

    def hard_delete(self):
        super().delete()
