from django.test import TestCase
from django.urls import reverse
from core.tests import make_user, make_movie, make_cinema, make_showtime
from favorites.models import Watchlist
from movies.models import Genre
from .models import Notification


class NotificationSignalTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.movie = make_movie()
        Notification.objects.all().delete()

    def test_new_showtime_for_watchlist_user(self):
        other = make_user('other@test.tj')
        Notification.objects.all().delete()
        Watchlist.objects.create(user=self.user, movie=self.movie)
        cinema = make_cinema()
        make_showtime(self.movie, cinema)
        make_showtime(self.movie, cinema, hours=50)
        self.assertEqual(self.user.notifications.filter(category='watchlist_start').count(), 1)
        self.assertFalse(other.notifications.exists())

    def test_disabled_category(self):
        self.user.notification_settings.watchlist_start = False
        self.user.notification_settings.save()
        Watchlist.objects.create(user=self.user, movie=self.movie)
        make_showtime(self.movie, make_cinema())
        self.assertFalse(Notification.objects.exists())

    def test_new_movie_and_genre(self):
        genre = Genre.objects.create(name='Drama')
        self.user.profile.favorite_genres.add(genre)
        movie = make_movie('Новинка')
        self.assertTrue(self.user.notifications.filter(category='new_movie').exists())
        movie.genres.add(genre)
        self.assertTrue(self.user.notifications.filter(category='genre').exists())

    def test_price_change(self):
        Watchlist.objects.create(user=self.user, movie=self.movie)
        showtime = make_showtime(self.movie, make_cinema(), price=30, price_verified=True)
        showtime.price = 35
        showtime.save()
        self.assertTrue(self.user.notifications.filter(category='price_change').exists())

    def test_views(self):
        Notification.objects.create(user=self.user, category='new_movie', title='T', url='/movies/')
        self.client.force_login(self.user)
        response = self.client.get(reverse('notifications:list'))
        self.assertEqual(len(response.context['unread_ids']), 1)
        self.assertFalse(Notification.objects.filter(is_read=False).exists())
        note = Notification.objects.create(user=self.user, category='new_movie', title='T2', url='/x/')
        self.assertEqual(self.client.post(reverse('notifications:read', args=[note.pk]))['Location'], '/x/')
        self.client.post(reverse('notifications:read_all'))
        response = self.client.post(reverse('notifications:settings'), {'new_movie': 'on'})
        self.user.notification_settings.refresh_from_db()
        self.assertFalse(self.user.notification_settings.genre)


class NotificationFixTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.movie = make_movie()
        Notification.objects.all().delete()

    def test_new_showtime_for_favorite_user(self):
        from favorites.models import FavoriteMovie
        FavoriteMovie.objects.create(user=self.user, movie=self.movie)
        make_showtime(self.movie, make_cinema())
        self.assertEqual(self.user.notifications.filter(category='new_showtime').count(), 1)

    def test_new_showtime_switch_off(self):
        from favorites.models import FavoriteMovie
        self.user.notification_settings.new_showtime = False
        self.user.notification_settings.save()
        FavoriteMovie.objects.create(user=self.user, movie=self.movie)
        make_showtime(self.movie, make_cinema())
        self.assertFalse(self.user.notifications.exists())

    def test_email_only_after_commit(self):
        from django.core import mail
        from django.test import override_settings
        self.user.notification_settings.email_enabled = True
        self.user.notification_settings.save()
        Watchlist.objects.create(user=self.user, movie=self.movie)
        with override_settings(EMAIL_ENABLED=True):
            with self.captureOnCommitCallbacks(execute=False) as callbacks:
                make_showtime(self.movie, make_cinema())
            self.assertEqual(len(mail.outbox), 0)
            for callback in callbacks:
                callback()
        self.assertEqual(len(mail.outbox), 1)
