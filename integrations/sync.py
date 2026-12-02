import logging
from datetime import date, datetime, timedelta
from urllib.parse import urlparse

from django.db import transaction
from django.utils import timezone

from cinemas.models import Cinema, CinemaFloor, CinemaHall, CinemaPhoto
from movies.models import Genre, Movie, Person
from showtimes.models import Showtime
from virtual_tours.models import VirtualTour, VirtualTourPoint

from .adapters import ADAPTERS
from .adapters.base import load_json, title_key
from .models import DataSource, SyncLog

logger = logging.getLogger('integrations')

GENRE_RU = {'боевик': 'action', 'приключения': 'adventure', 'мультфильм': 'animation', 'анимация': 'animation',
            'биография': 'biography', 'комедия': 'comedy', 'криминал': 'crime', 'детектив': 'detective',
            'драма': 'drama', 'семейный': 'family', 'фэнтези': 'fantasy', 'ужасы': 'horror', 'хоррор': 'horror',
            'детский': 'kids', 'мистика': 'mystery', 'мелодрама': 'romance', 'фантастика': 'sci-fi', 'триллер': 'thriller'}

CINEMA_FIELDS = ['name', 'logo_url', 'address', 'latitude', 'longitude', 'phone', 'email', 'website', 'tickets_url',
                 'instagram', 'description', 'floors_count', 'halls_count', 'formats', 'is_active', 'source_url']
MOVIE_FIELDS = ['title', 'original_title', 'description', 'poster_url', 'backdrop_url', 'trailer_url', 'year',
                'duration_min', 'country', 'age_rating', 'languages', 'formats', 'is_animation', 'release_date', 'source_url']


def domain(url):
    return urlparse(url).netloc.lower().removeprefix('www.') if url else ''


def get_source(adapter):
    domains = set(adapter.allowed_domains)
    for c in load_json('cinemas.json'):
        if c['slug'] == adapter.slug:
            domains |= {domain(c['website']), domain(c['tickets_url'])}
    source, _ = DataSource.objects.update_or_create(
        name=adapter.source_name,
        defaults={'kind': adapter.source_kind, 'url': adapter.source_url,
                  'adapter': f'{adapter.__module__}.Adapter',
                  'allowed_domains': '\n'.join(sorted(d for d in domains if d))},
    )
    return source


def safe_url(key, value):
    if (key.endswith('_url') or key in ('website', 'instagram')) and isinstance(value, str) and value:
        return value if urlparse(value).scheme in ('http', 'https') else ''
    return value


def save(model, lookup, defaults):
    defaults = {k: safe_url(k, v) for k, v in defaults.items()}
    lookup = {k: safe_url(k, v) for k, v in lookup.items()}
    obj, created = model.objects.update_or_create(**lookup, defaults=defaults)
    return obj, created


def sync_cinema_data(adapter, source):
    created = updated = 0
    for data in adapter.fetch_cinemas():
        defaults = {f: data.get(f) for f in CINEMA_FIELDS if data.get(f) is not None}
        defaults['source'] = source
        if data.get('verified_at'):
            defaults['verified_at'] = datetime.fromisoformat(data['verified_at'])
        cinema, is_new = save(Cinema, {'slug': data['slug']}, defaults)
        created, updated = created + is_new, updated + (not is_new)

        floors = {}
        for f in data.get('floors', []):
            floors[f['number']], _ = save(CinemaFloor, {'cinema': cinema, 'number': f['number']}, {'name': f.get('name', '')})
        halls = {}
        for h in data.get('halls', []):
            hall, _ = save(CinemaHall, {'cinema': cinema, 'name': h['name']}, {
                'floor': floors.get(h.get('floor')), 'rows': h.get('rows'), 'seats_per_row': h.get('seats_per_row'),
                'capacity': h.get('capacity'), 'formats': h.get('formats', ''), 'is_vip': h.get('is_vip', False),
                'layout': h.get('layout') or {}, 'layout_verified': h.get('layout_verified', False)})
            if hall.layout or (hall.rows and hall.seats_per_row):
                hall.build_seats()
            halls[hall.name] = hall
        for p in data.get('photos', []):
            save(CinemaPhoto, {'cinema': cinema, 'image_url': p['image_url']},
                 {'kind': p.get('kind', 'exterior'), 'caption': p.get('caption', '')[:200], 'source_url': p.get('source_url', '')})
        tour = data.get('tour')
        if tour:
            vt, _ = save(VirtualTour, {'cinema': cinema}, {
                'accuracy': tour.get('accuracy', 'illustrative'), 'scene': tour.get('scene', {}),
                'notes': tour.get('notes', ''), 'sources': '\n'.join(tour.get('sources', []))})
            vt.points.all().delete()
            for p in tour.get('points', []):
                VirtualTourPoint.objects.create(tour=vt, floor=floors.get(p.get('floor')), hall=halls.get(p.get('hall')),
                                                name=p['name'], kind=p['kind'], x=p['x'], y=p['y'], z=p['z'])
    return created, updated


def sync_genres():
    for g in load_json('genres.json'):
        save(Genre, {'slug': g['slug']}, {'name': g['name'], 'name_ru': g['name_ru'], 'name_tg': g['name_tg']})


