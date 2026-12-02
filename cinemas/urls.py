from django.urls import path
from . import views

app_name = 'cinemas'

urlpatterns = [
    path('', views.CinemaListView.as_view(), name='list'),
    path('<slug:slug>/', views.CinemaDetailView.as_view(), name='detail'),
    path('<slug:slug>/halls/<int:pk>/', views.HallView.as_view(), name='hall'),
]
