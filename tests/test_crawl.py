import re
from django.urls import reverse
from favorites.models import BookingRedirect
from notifications.models import Notification
from reviews.models import MovieReview, CinemaReview
from .base import KinoraTestCase

HREF = re.compile(r'href="([^"]*)"')


class UrlStatusTests(KinoraTestCase):
    def setUp(self):
        super().setUp()
        self.review = MovieReview.objects.create(movie=self.movie, author=self.user, rating=8, text='ok')
        self.cinema_review = CinemaReview.objects.create(cinema=self.cinema, author=self.user, rating=8)
        self.note = Notification.objects.create(user=self.user, category='genre', title='t', url='/movies/')

    def url_table(self):
        m, c, h = self.movie.slug, self.cinema.slug, self.hall.pk
        public = ['/', reverse('core:search') + '?q=ё', reverse('core:suggest') + '?q=ёв', reverse('movies:list'),
                  reverse('movies:cartoons'), reverse('movies:soon'), reverse('movies:genre', args=['drama']),
                  reverse('cinemas:list'), reverse('cinemas:detail', args=[c]), reverse('login'), reverse('register'),
                  reverse('password_reset'), reverse('password_reset_done'), reverse('password_reset_complete')]
        private = [reverse('movies:detail', args=[m]), reverse('movies:trailer', args=[m]), reverse('cinemas:hall', args=[c, h]),
                   reverse('showtimes:list'), reverse('tours:tour', args=[c]), reverse('tours:hall', args=[c, h]),
                   reverse('tours:scene_json', args=[c]), reverse('tours:hall_json', args=[c, h]),
                   reverse('reviews:movie_create', args=[m]), reverse('reviews:movie_edit', args=[self.review.pk]),
                   reverse('reviews:movie_delete', args=[self.review.pk]), reverse('reviews:cinema_create', args=[c]),
                   reverse('reviews:cinema_edit', args=[self.cinema_review.pk]), reverse('reviews:cinema_delete', args=[self.cinema_review.pk]),
                   reverse('favorites:list'), reverse('recommendations:list'), reverse('notifications:list'),
                   reverse('notifications:settings'), reverse('notification_settings'), reverse('profile'),
                   reverse('profile_edit'), reverse('change_password')]
        table = [(u, 200, 200) for u in public] + [(u, 302, 200) for u in private]
        table[table.index((reverse('login'), 200, 200))] = (reverse('login'), 200, 302)
        table[table.index((reverse('register'), 200, 200))] = (reverse('register'), 200, 302)
        table[table.index((reverse('reviews:movie_create', args=[m]), 302, 200))] = (reverse('reviews:movie_create', args=[m]), 302, 302)
        table[table.index((reverse('reviews:cinema_create', args=[c]), 302, 200))] = (reverse('reviews:cinema_create', args=[c]), 302, 302)
        table += [(reverse('core:go', args=[self.show_min.pk]), 302, 302), (reverse('core:go_cinema', args=[c]), 302, 302),
                  (reverse('movies:detail', args=['no-such-movie']), 302, 404), (reverse('cinemas:detail', args=['nope']), 404, 404),
                  (reverse('tours:tour', args=['nope']), 302, 404), ('/no/such/page/', 404, 404), ('/admin/', 302, 302)]
        return table

    def test_every_route_status_for_guest_and_user(self):
        table = self.url_table()
        for url, guest, _user in table:
            self.assertEqual(self.client.get(url).status_code, guest, f'guest {url}')
        self.login()
        for url, _guest, user in table:
            self.assertEqual(self.client.get(url).status_code, user, f'user {url}')
        BookingRedirect.objects.all().delete()

    def test_post_only_routes_reject_get(self):
        self.login()
        for url in [reverse('logout'), reverse('core:set_theme'), reverse('favorites:toggle_movie', args=[self.movie.pk]),
                    reverse('favorites:toggle_cinema', args=[self.cinema.pk]), reverse('favorites:toggle_watchlist', args=[self.movie.pk]),
                    reverse('notifications:read', args=[self.note.pk]), reverse('notifications:read_all')]:
            self.assertEqual(self.client.get(url).status_code, 405, url)


class LinkCrawlTests(KinoraTestCase):

    def crawl(self, pages):
        seen, checked = set(), 0
        for page in pages:
            response = self.client.get(page)
            self.assertEqual(response.status_code, 200, page)
            html = response.content.decode()
            for href in HREF.findall(html):
                self.assertNotIn(href, ('', '#'), f'dead link on {page}')
                href = href.replace('&amp;', '&')
                if not href.startswith('/') or href.startswith('//') or href.startswith(('/static/', '/media/')) or href in seen:
                    continue
                seen.add(href)
                if href.startswith(('/go/', '/admin/')):
                    continue
                status = self.client.get(href).status_code
                self.assertIn(status, (200, 302), f'{href} from {page}')
                checked += 1
        return checked

    def pages(self):
        return ['/', reverse('movies:list'), reverse('movies:cartoons'), reverse('movies:soon'), reverse('cinemas:list'),
                reverse('cinemas:detail', args=[self.cinema.slug]), reverse('core:search') + '?q=драма']

    def test_guest_links(self):
        self.assertGreater(self.crawl(self.pages()), 10)

    def test_user_links(self):
        MovieReview.objects.create(movie=self.movie, author=self.user, rating=8, text='ok')
        self.login()
        pages = self.pages() + [reverse('movies:detail', args=[self.movie.slug]), reverse('showtimes:list'),
                                reverse('profile'), reverse('favorites:list'), reverse('recommendations:list'),
                                reverse('notifications:list'), reverse('cinemas:hall', args=[self.cinema.slug, self.hall.pk]),
                                reverse('tours:tour', args=[self.cinema.slug]), reverse('tours:hall', args=[self.cinema.slug, self.hall.pk])]
        self.assertGreater(self.crawl(pages), 20)
