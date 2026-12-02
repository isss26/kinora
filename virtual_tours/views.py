from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.generic import TemplateView, View
from cinemas.models import Cinema, CinemaHall
from .services import scene_payload, hall_payload, WARNINGS, AVAILABILITY_NOTE


class CinemaTourMixin(LoginRequiredMixin):

    def get_cinema(self):
        return get_object_or_404(Cinema.objects.filter(is_active=True), slug=self.kwargs['slug'])

    def get_hall(self, cinema):
        return get_object_or_404(CinemaHall.objects.select_related('floor'), pk=self.kwargs['hall_id'], cinema=cinema)


class TourView(CinemaTourMixin, TemplateView):
    template_name = 'virtual_tours/tour.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cinema = self.get_cinema()
        tour = getattr(cinema, 'tour', None)
        accuracy = tour.accuracy if tour else 'illustrative'
        context.update({
            'cinema': cinema, 'tour': tour, 'accuracy': accuracy, 'warning': WARNINGS[accuracy],
            'halls': cinema.halls.select_related('floor'), 'photos': cinema.photos.all(),
        })
        return context


class HallTourView(CinemaTourMixin, TemplateView):
    template_name = 'virtual_tours/hall.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cinema = self.get_cinema()
        hall = self.get_hall(cinema)
        tour = getattr(cinema, 'tour', None)
        accuracy = 'verified' if hall.layout_verified else (tour.accuracy if tour else 'illustrative')
        context.update({
            'cinema': cinema, 'hall': hall, 'tour': tour, 'accuracy': accuracy, 'warning': WARNINGS[accuracy],
            'availability_note': AVAILABILITY_NOTE,
        })
        return context


class SceneJsonView(CinemaTourMixin, View):

    def get(self, request, slug):
        return JsonResponse(scene_payload(self.get_cinema()), json_dumps_params={'ensure_ascii': False})


class HallJsonView(CinemaTourMixin, View):

    def get(self, request, slug, hall_id):
        hall = self.get_hall(self.get_cinema())
        return JsonResponse(hall_payload(hall), json_dumps_params={'ensure_ascii': False})
