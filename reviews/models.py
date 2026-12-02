from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db import models
from django.utils.translation import gettext_lazy as _

RATING_VALIDATORS = [MinValueValidator(1), MaxValueValidator(10)]


class MovieReview(models.Model):
    movie = models.ForeignKey('movies.Movie', on_delete=models.CASCADE, related_name='reviews')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='movie_reviews')
    rating = models.PositiveSmallIntegerField(_('оценка'), validators=RATING_VALIDATORS)
    text = models.TextField(_('отзыв'), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['movie', 'author'], name='unique_movie_review')]

    def __str__(self):
        return f'{self.author} — {self.movie}: {self.rating}'


class CinemaReview(models.Model):
    cinema = models.ForeignKey('cinemas.Cinema', on_delete=models.CASCADE, related_name='reviews')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cinema_reviews')
    rating = models.PositiveSmallIntegerField(_('оценка'), validators=RATING_VALIDATORS)
    hall = models.ForeignKey('cinemas.CinemaHall', on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews', verbose_name=_('зал'))
    comfort = models.PositiveSmallIntegerField(_('комфорт зала'), validators=RATING_VALIDATORS, null=True, blank=True)
    text = models.TextField(_('отзыв'), blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['cinema', 'author'], name='unique_cinema_review')]

    def __str__(self):
        return f'{self.author} — {self.cinema}: {self.rating}'
