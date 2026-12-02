from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _

USER = settings.AUTH_USER_MODEL


class FavoriteMovie(models.Model):
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name='favorite_movies')
    movie = models.ForeignKey('movies.Movie', on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['user', 'movie'], name='unique_favorite_movie')]

    def __str__(self):
        return f'{self.user} ♥ {self.movie}'


class FavoriteCinema(models.Model):
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name='favorite_cinemas')
    cinema = models.ForeignKey('cinemas.Cinema', on_delete=models.CASCADE, related_name='favorited_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['user', 'cinema'], name='unique_favorite_cinema')]

    def __str__(self):
        return f'{self.user} ♥ {self.cinema}'


class Watchlist(models.Model):
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name='watchlist')
    movie = models.ForeignKey('movies.Movie', on_delete=models.CASCADE, related_name='watchlisted_by')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['user', 'movie'], name='unique_watchlist')]

    def __str__(self):
        return f'{self.user} → {self.movie}'


class ViewHistory(models.Model):
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name='view_history')
    movie = models.ForeignKey('movies.Movie', on_delete=models.CASCADE, related_name='views')
    viewed_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-viewed_at']
        constraints = [models.UniqueConstraint(fields=['user', 'movie'], name='unique_view_history')]

    def __str__(self):
        return f'{self.user} — {self.movie}'


class TrailerView(models.Model):
    user = models.ForeignKey(USER, on_delete=models.CASCADE, related_name='trailer_views')
    movie = models.ForeignKey('movies.Movie', on_delete=models.CASCADE, related_name='trailer_views')
    viewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-viewed_at']

    def __str__(self):
        return f'{self.user} ▶ {self.movie}'


class BookingRedirect(models.Model):
    user = models.ForeignKey(USER, on_delete=models.SET_NULL, null=True, blank=True, related_name='booking_redirects')
    showtime = models.ForeignKey('showtimes.Showtime', on_delete=models.SET_NULL, null=True, blank=True, related_name='redirects')
    cinema = models.ForeignKey('cinemas.Cinema', on_delete=models.CASCADE, related_name='redirects')
    url = models.URLField(max_length=500)
    seat_label = models.CharField(_('место'), max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} → {self.url}'
