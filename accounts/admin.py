from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, UserProfile


class UserProfileInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    filter_horizontal = ['favorite_genres']


@admin.register(User)
class KinoraUserAdmin(UserAdmin):
    list_display = ['email', 'first_name', 'role', 'is_active', 'is_staff', 'date_joined']
    list_filter = ['role', 'is_active', 'is_staff']
    search_fields = ['email', 'first_name', 'last_name', 'username']
    ordering = ['-date_joined']
    fieldsets = UserAdmin.fieldsets + (('KINORA', {'fields': ['role']}),)
    inlines = [UserProfileInline]
