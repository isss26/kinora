from django.test import TestCase
from django.urls import reverse
from core.tests import make_user, make_movie, make_cinema, make_showtime


class ShowtimeListTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.movie = make_movie()
        self.cinema = make_cinema()
        make_showtime(self.movie, self.cinema, format='2D', price=30)
        make_showtime(self.movie, self.cinema, hours=30, format='IMAX', price=60)
        make_showtime(self.movie, self.cinema, hours=-5)

    def test_login_required(self):
        self.assertEqual(self.client.get(reverse('showtimes:list')).status_code, 302)

    def test_filters(self):
        self.client.force_login(self.user)
        url = reverse('showtimes:list')
        self.assertEqual(len(self.client.get(url).context['showtimes']), 2)
        self.assertEqual(len(self.client.get(url, {'format': 'imax'}).context['showtimes']), 1)
        self.assertEqual(len(self.client.get(url, {'price_max': '40'}).context['showtimes']), 1)
        self.assertEqual(len(self.client.get(url, {'price_max': 'abc', 'date': '2026-13-45'}).context['showtimes']), 2)
        self.assertEqual(self.client.get(url).context['formats'], ['2D', 'IMAX'])
