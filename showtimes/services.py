from datetime import datetime, time, timedelta
from itertools import groupby
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_time

FILTER_KEYS = ['movie', 'cinema', 'date', 'time_from', 'language', 'format', 'price_max']


def upcoming(queryset):
    return queryset.filter(starts_at__gte=timezone.now())


def filter_showtimes(queryset, params):
    if params.get('movie'):
        queryset = queryset.filter(movie__slug=params['movie'])
    if params.get('cinema'):
        queryset = queryset.filter(cinema__slug=params['cinema'])
    try:
        day = parse_date(params.get('date') or '')
    except ValueError:
        day = None
    if day:
        start = timezone.make_aware(datetime.combine(day, time.min))
        queryset = queryset.filter(starts_at__gte=start, starts_at__lt=start + timedelta(days=1))
    try:
        time_from = parse_time(params.get('time_from') or '')
    except ValueError:
        time_from = None
    if time_from:
        queryset = queryset.filter(starts_at__time__gte=time_from)
    if params.get('language'):
        queryset = queryset.filter(language__iexact=params['language'])
    if params.get('format'):
        queryset = queryset.filter(format__iexact=params['format'])
    try:
        queryset = queryset.filter(price__lte=float(params['price_max'])) if params.get('price_max') else queryset
    except ValueError:
        pass
    return queryset


def filter_options(queryset):
    dates = sorted({timezone.localtime(dt).date() for dt in queryset.values_list('starts_at', flat=True)})
    return {
        'dates': dates,
        'languages': sorted(set(queryset.exclude(language='').values_list('language', flat=True))),
        'formats': sorted(set(queryset.exclude(format='').values_list('format', flat=True))),
    }


def group_by(showtimes, key):
    showtimes = sorted(showtimes, key=lambda s: (str(getattr(s, key)), getattr(s, key).pk, s.starts_at))
    return [{'key': k, 'showtimes': list(items)} for k, items in groupby(showtimes, key=lambda s: getattr(s, key))]
