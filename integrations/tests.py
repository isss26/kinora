from datetime import date
from unittest import mock

import requests
from django.core.management import call_command
from django.test import TestCase

from cinemas.models import Cinema, CinemaHall
from movies.models import Movie
from showtimes.models import Showtime
from virtual_tours.models import VirtualTour

from . import sync
from .adapters import ADAPTERS, kayhon, premier_zal
from .adapters.base import BaseAdapter, RobotsDenied, title_key
from .models import DataSource, SyncLog

PREMIER_HTML = '''
<div class="schedule__item">
  <a href="/schedule/abc?date=02.12.2026&cityId=x" class="film-mini__title">Рокки-это я (дубляж)</a>
  <div class="schedule__session"><div class="schedule__session-format">2d</div>
    <div class="session-picker__item" data-session-id="1" data-film-date="02.12.2026">
      <div class="value">12:50</div><div class="session-picker__item-price">от 30 С</div></div>
  </div>
</div>'''

KAYHON_HTML = '''<main><article><img class="wp-post-image" src="https://kayhon.tj/p.jpg"><div>
<h1>Рокки — это я</h1><p><em><strong>Драма — 139 мин. </strong><img src="https://kayhon.tj/wp-content/uploads/16.png"></em></p>
<p>1 декабря: 14:30, 18:10</p><p>2 декабря: 20:20 VIP (25 смн)</p>
<ul class="post-meta"><li><span class="post-meta-key">Режиссёр:</span> Питер Фаррелли</li></ul>
</div></article></main>'''


def fake_response(text, status=200):
    r = mock.Mock(status_code=status, text=text)
    r.raise_for_status = mock.Mock()
    return r


class ParserTests(TestCase):
    def test_premier_schedule(self):
        rows = premier_zal.parse_schedule(PREMIER_HTML)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['starts_at'], '2026-12-02T12:50:00+05:00')
        self.assertEqual(rows[0]['price'], 30)
        self.assertEqual(rows[0]['language'], 'ru')

    def test_kayhon_schedule(self):
        showtimes, movies = kayhon.parse_now(KAYHON_HTML, date(2026, 12, 1))
        self.assertEqual(len(showtimes), 3)
        vip = showtimes[-1]
        self.assertEqual((vip['hall'], vip['price'], vip['starts_at']), ('VIP-зал', 25, '2026-12-02T20:20:00+05:00'))
        self.assertEqual(movies[0]['age_rating'], '16+')
        self.assertEqual(movies[0]['duration_min'], 139)

    def test_year_guess_over_new_year(self):
        self.assertEqual(kayhon.guess_year(1, date(2026, 12, 20)), 2027)
        self.assertEqual(kayhon.guess_year(12, date(2027, 1, 3)), 2026)

    def test_title_key(self):
        self.assertEqual(title_key('Рокки-это я (дубляж)'), title_key('Рокки — это я'))
        self.assertEqual(title_key('Мама. Зло внутри'), title_key('Мама: Зло внутри'))


class SyncTests(TestCase):
    def sync_offline(self):
        call_command('sync_all', '--offline', stdout=mock.Mock())

    def test_offline_sync_is_idempotent(self):
        self.sync_offline()
        counts = (Cinema.objects.count(), Movie.objects.count(), Showtime.objects.count(), CinemaHall.objects.count())
        self.sync_offline()
        self.assertEqual(counts, (Cinema.objects.count(), Movie.objects.count(), Showtime.objects.count(), CinemaHall.objects.count()))
        self.assertGreater(counts[2], 0)
        self.assertTrue(VirtualTour.objects.filter(cinema__slug='kayhon').exists())
        self.assertFalse(SyncLog.objects.exclude(status='ok').exists())

    def test_failing_source_keeps_old_data_and_logs_error(self):
        self.sync_offline()
        before = Showtime.objects.count()
        with mock.patch.object(requests.Session, 'get', side_effect=requests.ConnectionError('down')), \
                mock.patch('integrations.adapters.base.time.sleep'), \
                mock.patch('integrations.adapters.base.CACHE_DIR', new=mock.MagicMock()) as cache:
            cache.__truediv__.return_value.exists.return_value = False
            sync.run('sync_showtimes')
        self.assertEqual(Showtime.objects.count(), before)
        log = SyncLog.objects.filter(command='sync_showtimes', source__name__startswith='Кайхон').first()
        self.assertEqual(log.status, 'partial')
        self.assertIn('ConnectionError', DataSource.objects.get(name__startswith='Кайхон').last_error)

    def test_broken_step_logs_error(self):
        with mock.patch.dict(sync.STEPS, {'sync_cinemas': mock.Mock(side_effect=ValueError('boom'))}):
            sync.run('sync_cinemas', offline=True)
        self.assertEqual(SyncLog.objects.filter(status='error').count(), len(ADAPTERS))
        self.assertEqual(Cinema.objects.count(), 0)


