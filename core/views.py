from datetime import timedelta
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count, Q
from django.http import JsonResponse
from django.shortcuts import redirect, get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.utils.translation import gettext as _
from django.views.generic import TemplateView, View
from cinemas.models import Cinema
from favorites.models import BookingRedirect
from movies.models import Movie, Genre
from movies.services import popular_movies
from recommendations.services import recommend_for
from showtimes.models import Showtime
from .services import safe_next, is_allowed_url, allowed_domains_for, clean_seat


def search_movies(q):
    movies = Movie.objects.all()
    for word in q.lower().split():
        movies = movies.filter(search_text__contains=word)
    return movies


def search_cinemas(q):
    cinemas = Cinema.objects.filter(is_active=True)
    for word in q.lower().split():
        cinemas = cinemas.filter(search_text__contains=word)
    return cinemas


def to_date(value):
    try:
        return parse_date(value or '')
    except ValueError:
        return None


def wants_json(request):
    return request.headers.get('X-Requested-With') == 'fetch' or 'application/json' in request.headers.get('Accept', '')


class HomeView(TemplateView):
    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        movies = Movie.objects.prefetch_related('genres')
        now_showing = movies.filter(status='now')
        today = timezone.localdate()
        week_start = today - timedelta(days=today.weekday())
        popular = popular_movies(movies.exclude(status='archive'))[:12]
        user = self.request.user
        context.update({
            'hero_movies': now_showing.exclude(backdrop_url='')[:6],
            'marquee_movies': now_showing.exclude(poster_url='')[:20],
            'row_a': now_showing[:10],
            'row_b': movies.filter(status='soon')[:10],
            'carousel_movies': popular[:10],
            'now_showing': now_showing[:12],
            'popular': popular,
            'cartoons': movies.filter(is_animation=True).exclude(status='archive')[:12],
            'soon': movies.filter(status='soon').order_by('release_date')[:12],
            'premieres_week': movies.filter(release_date__gte=week_start, release_date__lt=week_start + timedelta(days=7)),
            'genres': Genre.objects.annotate(movies_count=Count('movies', filter=Q(movies__is_deleted=False))).filter(movies_count__gt=0),
            'cinemas': Cinema.objects.filter(is_active=True).annotate(avg_rating=Avg('reviews__rating')),
            'recommended': recommend_for(user, limit=12) if user.is_authenticated else popular,
        })
        return context


class SearchView(TemplateView):
    template_name = 'core/search.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        params = self.request.GET
        q = params.get('q', '').strip()[:100]
        movies = search_movies(q) if q else Movie.objects.exclude(status='archive')
        movies = movies.prefetch_related('genres').annotate(avg_rating=Avg('reviews__rating'))
        rating_min = params.get('rating_min', '')
        if rating_min.replace('.', '', 1).isdigit():
            movies = movies.filter(Q(external_rating__gte=rating_min) | Q(avg_rating__gte=rating_min))
        if params.get('age'):
            movies = movies.filter(age_rating=params['age'])
        if params.get('format'):
            movies = movies.filter(formats__icontains=params['format'])
        if params.get('language'):
            movies = movies.filter(languages__icontains=params['language'])
        day = to_date(params.get('date'))
        if day:
            movies = movies.filter(showtimes__starts_at__date=day)
        context.update({
            'q': q, 'movies': movies.distinct()[:60], 'cinemas': search_cinemas(q)[:20] if q else [],
            'filters': {k: params.get(k, '') for k in ('rating_min', 'age', 'format', 'language', 'date')},
        })
        return context


class SuggestView(View):

    def get(self, request):
        q = request.GET.get('q', '').strip()[:100]
        results = []
        if len(q) >= 2:
            for movie in search_movies(q)[:6]:
                results.append({'type': 'movie', 'title': movie.title, 'url': movie.get_absolute_url(), 'poster': movie.poster_url})
            for cinema in search_cinemas(q)[:8 - len(results)]:
                results.append({'type': 'cinema', 'title': cinema.name, 'url': cinema.get_absolute_url(), 'poster': cinema.logo_url})
        return JsonResponse({'results': results[:8]}, json_dumps_params={'ensure_ascii': False})


class GoMixin(LoginRequiredMixin):

    def go(self, cinema, url, showtime=None):
        request = self.request
        if not url:
            messages.info(request, _('Онлайн-покупка недоступна. Свяжитесь с кинотеатром по контактам ниже.'))
            return redirect('cinemas:detail', slug=cinema.slug)
        if not is_allowed_url(url, allowed_domains_for(cinema, showtime)):
            messages.error(request, _('Ссылка на покупку не прошла проверку. Используйте контакты кинотеатра.'))
            return redirect('cinemas:detail', slug=cinema.slug)
        BookingRedirect.objects.create(user=request.user, showtime=showtime, cinema=cinema, url=url, seat_label=clean_seat(request.GET.get('seat')))
        return redirect(url)


class GoView(GoMixin, View):

    def get(self, request, showtime_id):
        showtime = get_object_or_404(Showtime.objects.select_related('cinema'), pk=showtime_id)
        cinema = showtime.cinema
        return self.go(cinema, showtime.tickets_url or cinema.tickets_url or cinema.website, showtime)


class GoCinemaView(GoMixin, View):

    def get(self, request, slug):
        cinema = get_object_or_404(Cinema, slug=slug)
        return self.go(cinema, cinema.tickets_url or cinema.website)


class SetThemeView(View):

    def post(self, request):
        theme = request.POST.get('theme')
        if theme not in ('dark', 'light'):
            theme = 'dark'
        if request.user.is_authenticated and hasattr(request.user, 'profile'):
            request.user.profile.theme = theme
            request.user.profile.save(update_fields=['theme'])
        response = JsonResponse({'theme': theme}) if wants_json(request) else redirect(safe_next(request))
        response.set_cookie('theme', theme, max_age=60 * 60 * 24 * 365, samesite='Lax')
        return response
