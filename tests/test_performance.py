import re
from datetime import timedelta
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from favorites.models import FavoriteMovie, Watchlist, ViewHistory, BookingRedirect
from movies.models import Movie
from reviews.models import MovieReview, CinemaReview
from showtimes.models import Showtime
from .base import KinoraTestCase


class QueryCountTests(KinoraTestCase):

    def add_data(self, n):
        for i in range(n):
            movie = Movie.objects.create(title=f'Фильм {i} {self.batch}', status='now', poster_url='https://kayhon.tj/p.jpg',
                                         backdrop_url='https://kayhon.tj/b.jpg', is_animation=i % 2 == 0)
            movie.genres.add(self.drama)
            Showtime.objects.create(movie=movie, cinema=self.cinema, hall=self.hall, price=30,
                                    starts_at=self.show_min.starts_at + timedelta(minutes=i + 10 * self.batch))
            MovieReview.objects.create(movie=movie, author=self.other, rating=7, text='')
            FavoriteMovie.objects.create(user=self.user, movie=movie)
            Watchlist.objects.create(user=self.user, movie=movie)
            ViewHistory.objects.create(user=self.user, movie=movie)
            BookingRedirect.objects.create(user=self.user, cinema=self.cinema, showtime=movie.showtimes.first(), url='https://kayhon.tj/')
        self.batch += 1

    def count(self, url):
        with CaptureQueriesContext(connection) as ctx:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        return len(ctx.captured_queries)

    def test_no_n_plus_one(self):
        self.batch = 0
        CinemaReview.objects.create(cinema=self.cinema, author=self.other, rating=8, hall=self.hall)
        self.login()
        urls = {'/': 38, reverse('movies:list'): 10, reverse('movies:detail', args=[self.movie.slug]): 28,
                reverse('cinemas:detail', args=[self.cinema.slug]): 18, reverse('profile'): 28, reverse('showtimes:list'): 12,
                reverse('favorites:list'): 12, reverse('recommendations:list'): 15}
        self.add_data(3)
        small = {url: self.count(url) for url in urls}
        self.add_data(10)
        for url, limit in urls.items():
            big = self.count(url)
            self.assertLessEqual(big, limit, url)
            self.assertLessEqual(big - small[url], 2, f'{url}: {small[url]} -> {big} queries')

    def test_three_js_only_on_tour_pages(self):
        self.login()
        for url in ['/', reverse('movies:detail', args=[self.movie.slug]), reverse('cinemas:detail', args=[self.cinema.slug]),
                    reverse('cinemas:hall', args=[self.cinema.slug, self.hall.pk])]:
            self.assertNotIn('three', self.client.get(url).content.decode().lower().replace('threed', ''), url)
        self.assertIn('three', self.client.get(reverse('tours:tour', args=[self.cinema.slug])).content.decode())

    def test_card_images_lazy(self):
        self.batch = 0
        self.add_data(3)
        html = self.client.get(reverse('movies:list')).content.decode()
        images = re.findall(r'<img [^>]*>', html)
        self.assertTrue(images)
        for img in images:
            self.assertIn('loading="lazy"', img)