class RobotsTests(TestCase):
    def test_disallowed_url_is_not_fetched(self):
        adapter = BaseAdapter()
        robots = fake_response('User-agent: *\nDisallow: /schedule')
        with mock.patch.object(adapter.session, 'get', return_value=robots) as get, \
                mock.patch('integrations.adapters.base.CACHE_DIR', new=mock.MagicMock()) as cache:
            cache.__truediv__.return_value.exists.return_value = False
            with self.assertRaises(RobotsDenied):
                adapter.get('https://example.tj/schedule')
        get.assert_called_once_with('https://example.tj/robots.txt', timeout=15)

    def test_allowed_url_is_fetched(self):
        adapter = BaseAdapter()
        with mock.patch.object(adapter.session, 'get', side_effect=[fake_response('User-agent: *\nDisallow:'), fake_response('<html>ok</html>')]), \
                mock.patch('integrations.adapters.base.CACHE_DIR', new=mock.MagicMock()) as cache:
            cache.__truediv__.return_value.exists.return_value = False
            self.assertEqual(adapter.get('https://example.tj/now/'), '<html>ok</html>')


class SafeUrlTest(TestCase):
    def test_only_http_links_are_saved(self):
        from integrations.sync import safe_url
        self.assertEqual(safe_url('website', 'javascript:alert(1)'), '')
        self.assertEqual(safe_url('poster_url', 'https://kayhon.tj/a.jpg'), 'https://kayhon.tj/a.jpg')
        self.assertEqual(safe_url('name', 'javascript:x'), 'javascript:x')


class StatusAndStaleTests(TestCase):
    def test_premiere_today_without_showtimes_stays_soon(self):
        from django.utils import timezone
        movie = Movie.objects.create(title='Премьера', status='soon', release_date=timezone.localdate())
        sync.update_movie_statuses()
        movie.refresh_from_db()
        self.assertEqual(movie.status, 'soon')

    def test_live_sync_removes_cancelled_future_showtime(self):
        from datetime import timedelta
        from django.utils import timezone
        cinema = Cinema.objects.create(name='Тест', slug='test-cinema')
        movie = Movie.objects.create(title='Фильм', slug='film')
        source = DataSource.objects.create(name='src', url='https://test.tj')
        start = timezone.localtime().replace(microsecond=0) + timedelta(days=1)
        cancelled = Showtime.objects.create(cinema=cinema, movie=movie, starts_at=start - timedelta(hours=2), source=source)
        far = Showtime.objects.create(cinema=cinema, movie=movie, starts_at=start + timedelta(days=10), source=source)

        class LiveAdapter:
            used_live, errors = True, []

            def fetch_showtimes(self):
                return [{'cinema_slug': 'test-cinema', 'movie_slug': 'film', 'starts_at': start.isoformat()}]

        sync.sync_showtime_data(LiveAdapter(), source)
        self.assertFalse(Showtime.objects.filter(pk=cancelled.pk).exists())
        self.assertTrue(Showtime.objects.filter(pk=far.pk).exists())

    def test_snapshot_sync_keeps_showtimes(self):
        from datetime import timedelta
        from django.utils import timezone
        cinema = Cinema.objects.create(name='Тест', slug='test-cinema')
        movie = Movie.objects.create(title='Фильм', slug='film')
        source = DataSource.objects.create(name='src', url='https://test.tj')
        start = timezone.localtime().replace(microsecond=0) + timedelta(days=1)
        old = Showtime.objects.create(cinema=cinema, movie=movie, starts_at=start - timedelta(hours=2), source=source)

        class SnapshotAdapter:
            used_live, errors = False, ['site down']

            def fetch_showtimes(self):
                return [{'cinema_slug': 'test-cinema', 'movie_slug': 'film', 'starts_at': start.isoformat()}]

        sync.sync_showtime_data(SnapshotAdapter(), source)
        self.assertTrue(Showtime.objects.filter(pk=old.pk).exists())
