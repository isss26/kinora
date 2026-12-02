from django.contrib import admin
from .models import MovieReview, CinemaReview


@admin.register(MovieReview)
class MovieReviewAdmin(admin.ModelAdmin):
    list_display = ['movie', 'author', 'rating', 'created_at']
    list_filter = ['rating']
    search_fields = ['movie__title', 'author__email', 'text']


@admin.register(CinemaReview)
class CinemaReviewAdmin(admin.ModelAdmin):
    list_display = ['cinema', 'author', 'rating', 'hall', 'comfort', 'created_at']
    list_filter = ['rating', 'cinema']
    search_fields = ['cinema__name', 'author__email', 'text']
