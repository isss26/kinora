from django.contrib import admin
from django.utils.translation import gettext_lazy as _
from .models import Cinema, CinemaPhoto, CinemaFloor, CinemaHall, Seat


class CinemaPhotoInline(admin.TabularInline):
    model = CinemaPhoto
    extra = 0


class CinemaFloorInline(admin.TabularInline):
    model = CinemaFloor
    extra = 0


class CinemaHallInline(admin.TabularInline):
    model = CinemaHall
    extra = 0
    fields = ['name', 'floor', 'rows', 'seats_per_row', 'capacity', 'formats', 'is_vip', 'layout_verified']
    show_change_link = True


class SeatInline(admin.TabularInline):
    model = Seat
    extra = 0


@admin.register(Cinema)
class CinemaAdmin(admin.ModelAdmin):
    list_display = ['name', 'address', 'phone', 'halls_count', 'is_active', 'verified_at', 'source']
    list_filter = ['is_active', 'source']
    search_fields = ['name', 'address', 'phone']
    readonly_fields = ['updated_at']
    inlines = [CinemaPhotoInline, CinemaFloorInline, CinemaHallInline]


@admin.register(CinemaHall)
class CinemaHallAdmin(admin.ModelAdmin):
    list_display = ['name', 'cinema', 'floor', 'capacity', 'is_vip', 'layout_verified']
    list_filter = ['cinema', 'is_vip', 'layout_verified']
    search_fields = ['name', 'cinema__name']
    inlines = [SeatInline]
    actions = ['rebuild_seats']

    @admin.action(description=_('Пересоздать кресла по схеме'))
    def rebuild_seats(self, request, queryset):
        for hall in queryset:
            hall.build_seats()


@admin.register(CinemaPhoto)
class CinemaPhotoAdmin(admin.ModelAdmin):
    list_display = ['cinema', 'kind', 'caption']
    list_filter = ['kind', 'cinema']


@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ['hall', 'row', 'number', 'category', 'price']
    list_filter = ['category', 'hall__cinema']
