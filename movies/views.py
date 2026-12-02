from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext_lazy as _
from django.views.generic import ListView, DetailView
from favorites.models import FavoriteMovie, Watchlist, ViewHistory, TrailerView
from showtimes.services import upcoming, filter_showtimes, filter_options, group_by, FILTER_KEYS
from .models import Movie, Genre
from .services import similar_movies, youtube_embed


class MovieListView(ListView):
    model = Movie
    template_name = 'movies/movie_list.html'
    context_object_name = 'movies'
    paginate_by = 24
    page_title = _('Фильмы')

    def base_queryset(self):
        return Movie.objects.exclude(status='archive')

    def get_queryset(self):
        movies = self.base_queryset().prefetch_related('genres').annotate(avg_rating=Avg('reviews__rating'))
        genre = self.request.GET.get('genre', '')
        if genre:
            movies = movies.filter(genres__slug=genre)
        for field in ('format', 'language'):
            value = self.request.GET.get(field, '').strip()
            if value:
                movies = movies.filter(**{f'{field}s__icontains': value})
        if self.request.GET.get('age'):
            movies = movies.filter(age_rating=self.request.GET['age'])
        orders = {'rating': ['-external_rating', 'title'], 'title': ['title']}
        return movies.order_by(*orders.get(self.request.GET.get('sort'), ['-release_date', 'title'])).distinct()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['page_title'] = self.page_title
        context['genres'] = Genre.objects.annotate(movies_count=Count('movies', filter=Q(movies__is_deleted=False))).filter(movies_count__gt=0)
        context['selected_genre'] = self.request.GET.get('genre', '')
        context['sort'] = self.request.GET.get('sort', '')
        return context


class CartoonListView(MovieListView):
    page_title = _('Мультфильмы')

    def base_queryset(self):
        return Movie.objects.filter(is_animation=True).exclude(status='archive')


class SoonListView(MovieListView):
    page_title = _('Скоро в кино')

    def base_queryset(self):
        return Movie.objects.filter(status='soon')


class GenreMovieListView(MovieListView):

    def base_queryset(self):
        self.genre = get_object_or_404(Genre, slug=self.kwargs['slug'])
        return self.genre.movies.exclude(status='archive')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['genre'] = self.genre
        context['page_title'] = self.genre.localized_name(self.request.LANGUAGE_CODE)
        return context


class MovieDetailView(LoginRequiredMixin, DetailView):
    model = Movie
    template_name = 'movies/movie_detail.html'
    context_object_name = 'movie'

    def get_queryset(self):
        return Movie.objects.select_related('source').prefetch_related('genres', 'cast', 'directors')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        movie, user = self.object, self.request.user
        ViewHistory.objects.update_or_create(user=user, movie=movie)
        context['rating'] = movie.reviews.aggregate(avg=Avg('rating'), count=Count('id'))
        context['reviews'] = movie.reviews.select_related('author', 'author__profile')
        context['my_review'] = movie.reviews.filter(author=user).first()
        context['is_favorite'] = FavoriteMovie.objects.filter(user=user, movie=movie).exists()
        context['in_watchlist'] = Watchlist.objects.filter(user=user, movie=movie).exists()
        context['similar'] = similar_movies(movie)
        all_showtimes = upcoming(movie.showtimes.select_related('cinema', 'hall'))
        showtimes = filter_showtimes(all_showtimes, self.request.GET)
        context['showtimes_by_cinema'] = group_by(showtimes, 'cinema')
        context['filters'] = {key: self.request.GET.get(key, '') for key in FILTER_KEYS}
        context.update(filter_options(all_showtimes))
        context['cinemas'] = sorted({s.cinema for s in all_showtimes}, key=str)
        return context


class MovieTrailerView(LoginRequiredMixin, DetailView):
    model = Movie
    template_name = 'movies/trailer.html'
    context_object_name = 'movie'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        TrailerView.objects.filter(user=self.request.user, movie=self.object).delete()
        TrailerView.objects.create(user=self.request.user, movie=self.object)
        context['embed_url'] = youtube_embed(self.object.trailer_url)
        return context
