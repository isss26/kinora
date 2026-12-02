from django.contrib import admin

from .models import DataSource, SyncLog


@admin.register(DataSource)
class DataSourceAdmin(admin.ModelAdmin):
    list_display = ['name', 'kind', 'is_active', 'last_success_at', 'has_error']
    list_filter = ['kind', 'is_active']
    search_fields = ['name', 'url']

    @admin.display(boolean=True, description='ошибка')
    def has_error(self, obj):
        return bool(obj.last_error)


@admin.register(SyncLog)
class SyncLogAdmin(admin.ModelAdmin):
    list_display = ['command', 'source', 'status', 'created', 'updated', 'started_at', 'finished_at']
    list_filter = ['status', 'command', 'source']
    readonly_fields = [f.name for f in SyncLog._meta.fields]
