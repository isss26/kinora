from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count, Q
from django.utils import timezone
from django.views.generic import ListView, DetailView
from favorites.models import FavoriteCinema
from showtimes.services import upcoming, group_by
from virtual_tours.services import AVAILABILITY_NOTE
from .models import Cinema, CinemaHall


def hall_accuracy(hall):
    if hall.layout_verified:
        return 'verified'
    tour = getattr(hall.cinema, 'tour', None)
    return tour.accuracy if tour else 'illustrative'


class CinemaListView(ListView):
    model = Cinema
    template_name = 'cinemas/cinema_list.html'
    context_object_name = 'cinemas'

    def get_queryset(self):
        today = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
        return Cinema.objects.filter(is_active=True).annotate(
            avg_rating=Avg('reviews__rating'),
            showtimes_count=Count('showtimes', filter=Q(showtimes__starts_at__gte=today), distinct=True),
        ).order_by('name')


class CinemaDetailView(DetailView):
    model = Cinema
    template_name = 'cinemas/cinema_detail.html'
    context_object_name = 'cinema'

    def get_queryset(self):
        return Cinema.objects.filter(is_active=True).prefetch_related('photos', 'floors', 'halls__floor')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cinema, user = self.object, self.request.user
        context['photos'] = cinema.photos.all()
        context['floors'] = cinema.floors.all()
        context['halls'] = cinema.halls.select_related('floor')
        context['rating'] = cinema.reviews.aggregate(avg=Avg('rating'), comfort=Avg('comfort'), count=Count('id'))
        context['reviews'] = cinema.reviews.select_related('author', 'hall')
        context['tour'] = getattr(cinema, 'tour', None)
        context['is_short'] = not user.is_authenticated
        context['showtimes_by_movie'] = []
        context['is_favorite'] = False
        context['my_review'] = None
        if user.is_authenticated:
            showtimes = upcoming(cinema.showtimes.select_related('movie', 'hall')).filter(movie__is_deleted=False)[:300]
            context['showtimes_by_movie'] = group_by(showtimes, 'movie')
            context['is_favorite'] = FavoriteCinema.objects.filter(user=user, cinema=cinema).exists()
            context['my_review'] = cinema.reviews.filter(author=user).first()
        return context


class HallView(LoginRequiredMixin, DetailView):
    template_name = 'cinemas/hall.html'
    context_object_name = 'hall'

    def get_queryset(self):
        return CinemaHall.objects.select_related('cinema', 'floor').filter(cinema__slug=self.kwargs['slug'])

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        hall = self.object
        seats = list(hall.seats.all())
        rows = {}
        for seat in seats:
            rows.setdefault(seat.row, []).append(seat)
        context.update({
            'cinema': hall.cinema,
            'seats': seats,
            'rows': sorted(rows.items()),
            'layout': hall.layout,
            'accuracy': hall_accuracy(hall),
            'availability_note': AVAILABILITY_NOTE,
            'upcoming': upcoming(hall.showtimes.select_related('movie'))[:20],
        })
        return context
