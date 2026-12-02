import re
from datetime import date
from django.db.models import Count, Q
from .models import Movie


def popularity_counts():
    from favorites.models import ViewHistory, FavoriteMovie
    from reviews.models import MovieReview
    counts = {}
    for model in (ViewHistory, FavoriteMovie, MovieReview):
        for row in model.objects.values('movie').annotate(n=Count('id')):
            counts[row['movie']] = counts.get(row['movie'], 0) + row['n']
    return counts


def popular_movies(queryset=None, counts=None):
    queryset = queryset if queryset is not None else Movie.objects.exclude(status='archive')
    counts = counts if counts is not None else popularity_counts()
    movies = list(queryset)
    for movie in movies:
        movie.popularity = counts.get(movie.pk, 0)
    return sorted(movies, key=lambda m: (m.popularity, m.release_date or date.min), reverse=True)


def similar_movies(movie, limit=8):
    genre_ids = movie.genres.values_list('id', flat=True)
    return (Movie.objects.filter(genres__in=genre_ids).exclude(pk=movie.pk).prefetch_related('genres')
            .annotate(shared=Count('genres', filter=Q(genres__in=genre_ids)))
            .order_by('-shared', '-release_date')[:limit])


def youtube_embed(url):
    match = re.search(r'(?:youtu\.be/|v=|embed/|shorts/)([\w-]{11})', url or '')
    return f'https://www.youtube-nocookie.com/embed/{match.group(1)}' if match else url
