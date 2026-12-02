from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Genre, Person, Movie


@admin.register(Genre)
class GenreAdmin(admin.ModelAdmin):
    list_display = ['name', 'name_ru', 'name_tg', 'slug']
    search_fields = ['name', 'name_ru', 'name_tg']
    prepopulated_fields = {'slug': ['name']}


@admin.register(Person)
class PersonAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(Movie)
class MovieAdmin(admin.ModelAdmin):
    list_display = ['title', 'year', 'status', 'is_animation', 'release_date', 'external_rating', 'is_deleted', 'updated_at']
    list_filter = ['status', 'is_animation', 'is_deleted', 'genres', 'source']
    search_fields = ['title', 'original_title', 'slug']
    filter_horizontal = ['genres', 'directors', 'cast']
    readonly_fields = ['updated_at']
    actions = ['soft_delete_movies', 'restore_movies']

    def get_queryset(self, request):
        return Movie.all_objects.all()

    def get_actions(self, request):
        actions = super().get_actions(request)
        actions.pop('delete_selected', None)
        return actions

    @admin.action(description=_('Скрыть (soft delete)'))
    def soft_delete_movies(self, request, queryset):
        queryset.update(is_deleted=True)

    @admin.action(description=_('Восстановить'))
    def restore_movies(self, request, queryset):
        queryset.update(is_deleted=False)
