from django.contrib import admin
from .models import Notification, NotificationSettings


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['user', 'category', 'title', 'is_read', 'created_at']
    list_filter = ['category', 'is_read']
    search_fields = ['user__email', 'title']


@admin.register(NotificationSettings)
class NotificationSettingsAdmin(admin.ModelAdmin):
    list_display = ['user', 'new_movie', 'premiere', 'new_showtime', 'watchlist_start', 'price_change', 'genre', 'email_enabled']
