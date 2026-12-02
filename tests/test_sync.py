from unittest import mock
import requests
from django.core.management import call_command
from django.test import TestCase
from integrations.adapters.base import BaseAdapter
from integrations.models import SyncLog
from integrations.tests import PREMIER_HTML, KAYHON_HTML
from showtimes.models import Showtime


def fake_get(self, url):
    if 'kinopremierzal.tj/schedule' in url:
        return PREMIER_HTML
    if url.endswith('kayhon.tj/now/'):
        return KAYHON_HTML
    return '<html></html>'


@mock.patch.object(requests.Session, 'get', side_effect=AssertionError('real HTTP in tests'))
class SyncCommandTests(TestCase):
    def run_sync(self, *args):
        call_command('sync_all', *args, stdout=mock.Mock())

    def test_offline_sync_marks_premier_min_prices(self, _http):
        self.run_sync('--offline')
        premier = Showtime.objects.filter(cinema__slug='premier-zal-dushanbe', price__isnull=False)
        self.assertTrue(premier.exists())
        self.assertFalse(premier.filter(price_is_min=False).exists())
        self.assertFalse(Showtime.objects.exclude(cinema__slug='premier-zal-dushanbe').filter(price_is_min=True).exists())

    def test_live_sync_with_mocked_pages(self, _http):
        self.run_sync('--offline')
        with mock.patch.object(BaseAdapter, 'get', fake_get):
            self.run_sync()
        live = Showtime.objects.get(cinema__slug='premier-zal-dushanbe', external_id='1')
        self.assertEqual((live.price, live.price_is_min, live.format), (30, True, '2D'))
        self.assertTrue(Showtime.objects.filter(cinema__slug='kayhon', hall__name='VIP-зал', price=25).exists())
        self.assertFalse(SyncLog.objects.filter(status='error').exists())

    def test_network_down_falls_back_to_snapshot(self, _http):
        with mock.patch.object(BaseAdapter, 'get', side_effect=requests.ConnectionError('down')):
            self.run_sync()
        self.assertGreater(Showtime.objects.count(), 0)
        self.assertTrue(SyncLog.objects.filter(status='partial').exists())
        self.assertFalse(SyncLog.objects.filter(status='error').exists())
