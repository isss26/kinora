from django.urls import path
from . import views

app_name = 'tours'

urlpatterns = [
    path('<slug:slug>/', views.TourView.as_view(), name='tour'),
    path('<slug:slug>/scene.json', views.SceneJsonView.as_view(), name='scene_json'),
    path('<slug:slug>/hall/<int:hall_id>/', views.HallTourView.as_view(), name='hall'),
    path('<slug:slug>/hall/<int:hall_id>.json', views.HallJsonView.as_view(), name='hall_json'),
]
