from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('search/', views.SearchView.as_view(), name='search'),
    path('search/suggest/', views.SuggestView.as_view(), name='suggest'),
    path('go/<int:showtime_id>/', views.GoView.as_view(), name='go'),
    path('go/cinema/<slug:slug>/', views.GoCinemaView.as_view(), name='go_cinema'),
    path('theme/', views.SetThemeView.as_view(), name='set_theme'),
]
