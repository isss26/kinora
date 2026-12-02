from django.urls import path
from . import views

app_name = 'favorites'

urlpatterns = [
    path('', views.FavoritesListView.as_view(), name='list'),
    path('movie/<int:pk>/toggle/', views.ToggleMovieView.as_view(), name='toggle_movie'),
    path('cinema/<int:pk>/toggle/', views.ToggleCinemaView.as_view(), name='toggle_cinema'),
    path('watchlist/<int:pk>/toggle/', views.ToggleWatchlistView.as_view(), name='toggle_watchlist'),
]
