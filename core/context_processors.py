from django.conf import settings
from .permissions import is_admin


def site(request):
    theme = request.COOKIES.get('theme')
    unread = 0
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        if profile:
            theme = profile.theme
        unread = request.user.notifications.filter(is_read=False).count()
    return {
        'theme': theme if theme in ('dark', 'light') else 'dark',
        'unread_notifications_count': unread,
        'LANGUAGES': settings.LANGUAGES,
        'is_admin': is_admin(request.user),
    }
