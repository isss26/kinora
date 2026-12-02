from django.contrib import admin
from .models import Showtime


@admin.register(Showtime)
class ShowtimeAdmin(admin.ModelAdmin):
    list_display = ['movie', 'cinema', 'hall', 'starts_at', 'format', 'language', 'price', 'price_verified', 'source']
    list_filter = ['cinema', 'format', 'language', 'price_verified', 'source']
    search_fields = ['movie__title', 'cinema__name', 'external_id']
    date_hierarchy = 'starts_at'
    list_select_related = ['movie', 'cinema', 'hall', 'source']
    readonly_fields = ['source', 'external_id', 'updated_at']
