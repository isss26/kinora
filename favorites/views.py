from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import redirect, get_object_or_404
from django.views.generic import TemplateView, View
from cinemas.models import Cinema
from core.services import safe_next
from core.views import wants_json
from movies.models import Movie
from .models import FavoriteMovie, FavoriteCinema, Watchlist


class ToggleView(LoginRequiredMixin, View):
    model = None
    target_model = None
    target_field = ''

    def post(self, request, pk):
        target = get_object_or_404(self.target_model, pk=pk)
        obj, created = self.model.objects.get_or_create(user=request.user, **{self.target_field: target})
        if not created:
            obj.delete()
        if wants_json(request):
            return JsonResponse({'active': created})
        return redirect(safe_next(request, 'favorites:list'))


class ToggleMovieView(ToggleView):
    model = FavoriteMovie
    target_model = Movie
    target_field = 'movie'


class ToggleCinemaView(ToggleView):
    model = FavoriteCinema
    target_model = Cinema
    target_field = 'cinema'


class ToggleWatchlistView(ToggleView):
    model = Watchlist
    target_model = Movie
    target_field = 'movie'


class FavoritesListView(LoginRequiredMixin, TemplateView):
    template_name = 'favorites/list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context.update({
            'favorite_movies': user.favorite_movies.filter(movie__is_deleted=False).select_related('movie').prefetch_related('movie__genres'),
            'favorite_cinemas': user.favorite_cinemas.select_related('cinema'),
            'watchlist': user.watchlist.filter(movie__is_deleted=False).select_related('movie').prefetch_related('movie__genres'),
        })
        return context
