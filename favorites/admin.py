from django.contrib import admin
from .models import FavoriteMovie, FavoriteCinema, Watchlist, ViewHistory, TrailerView, BookingRedirect


@admin.register(FavoriteMovie, Watchlist, ViewHistory, TrailerView)
class UserMovieAdmin(admin.ModelAdmin):
    list_display = ['user', 'movie']
    search_fields = ['user__email', 'movie__title']


@admin.register(FavoriteCinema)
class FavoriteCinemaAdmin(admin.ModelAdmin):
    list_display = ['user', 'cinema', 'created_at']
    search_fields = ['user__email', 'cinema__name']


@admin.register(BookingRedirect)
class BookingRedirectAdmin(admin.ModelAdmin):
    list_display = ['user', 'cinema', 'showtime', 'seat_label', 'url', 'created_at']
    list_filter = ['cinema']
    search_fields = ['user__email', 'url']
    readonly_fields = ['user', 'showtime', 'cinema', 'url', 'seat_label', 'created_at']
