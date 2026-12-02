from datetime import timedelta
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from accounts.models import User
from cinemas.models import Cinema
from favorites.models import BookingRedirect
from integrations.models import DataSource
from movies.models import Movie, Genre
from showtimes.models import Showtime

PASSWORD = 'Kino-Secret-2026'


def make_user(email='user@test.tj', name='Test'):
    return User.objects.create_user(username=email, email=email, password=PASSWORD, first_name=name)


def make_movie(title='Тестовый фильм', **kwargs):
    return Movie.objects.create(title=title, **kwargs)


def make_cinema(name='Тест Синема', **kwargs):
    return Cinema.objects.create(name=name, **kwargs)


def make_showtime(movie, cinema, hours=24, **kwargs):
    return Showtime.objects.create(movie=movie, cinema=cinema, starts_at=timezone.now() + timedelta(hours=hours), **kwargs)


class HomeAndSearchTests(TestCase):
    def setUp(self):
        drama = Genre.objects.create(name='Drama', name_ru='Драма', name_tg='Драма')
        self.movie = make_movie('Звёздный Путь', original_title='Star Road')
        self.movie.genres.add(drama)
        make_cinema('Кинотеатр Ватан', address='проспект Рудаки')

    def test_home_public(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertIn('hero_movies', response.context)
        self.assertIn(self.movie, response.context['popular'])

    def test_search_cyrillic_case_insensitive(self):
        for q in ['звёздный', 'ЗВЁЗДНЫЙ', 'star', 'драма']:
            response = self.client.get(reverse('core:search'), {'q': q})
            self.assertIn(self.movie, list(response.context['movies']), q)
        response = self.client.get(reverse('core:search'), {'q': 'ватан'})
        self.assertEqual(len(response.context['cinemas']), 1)

    def test_suggest_json(self):
        data = self.client.get(reverse('core:suggest'), {'q': 'ЗВЁЗ'}).json()
        self.assertEqual(data['results'][0]['type'], 'movie')
        self.assertEqual(data['results'][0]['url'], self.movie.get_absolute_url())


class GoRedirectTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.cinema = make_cinema(website='https://cinema.tj/')
        self.movie = make_movie()
        self.client.login(username=self.user.username, password=PASSWORD)

    def test_go_allowed_creates_redirect(self):
        showtime = make_showtime(self.movie, self.cinema, tickets_url='https://tickets.cinema.tj/s/1')
        response = self.client.get(reverse('core:go', args=[showtime.pk]), {'seat': 'R5-12<script>'})
        self.assertRedirects(response, 'https://tickets.cinema.tj/s/1', fetch_redirect_response=False)
        redirect = BookingRedirect.objects.get()
        self.assertEqual(redirect.seat_label, 'R5-12script')
        self.assertEqual(redirect.user, self.user)

    def test_go_blocks_foreign_host(self):
        showtime = make_showtime(self.movie, self.cinema, tickets_url='https://evil.example.com/phish')
        response = self.client.get(reverse('core:go', args=[showtime.pk]))
        self.assertRedirects(response, reverse('cinemas:detail', args=[self.cinema.slug]))
        self.assertFalse(BookingRedirect.objects.exists())

    def test_go_datasource_domain_allowed(self):
        DataSource.objects.create(name='Tickets', kind='ticketing', allowed_domains='tickets.tj, kassa.tj')
        showtime = make_showtime(self.movie, self.cinema, tickets_url='https://kassa.tj/buy')
        response = self.client.get(reverse('core:go', args=[showtime.pk]))
        self.assertEqual(response['Location'], 'https://kassa.tj/buy')

    def test_go_without_url(self):
        cinema = make_cinema('Без сайта')
        showtime = make_showtime(self.movie, cinema)
        response = self.client.get(reverse('core:go', args=[showtime.pk]))
        self.assertRedirects(response, reverse('cinemas:detail', args=[cinema.slug]))

    def test_go_requires_login(self):
        self.client.logout()
        showtime = make_showtime(self.movie, self.cinema)
        response = self.client.get(reverse('core:go', args=[showtime.pk]))
        self.assertTrue(response['Location'].startswith(reverse('login')))


class MiddlewareTests(TestCase):
    def setUp(self):
        cache.clear()
        make_user()

    def test_login_rate_limit(self):
        url = reverse('login')
        for _ in range(5):
            self.assertEqual(self.client.post(url, {'email': 'user@test.tj', 'password': 'wrong'}).status_code, 200)
        response = self.client.post(url, {'email': 'user@test.tj', 'password': PASSWORD})
        self.assertEqual(response.status_code, 429)
        cache.clear()
        self.assertEqual(self.client.post(url, {'email': 'user@test.tj', 'password': PASSWORD}).status_code, 302)

    def test_set_theme(self):
        response = self.client.post(reverse('core:set_theme'), {'theme': 'light'}, HTTP_ACCEPT='application/json')
        self.assertEqual(response.json()['theme'], 'light')
        self.assertEqual(response.cookies['theme'].value, 'light')

    def test_profile_language_activated(self):
        user = User.objects.get()
        user.profile.language = 'en'
        user.profile.save()
        self.client.login(username=user.username, password=PASSWORD)
        response = self.client.get(reverse('home'))
        self.assertEqual(response.headers['Content-Language'], 'en')


class AuditFixTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_rate_limit_per_email_not_global(self):
        make_user('victim@test.tj')
        for _ in range(6):
            self.client.post(reverse('login'), {'email': 'attacker@test.tj', 'password': 'wrong'})
        response = self.client.post(reverse('login'), {'email': 'victim@test.tj', 'password': PASSWORD})
        self.assertEqual(response.status_code, 302)

    def test_suggest_matches_words_in_any_order(self):
        make_cinema('Премьер Зал Душанбе')
        titles = [r['title'] for r in self.client.get(reverse('core:suggest'), {'q': 'зал премьер'}).json()['results']]
        self.assertIn('Премьер Зал Душанбе', titles)

    def test_admin_link_only_for_staff(self):
        user = make_user()
        user.role = 'admin'
        user.save()
        self.client.force_login(user)
        self.assertFalse(self.client.get(reverse('home')).context['is_admin'])
        user.is_staff = True
        user.save()
        self.assertTrue(self.client.get(reverse('home')).context['is_admin'])

    def test_admin_has_no_hard_delete_action(self):
        from django.contrib.admin.sites import site
        from django.test import RequestFactory
        admin_user = User.objects.create_superuser('boss@test.tj', 'boss@test.tj', PASSWORD)
        request = RequestFactory().get('/admin/')
        request.user = admin_user
        actions = site._registry[Movie].get_actions(request)
        self.assertNotIn('delete_selected', actions)
        self.assertIn('soft_delete_movies', actions)

    def test_trailer_view_one_row_per_movie(self):
        from favorites.models import TrailerView
        user = make_user()
        movie = make_movie()
        self.client.force_login(user)
        for _ in range(3):
            self.client.get(reverse('movies:trailer', args=[movie.slug]))
        self.assertEqual(TrailerView.objects.filter(user=user, movie=movie).count(), 1)

    def test_popular_counts_each_table_once(self):
        from favorites.models import FavoriteMovie, ViewHistory
        from movies.services import popular_movies
        a, b = make_movie('Первый'), make_movie('Второй')
        for i in range(3):
            u = make_user(f'fan{i}@test.tj')
            FavoriteMovie.objects.create(user=u, movie=b)
            ViewHistory.objects.create(user=u, movie=b)
        ranked = popular_movies(Movie.objects.filter(pk__in=[a.pk, b.pk]))
        self.assertEqual(ranked[0], b)
        self.assertEqual(ranked[0].popularity, 6)
