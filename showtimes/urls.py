from django.urls import path
from . import views

app_name = 'showtimes'

urlpatterns = [
    path('', views.ShowtimeListView.as_view(), name='list'),
]
