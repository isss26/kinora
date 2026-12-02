from django.test import TestCase
from django.urls import reverse
from core.tests import make_user, make_movie, make_cinema
from .models import FavoriteMovie, FavoriteCinema, Watchlist


class FavoriteTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.movie = make_movie()
        self.cinema = make_cinema()

    def test_guest_redirected(self):
        response = self.client.post(reverse('favorites:toggle_movie', args=[self.movie.pk]))
        self.assertTrue(response['Location'].startswith(reverse('login')))

    def test_toggle_movie_redirect_and_json(self):
        self.client.force_login(self.user)
        url = reverse('favorites:toggle_movie', args=[self.movie.pk])
        response = self.client.post(url, {'next': '/movies/'})
        self.assertEqual(response['Location'], '/movies/')
        self.assertTrue(FavoriteMovie.objects.filter(user=self.user).exists())
        response = self.client.post(url, headers={'X-Requested-With': 'fetch'})
        self.assertEqual(response.json(), {'active': False})
        self.assertFalse(FavoriteMovie.objects.exists())
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_toggle_open_redirect_blocked(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('favorites:toggle_cinema', args=[self.cinema.pk]), {'next': '//evil.com'})
        self.assertEqual(response['Location'], reverse('favorites:list'))
        self.assertTrue(FavoriteCinema.objects.exists())

    def test_watchlist_and_list(self):
        self.client.force_login(self.user)
        self.client.post(reverse('favorites:toggle_watchlist', args=[self.movie.pk]))
        self.assertTrue(Watchlist.objects.exists())
        response = self.client.get(reverse('favorites:list'))
        self.assertEqual(len(response.context['watchlist']), 1)
