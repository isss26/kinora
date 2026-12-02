from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    path('movie/<slug:slug>/new/', views.MovieReviewCreateView.as_view(), name='movie_create'),
    path('movie/<int:pk>/edit/', views.MovieReviewUpdateView.as_view(), name='movie_edit'),
    path('movie/<int:pk>/delete/', views.MovieReviewDeleteView.as_view(), name='movie_delete'),
    path('cinema/<slug:slug>/new/', views.CinemaReviewCreateView.as_view(), name='cinema_create'),
    path('cinema/<int:pk>/edit/', views.CinemaReviewUpdateView.as_view(), name='cinema_edit'),
    path('cinema/<int:pk>/delete/', views.CinemaReviewDeleteView.as_view(), name='cinema_delete'),
]
