from django.urls import path
from . import views

app_name = 'movies'

urlpatterns = [
    path('', views.MovieListView.as_view(), name='list'),
    path('cartoons/', views.CartoonListView.as_view(), name='cartoons'),
    path('soon/', views.SoonListView.as_view(), name='soon'),
    path('genre/<slug:slug>/', views.GenreMovieListView.as_view(), name='genre'),
    path('<slug:slug>/', views.MovieDetailView.as_view(), name='detail'),
    path('<slug:slug>/trailer/', views.MovieTrailerView.as_view(), name='trailer'),
]
