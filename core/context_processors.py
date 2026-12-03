from django.conf import settings
from .permissions import is_admin


def site(request):
    theme = request.COOKIES.get('theme')
    if request.user.is_authenticated:
        profile = getattr(request.user, 'profile', None)
        if profile:
            theme = profile.theme
    return {
        'theme': theme if theme in ('dark', 'light') else 'dark',
        'LANGUAGES': settings.LANGUAGES,
        'is_admin': is_admin(request.user),
    }
