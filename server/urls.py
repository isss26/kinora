from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include
from core.views import HomeView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', HomeView.as_view(), name='home'),
    path('', include('core.urls')),
    path('i18n/', include('django.conf.urls.i18n')),
    path('accounts/', include('accounts.urls')),
    path('movies/', include('movies.urls')),
    path('cinemas/', include('cinemas.urls')),
    path('showtimes/', include('showtimes.urls')),
    path('tours/', include('virtual_tours.urls', namespace='tours')),
    path('reviews/', include('reviews.urls')),
    path('favorites/', include('favorites.urls')),
    path('recommendations/', include('recommendations.urls')),
    path('notifications/', include('notifications.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
