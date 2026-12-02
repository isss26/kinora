from django.contrib import admin
from .models import VirtualTour, VirtualTourPoint


class VirtualTourPointInline(admin.TabularInline):
    model = VirtualTourPoint
    extra = 0


@admin.register(VirtualTour)
class VirtualTourAdmin(admin.ModelAdmin):
    list_display = ['cinema', 'accuracy', 'model_url']
    list_filter = ['accuracy']
    search_fields = ['cinema__name']
    inlines = [VirtualTourPointInline]
