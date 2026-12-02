from django.db.models import Count, Q
from django.utils import timezone
from movies.models import Movie, Genre
from movies.services import popular_movies, popularity_counts


def taste_genres(user):
    return Genre.objects.filter(
        Q(fans__user=user) | Q(movies__favorited_by__user=user) | Q(movies__watchlisted_by__user=user)
        | Q(movies__reviews__author=user, movies__reviews__rating__gte=7) | Q(movies__views__user=user)
    ).distinct()


def recommend_for(user, limit=12):
    candidates = Movie.objects.exclude(status='archive').prefetch_related('genres')
    if not user.is_authenticated:
        return list(popular_movies(candidates)[:limit])
    candidates = candidates.exclude(reviews__author=user).exclude(favorited_by__user=user)
    counts = popularity_counts()
    genre_ids = list(taste_genres(user).values_list('id', flat=True))
    cinema_ids = list(user.favorite_cinemas.values_list('cinema_id', flat=True))
    if not genre_ids and not cinema_ids:
        return popular_movies(candidates, counts)[:limit]
    movies = candidates.annotate(
        genre_score=Count('genres', filter=Q(genres__in=genre_ids), distinct=True),
        cinema_score=Count('showtimes', filter=Q(showtimes__cinema__in=cinema_ids, showtimes__starts_at__gte=timezone.now()), distinct=True),
    ).filter(Q(genre_score__gt=0) | Q(cinema_score__gt=0))
    scored = sorted(movies, key=lambda m: (m.genre_score * 3 + min(m.cinema_score, 1) * 2 + min(counts.get(m.pk, 0), 10) / 10), reverse=True)
    result = scored[:limit]
    if len(result) < limit:
        taken = [m.pk for m in result]
        result += popular_movies(candidates.exclude(pk__in=taken), counts)[:limit - len(result)]
    return result
