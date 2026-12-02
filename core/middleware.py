from django.conf import settings
from django.core.cache import cache
from django.shortcuts import render
from django.urls import reverse
from django.utils import translation
from django.utils.translation import gettext as _


class LoginRateLimitMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.method != 'POST' or request.path != reverse('login'):
            return self.get_response(request)
        email = request.POST.get('email', '').strip().lower()
        key = f"login-fail:{request.META.get('REMOTE_ADDR', '')}:{email}"
        if cache.get(key, 0) >= settings.LOGIN_RATE_LIMIT:
            error = _('Слишком много попыток входа. Попробуйте через 5 минут.')
            return render(request, 'accounts/login.html', {'error': error}, status=429)
        response = self.get_response(request)
        if request.user.is_authenticated:
            cache.delete(key)
        else:
            cache.add(key, 0, settings.LOGIN_RATE_WINDOW)
            cache.incr(key)
        return response


class UserLanguageMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and settings.LANGUAGE_COOKIE_NAME not in request.COOKIES:
            profile = getattr(request.user, 'profile', None)
            if profile and profile.language:
                translation.activate(profile.language)
                request.LANGUAGE_CODE = profile.language
        return self.get_response(request)