def find_movie(slug, title):
    if slug:
        movie = Movie.all_objects.filter(slug=slug).first()
        if movie:
            return movie
    key = title_key(title)
    for movie in Movie.all_objects.only('pk', 'title'):
        if title_key(movie.title) == key:
            return Movie.all_objects.get(pk=movie.pk)
    return None


def sync_movie_data(adapter, source):
    created = updated = 0
    for data in adapter.fetch_movies():
        values = {f: data[f] for f in MOVIE_FIELDS if data.get(f) not in (None, '')}
        if 'release_date' in values:
            values['release_date'] = date.fromisoformat(values['release_date'])
        movie = find_movie(data.get('slug'), data['title'])
        if movie is None:
            movie = Movie(slug=data.get('slug') or '', status=data.get('status') or 'now')
            created += 1
        else:
            updated += 1
        for field, value in values.items():
            setattr(movie, field, value)
        movie.source = movie.source or source
        movie.save()
        slugs = data.get('genres') or [GENRE_RU[g] for g in data.get('genres_ru', []) if g in GENRE_RU]
        if slugs:
            movie.genres.set(Genre.objects.filter(slug__in=slugs))
        if data.get('directors'):
            movie.directors.set([Person.objects.get_or_create(name=n[:150])[0] for n in data['directors']])
        if data.get('cast'):
            movie.cast.set([Person.objects.get_or_create(name=n[:150])[0] for n in data['cast']])
        movie.save()
    return created, updated


def sync_showtime_data(adapter, source):
    created = updated = 0
    seen = set()
    saved_ids = set()
    for data in adapter.fetch_showtimes():
        cinema = Cinema.objects.filter(slug=data['cinema_slug']).first()
        if cinema is None:
            raise ValueError(f'cinema {data["cinema_slug"]} not found — run sync_cinemas first')
        title = data.get('movie_title') or data.get('movie_slug')
        movie = find_movie(data.get('movie_slug'), title)
        if movie is None:
            movie = Movie.objects.create(title=title.replace('(дубляж)', '').strip(), source=source, status='now')
        hall = None
        if data.get('hall'):
            hall, _ = CinemaHall.objects.get_or_create(cinema=cinema, name=data['hall'], defaults={'is_vip': 'VIP' in data['hall']})
        starts_at = datetime.fromisoformat(data['starts_at'])
        key = (cinema.pk, movie.pk, starts_at, hall.pk if hall else None)
        if key in seen:
            continue
        seen.add(key)
        showtime, is_new = save(Showtime, {'cinema': cinema, 'movie': movie, 'starts_at': starts_at, 'hall': hall}, {
            'format': data.get('format', ''), 'language': data.get('language', ''), 'price': data.get('price'),
            'price_verified': data.get('price_verified', False),
            'price_is_min': data.get('price_is_min', False), 'tickets_url': data.get('tickets_url', ''),
            'external_id': data.get('external_id', ''), 'source': source})
        saved_ids.add(showtime.pk)
        created, updated = created + is_new, updated + (not is_new)
    if adapter.used_live and not adapter.errors and seen:
        last = max(key[2] for key in seen)
        Showtime.objects.filter(source=source, starts_at__gte=timezone.now(), starts_at__lte=last).exclude(pk__in=saved_ids).delete()
    return created, updated


def update_movie_statuses():
    now = timezone.now()
    today = timezone.localdate()
    for movie in Movie.objects.all():
        if movie.release_date and movie.release_date > today:
            status = 'soon'
        elif movie.showtimes.filter(starts_at__gte=now - timedelta(days=14)).exists():
            status = 'now'
        elif movie.release_date == today:
            status = 'soon'
        elif movie.status == 'soon' and not movie.release_date:
            status = 'soon'
        else:
            status = 'archive'
        if status != movie.status:
            Movie.objects.filter(pk=movie.pk).update(status=status)


STEPS = {'sync_cinemas': sync_cinema_data, 'sync_movies': sync_movie_data, 'sync_showtimes': sync_showtime_data}


def run(command, offline=False):
    if command == 'sync_movies':
        sync_genres()
    logs = []
    for Adapter in ADAPTERS.values():
        adapter = Adapter(offline=offline)
        source = get_source(adapter)
        log = SyncLog.objects.create(source=source, command=command)
        try:
            with transaction.atomic():
                log.created, log.updated = STEPS[command](adapter, source)
            log.status = 'partial' if adapter.errors else 'ok'
        except Exception as e:
            logger.exception('%s failed for %s', command, adapter.slug)
            log.status = 'error'
            adapter.errors.append(f'{e.__class__.__name__}: {e}')
        mode = 'offline JSON snapshot' if offline else ('live' if adapter.used_live else 'JSON snapshot')
        log.message = '\n'.join([mode] + adapter.errors)
        log.finished_at = timezone.now()
        log.save()
        if adapter.errors:
            source.last_error = '\n'.join(adapter.errors)
        else:
            source.last_error = ''
            source.last_success_at = log.finished_at
        source.save(update_fields=['last_error', 'last_success_at'])
        logs.append(log)
    if command in ('sync_movies', 'sync_showtimes'):
        update_movie_statuses()
    return logs
