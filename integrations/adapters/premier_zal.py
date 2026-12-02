import re
from datetime import datetime, timedelta

from bs4 import BeautifulSoup

from .base import DUSHANBE_TZ, BaseAdapter

SITE = 'https://kinopremierzal.tj'


def parse_schedule(html):
    soup = BeautifulSoup(html, 'html.parser')
    result = []
    for item in soup.select('.schedule__item'):
        link = item.select_one('a.film-mini__title')
        if not link:
            continue
        title = link.get_text(strip=True)
        poster = item.select_one('img.film-mini__poster')
        for block in item.select('.schedule__session'):
            fmt = block.select_one('.schedule__session-format')
            fmt = fmt.get_text(strip=True).upper() if fmt else ''
            for s in block.select('.session-picker__item'):
                day = datetime.strptime(s['data-film-date'], '%d.%m.%Y')
                hh, mm = s.select_one('.value').get_text(strip=True).split(':')
                starts = day.replace(hour=int(hh), minute=int(mm), tzinfo=DUSHANBE_TZ)
                price = s.select_one('.session-picker__item-price')
                price = re.search(r'\d+', price.get_text()) if price else None
                result.append({
                    'cinema_slug': 'premier-zal-dushanbe',
                    'movie_title': title,
                    'poster_url': poster['src'] if poster else '',
                    'hall': '',
                    'starts_at': starts.isoformat(),
                    'format': fmt,
                    'language': 'ru' if 'дубляж' in title.lower() else '',
                    'price': int(price.group()) if price else None,
                    'price_verified': bool(price),
                    'price_is_min': bool(price),
                    'tickets_url': SITE + link['href'],
                    'external_id': s.get('data-session-id', ''),
                    'source_url': SITE + '/schedule?date=' + s['data-film-date'],
                })
    return result


def parse_film(html, url):
    soup = BeautifulSoup(html, 'html.parser')
    card = soup.select_one('.film-card__info')
    if not card:
        return None

    def text(sel):
        el = card.select_one(sel)
        return el.get_text(' ', strip=True) if el else ''

    duration = text('.film-card__duration')
    hours = re.search(r'(\d+)\s*час', duration)
    minutes = re.search(r'(\d+)\s*мин', duration)
    total = (int(hours.group(1)) * 60 if hours else 0) + (int(minutes.group(1)) if minutes else 0)
    production = {}
    for p in card.select('.production'):
        production[p.select_one('.production__label').get_text(strip=True)] = p.select_one('.production__text').get_text(strip=True)
    poster = soup.select_one('.container-poster img[src^="http"]')
    title = text('.film-card__title')
    return {
        'title': title.replace('(дубляж)', '').strip(),
        'duration_min': total or None,
        'age_rating': text('.film-card__formats'),
        'genres_ru': [g.strip().lower() for g in text('.film-card__genres').split(',') if g.strip()],
        'country': production.get('Страна', ''),
        'directors': [x.strip() for x in production.get('Режиссер', '').split(',') if x.strip()],
        'cast': [x.strip() for x in production.get('Актеры', '').split(',') if x.strip()],
        'poster_url': poster['src'] if poster else '',
        'source_url': url,
        'cinemas': ['premier-zal-dushanbe'],
    }


class Adapter(BaseAdapter):
    slug = 'premier-zal-dushanbe'
    source_name = 'Премьер Зал Душанбе — kinopremierzal.tj'
    source_kind = 'official_site'
    source_url = SITE + '/schedule'
    allowed_domains = ['kinopremierzal.tj', 'siyomamall.tj']

    def schedule_pages(self):
        today = self.now().date()
        for d in (today, today + timedelta(days=1)):
            yield self.get(f'{SITE}/schedule?date={d:%d.%m.%Y}')

    def live_showtimes(self):
        result = []
        for html in self.schedule_pages():
            result += parse_schedule(html)
        return result

    def live_movies(self):
        movies, seen = [], set()
        for s in self.live_showtimes():
            url = s['tickets_url']
            film_id = url.split('?')[0]
            if film_id in seen:
                continue
            seen.add(film_id)
            movie = parse_film(self.get(url), film_id)
            if movie:
                movies.append(movie)
        return movies
