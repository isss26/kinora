from django.conf import settings
from django.urls import reverse
from favorites.models import FavoriteMovie, FavoriteCinema, Watchlist, BookingRedirect
from movies.models import Movie
from notifications.models import Notification
from reviews.models import MovieReview, CinemaReview
from showtimes.models import Showtime
from .base import KinoraTestCase


class FavoritesTests(KinoraTestCase):
    def test_toggle_form_and_fetch_json(self):
        self.login()
        detail = reverse('movies:detail', args=[self.movie.slug])
        url = reverse('favorites:toggle_movie', args=[self.movie.pk])
        self.assertRedirects(self.client.post(url, {'next': detail}), detail)
        self.assertTrue(FavoriteMovie.objects.filter(user=self.user, movie=self.movie).exists())
        self.assertEqual(self.client.post(url, HTTP_X_REQUESTED_WITH='fetch').json(), {'active': False})
        self.assertFalse(FavoriteMovie.objects.exists())
        self.assertEqual(self.client.get(url).status_code, 405)

        url = reverse('favorites:toggle_watchlist', args=[self.movie.pk])
        self.assertEqual(self.client.post(url, HTTP_ACCEPT='application/json').json(), {'active': True})
        self.assertTrue(Watchlist.objects.filter(user=self.user).exists())
        url = reverse('favorites:toggle_cinema', args=[self.cinema.pk])
        self.assertEqual(self.client.post(url, HTTP_X_REQUESTED_WITH='fetch').json(), {'active': True})
        self.assertTrue(FavoriteCinema.objects.filter(user=self.user).exists())
        self.assertEqual(self.client.post(reverse('favorites:toggle_movie', args=[999999])).status_code, 404)


class ReviewTests(KinoraTestCase):
    def test_movie_review_crud(self):
        self.login()
        create = reverse('reviews:movie_create', args=[self.movie.slug])
        self.assertRedirects(self.client.post(create, {'rating': 8, 'text': 'Хорошо'}),
                             reverse('movies:detail', args=[self.movie.slug]))
        review = MovieReview.objects.get()
        self.assertRedirects(self.client.get(create), reverse('reviews:movie_edit', args=[review.pk]))
        self.assertEqual(self.client.post(create, {'rating': 3, 'text': 'x'}).status_code, 302)
        self.assertEqual(MovieReview.objects.count(), 1)
        self.client.post(reverse('reviews:movie_edit', args=[review.pk]), {'rating': 10, 'text': 'Шедевр'})
        review.refresh_from_db()
        self.assertEqual((review.rating, review.text), (10, 'Шедевр'))
        self.assertEqual(self.client.post(reverse('reviews:movie_edit', args=[review.pk]), {'rating': 11, 'text': ''}).status_code, 200)
        self.client.get(reverse('reviews:movie_delete', args=[review.pk]))
        self.assertTrue(MovieReview.objects.exists())
        self.client.post(reverse('reviews:movie_delete', args=[review.pk]))
        self.assertFalse(MovieReview.objects.exists())

    def test_only_own_review_can_be_changed(self):
        review = MovieReview.objects.create(movie=self.movie, author=self.other, rating=7, text='чужой')
        self.login()
        self.assertEqual(self.client.get(reverse('reviews:movie_edit', args=[review.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('reviews:movie_edit', args=[review.pk]), {'rating': 1, 'text': 'x'}).status_code, 404)
        self.assertEqual(self.client.post(reverse('reviews:movie_delete', args=[review.pk])).status_code, 404)
        self.assertTrue(MovieReview.objects.filter(pk=review.pk, rating=7).exists())
        cinema_review = CinemaReview.objects.create(cinema=self.cinema, author=self.other, rating=5)
        self.assertEqual(self.client.post(reverse('reviews:cinema_delete', args=[cinema_review.pk])).status_code, 404)

    def test_cinema_review_with_comfort(self):
        self.login()
        response = self.client.post(reverse('reviews:cinema_create', args=[self.cinema.slug]),
                                    {'rating': 9, 'hall': self.hall.pk, 'comfort': 8, 'text': 'Удобные кресла'})
        self.assertRedirects(response, reverse('cinemas:detail', args=[self.cinema.slug]))
        review = CinemaReview.objects.get()
        self.assertEqual((review.rating, review.comfort, review.hall), (9, 8, self.hall))
        response = self.client.post(reverse('reviews:cinema_edit', args=[review.pk]), {'rating': 9, 'comfort': 0})
        self.assertIn('comfort', response.context['form'].errors)

    def test_review_text_is_escaped(self):
        MovieReview.objects.create(movie=self.movie, author=self.other, rating=7, text='<script>alert(1)</script>')
        self.login()
        html = self.client.get(reverse('movies:detail', args=[self.movie.slug])).content.decode()
        self.assertNotIn('<script>alert(1)</script>', html)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', html)


class NotificationTests(KinoraTestCase):
    def test_signals_create_notifications(self):
        Watchlist.objects.create(user=self.user, movie=self.other_movie)
        Movie.objects.create(title='Новинка', status='now')
        self.assertTrue(Notification.objects.filter(user=self.user, category='new_movie').exists())
        Showtime.objects.create(movie=self.other_movie, cinema=self.cinema, starts_at=self.show_unknown.starts_at.replace(hour=9))
        self.assertTrue(Notification.objects.filter(user=self.user, category='watchlist_start').exists())
        self.assertFalse(Notification.objects.filter(user=self.other, category='watchlist_start').exists())

    def test_disabled_category_and_read(self):
        self.login()
        data = {'new_movie': '', 'premiere': 'on', 'new_showtime': 'on', 'watchlist_start': 'on', 'price_change': 'on', 'genre': 'on'}
        self.assertRedirects(self.client.post(reverse('notifications:settings'), data), reverse('notifications:settings'))
        Movie.objects.create(title='Тихий фильм', status='now')
        self.assertFalse(Notification.objects.filter(user=self.user, category='new_movie').exists())
        self.assertTrue(Notification.objects.filter(user=self.other, category='new_movie').exists())

        one = Notification.objects.create(user=self.user, category='genre', title='a', url='/movies/')
        Notification.objects.create(user=self.user, category='genre', title='b')
        foreign = Notification.objects.filter(user=self.other).first()
        self.assertEqual(self.client.post(reverse('notifications:read', args=[foreign.pk])).status_code, 404)
        self.assertRedirects(self.client.post(reverse('notifications:read', args=[one.pk])), '/movies/', fetch_redirect_response=False)
        one.refresh_from_db()
        self.assertTrue(one.is_read)
        self.client.post(reverse('notifications:read_all'))
        self.assertFalse(self.user.notifications.filter(is_read=False).exists())
        self.assertTrue(self.other.notifications.filter(is_read=False).exists())


class LanguageAndThemeTests(KinoraTestCase):
    def test_set_language_cookie_and_translated_navbar(self):
        for code, word in [('en', 'Movies'), ('tg', 'Филмҳо'), ('ru', 'Фильмы')]:
            response = self.client.post(reverse('set_language'), {'language': code, 'next': '/'})
            self.assertEqual(response.cookies[settings.LANGUAGE_COOKIE_NAME].value, code)
            page = self.client.get(reverse('home'))
            self.assertEqual(page.headers['Content-Language'], code)
            self.assertContains(page, '>%s</a>' % word)

    def test_theme_saved_to_profile_and_cookie(self):
        self.login()
        response = self.client.post(reverse('core:set_theme'), {'theme': 'light', 'next': '/movies/'})
        self.assertRedirects(response, '/movies/', fetch_redirect_response=False)
        self.assertEqual(response.cookies['theme'].value, 'light')
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.theme, 'light')
        self.assertContains(self.client.get(reverse('home')), 'data-theme="light"')
        self.client.post(reverse('core:set_theme'), {'theme': 'evil"><script>'})
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.theme, 'dark')


