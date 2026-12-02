import re
from datetime import datetime

from bs4 import BeautifulSoup

from .base import DUSHANBE_TZ, BaseAdapter

SITE = 'https://kayhon.tj'
MONTHS = {'января': 1, 'февраля': 2, 'марта': 3, 'апреля': 4, 'мая': 5, 'июня': 6, 'июля': 7,
          'августа': 8, 'сентября': 9, 'октября': 10, 'ноября': 11, 'декабря': 12}
DAY_LINE = re.compile(r'(\d{1,2})\s+(' + '|'.join(MONTHS) + r')\s*:\s*(.+)')


def guess_year(month, today):
    if month - today.month > 6:
        return today.year - 1
    if today.month - month > 6:
        return today.year + 1
    return today.year


def parse_now(html, today):
    soup = BeautifulSoup(html, 'html.parser')
    showtimes, movies = [], []
    for article in soup.select('main article'):
        h1 = article.find('h1')
        if not h1:
            continue
        title = h1.get_text(strip=True)
        poster = article.select_one('img.wp-post-image')
        age = article.select_one('p img[src$=".png"]')
        age = re.search(r'/(\d+)\.png$', age['src']) if age else None
        head = article.find('p').get_text(' ', strip=True) if article.find('p') else ''
        duration = re.search(r'(\d+)\s*мин', head)
        meta = {li.select_one('.post-meta-key').get_text(strip=True).rstrip(':'): li.get_text(strip=True).split(':', 1)[-1].strip()
                for li in article.select('ul.post-meta li') if li.select_one('.post-meta-key')}
        movies.append({
            'title': title,
            'duration_min': int(duration.group(1)) if duration else None,
            'age_rating': f'{age.group(1)}+' if age else '',
            'genres_ru': [head.split('—')[0].strip().lower()] if '—' in head else [],
            'directors': [x.strip() for x in meta.get('Режиссёр', '').split(',') if x.strip()],
            'cast': [x.strip() for x in meta.get('В главных ролях', '').split(',') if x.strip()],
            'poster_url': poster['src'] if poster else '',
            'source_url': SITE + '/now/',
            'cinemas': ['kayhon'],
        })
        presale = 'ПРЕДПРОДАЖ' in article.get_text()
        for p in article.find_all('p'):
            line = p.get_text(' ', strip=True)
            m = DAY_LINE.search(line)
            if not m:
                continue
            day, month, rest = int(m.group(1)), MONTHS[m.group(2)], m.group(3)
            year = guess_year(month, today)
            price = re.search(r'\((\d+)\s*смн\)', rest)
            for token in rest.split(','):
                t = re.search(r'(\d{1,2}):(\d{2})', token)
                if not t:
                    continue
                is_vip = 'VIP' in token.upper()
                starts = datetime(year, month, day, int(t.group(1)), int(t.group(2)), tzinfo=DUSHANBE_TZ)
                showtimes.append({
                    'cinema_slug': 'kayhon',
                    'movie_title': title,
                    'hall': 'VIP-зал' if is_vip else '',
                    'starts_at': starts.isoformat(),
                    'format': '3D' if '3D' in (title + rest).upper() else '',
                    'language': '',
                    'price': int(price.group(1)) if price else None,
                    'price_verified': bool(price),
                    'tickets_url': SITE + '/now/',
                    'external_id': '',
                    'source_url': SITE + '/now/',
                })
                if presale and 'release_date' not in movies[-1]:
                    movies[-1]['release_date'] = starts.date().isoformat()
    return showtimes, movies


def parse_soon(html, today):
    soup = BeautifulSoup(html, 'html.parser')
    movies = []
    for article in soup.select('main article'):
        h1 = article.find('h1')
        premiere = re.search(r'Премьера\s+(\d{1,2})\s+(' + '|'.join(MONTHS) + ')', article.get_text(' '))
        if not h1 or not premiere:
            continue
        month = MONTHS[premiere.group(2)]
        head = article.find('p').get_text(' ', strip=True)
        poster = article.select_one('img.wp-post-image')
        movies.append({
            'title': h1.get_text(strip=True),
            'release_date': f'{guess_year(month, today)}-{month:02d}-{int(premiere.group(1)):02d}',
            'status': 'soon',
            'genres_ru': [head.split('—')[0].strip().lower()] if '—' in head else [],
            'poster_url': poster['src'] if poster else '',
            'source_url': SITE + '/soon/',
            'cinemas': ['kayhon'],
        })
    return movies


class Adapter(BaseAdapter):
    slug = 'kayhon'
    source_name = 'Кайхон — kayhon.tj'
    source_kind = 'official_site'
    source_url = SITE + '/now/'
    allowed_domains = ['kayhon.tj']

    def parsed(self):
        return parse_now(self.get(SITE + '/now/'), self.now().date())

    def live_showtimes(self):
        return self.parsed()[0]

    def live_movies(self):
        return self.parsed()[1] + parse_soon(self.get(SITE + '/soon/'), self.now().date())
