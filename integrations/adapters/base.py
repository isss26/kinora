import hashlib
import re
import json
import logging
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import requests

logger = logging.getLogger('integrations')

APP_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = APP_DIR / 'data'
CACHE_DIR = APP_DIR / 'cache'

USER_AGENT = 'KINORA-bot/1.0 (+aggregator; contact via site)'
TIMEOUT = 15
RETRIES = 3
CACHE_TTL = 30 * 60
DUSHANBE_TZ = timezone(timedelta(hours=5))


class RobotsDenied(Exception):
    pass


def load_json(name):
    with open(DATA_DIR / name, encoding='utf-8') as f:
        return json.load(f)


def title_key(title):
    text = re.sub(r'\((дубляж|\d{4})\)', '', title.lower().replace('ё', 'е'))
    return ''.join(ch for ch in text if ch.isalnum())


class BaseAdapter:
    slug = ''
    source_name = ''
    source_kind = 'manual'
    source_url = ''
    allowed_domains = []

    def __init__(self, offline=False):
        self.offline = offline
        self.errors = []
        self.used_live = False
        self.session = requests.Session()
        self.session.headers['User-Agent'] = USER_AGENT
        self._robots = {}

    def fetch_cinemas(self):
        return [c for c in load_json('cinemas.json') if c['slug'] == self.slug]

    def fetch_movies(self):
        snapshot = [m for m in load_json('movies.json') if self.slug in m.get('cinemas', [])]
        if self.offline or not hasattr(self, 'live_movies'):
            return snapshot
        try:
            live = self.live_movies()
        except Exception as e:
            self.fail('movies', e)
            return snapshot
        self.used_live = True
        known = {title_key(m['title']) for m in snapshot}
        return snapshot + [m for m in live if title_key(m['title']) not in known]

    def fetch_showtimes(self):
        snapshot = [s for s in load_json('showtimes.json') if s['cinema_slug'] == self.slug]
        if self.offline or not hasattr(self, 'live_showtimes'):
            return snapshot
        try:
            live = self.live_showtimes()
            if not live:
                raise ValueError('live page parsed, but no showtimes found (layout changed?)')
        except Exception as e:
            self.fail('showtimes', e)
            return snapshot
        self.used_live = True
        return live

    def fail(self, what, error):
        message = f'{self.slug} {what}: {error.__class__.__name__}: {error}'
        logger.warning('%s — using JSON snapshot', message)
        self.errors.append(message)

    def allowed_by_robots(self, url):
        parts = urlparse(url)
        root = f'{parts.scheme}://{parts.netloc}'
        if root not in self._robots:
            rp = RobotFileParser()
            try:
                r = self.session.get(root + '/robots.txt', timeout=TIMEOUT)
                rp.parse(r.text.splitlines() if r.status_code == 200 else [])
            except requests.RequestException:
                rp.parse([])
            self._robots[root] = rp
        return self._robots[root].can_fetch(USER_AGENT, url)

    def get(self, url):
        cache_file = CACHE_DIR / (hashlib.md5(url.encode()).hexdigest() + '.html')
        if cache_file.exists() and time.time() - cache_file.stat().st_mtime < CACHE_TTL:
            return cache_file.read_text(encoding='utf-8')
        if not self.allowed_by_robots(url):
            raise RobotsDenied(f'robots.txt disallows {url}')
        last_error = None
        for attempt in range(RETRIES):
            try:
                r = self.session.get(url, timeout=TIMEOUT)
                r.raise_for_status()
                CACHE_DIR.mkdir(exist_ok=True)
                cache_file.write_text(r.text, encoding='utf-8')
                logger.info('GET %s -> %s', url, r.status_code)
                return r.text
            except requests.RequestException as e:
                last_error = e
                logger.warning('GET %s failed (attempt %s): %s', url, attempt + 1, e)
                if attempt < RETRIES - 1:
                    time.sleep(2 ** attempt)
        raise last_error

    @staticmethod
    def now():
        return datetime.now(DUSHANBE_TZ)