class TourJsonTests(KinoraTestCase):
    def test_json_shape_and_login(self):
        scene = reverse('tours:scene_json', args=[self.cinema.slug])
        hall = reverse('tours:hall_json', args=[self.cinema.slug, self.hall.pk])
        for url in (scene, hall):
            self.assertTrue(self.client.get(url)['Location'].startswith(reverse('login')))
        self.login()
        data = self.client.get(scene).json()
        for key in ('cinema', 'accuracy', 'warning', 'model_url', 'floors', 'points', 'halls', 'scene'):
            self.assertIn(key, data)
        self.assertEqual(data['cinema']['slug'], self.cinema.slug)
        data = self.client.get(hall).json()
        self.assertEqual(len(data['seats']), 12)
        self.assertEqual(set(data['seats'][0]), {'row', 'number', 'category', 'price'})
        self.assertIn('availability_note', data)
        self.assertEqual(self.client.get(reverse('tours:hall_json', args=[self.cinema.slug, 99999])).status_code, 404)


class BookingRedirectTests(KinoraTestCase):
    def test_redirect_logged_and_not_called_purchase(self):
        self.login()
        response = self.client.get(reverse('core:go', args=[self.show_min.pk]), {'seat': 'Р2-3'})
        self.assertEqual(response['Location'], 'https://kayhon.tj/tickets/1')
        redirect = BookingRedirect.objects.get()
        self.assertEqual((redirect.user, redirect.showtime, redirect.seat_label), (self.user, self.show_min, 'Р2-3'))
        html = self.client.get(reverse('profile')).content.decode().lower()
        self.assertIn('kayhon.tj/tickets/1', html)
        for word in ('покупка совершена', 'куплен', 'оплачено', 'ваш билет'):
            self.assertNotIn(word, html)
