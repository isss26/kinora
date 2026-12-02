from django.test import TestCase
from django.urls import reverse
from core.tests import make_user, make_movie, make_cinema
from .models import MovieReview, CinemaReview


class MovieReviewTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.other = make_user('other@test.tj')
        self.movie = make_movie()
        self.client.force_login(self.user)

    def test_create_and_unique(self):
        url = reverse('reviews:movie_create', args=[self.movie.slug])
        self.assertRedirects(self.client.post(url, {'rating': 9, 'text': 'Отлично'}), reverse('movies:detail', args=[self.movie.slug]))
        review = MovieReview.objects.get()
        self.assertRedirects(self.client.get(url), reverse('reviews:movie_edit', args=[review.pk]))
        self.assertEqual(MovieReview.objects.count(), 1)

    def test_rating_range(self):
        response = self.client.post(reverse('reviews:movie_create', args=[self.movie.slug]), {'rating': 11})
        self.assertIn('rating', response.context['form'].errors)
        self.assertFalse(MovieReview.objects.exists())

    def test_edit_delete_only_own(self):
        review = MovieReview.objects.create(movie=self.movie, author=self.other, rating=5)
        self.assertEqual(self.client.post(reverse('reviews:movie_edit', args=[review.pk]), {'rating': 1}).status_code, 404)
        self.assertEqual(self.client.post(reverse('reviews:movie_delete', args=[review.pk])).status_code, 404)
        mine = MovieReview.objects.create(movie=self.movie, author=self.user, rating=5)
        self.client.post(reverse('reviews:movie_edit', args=[mine.pk]), {'rating': 7, 'text': ''})
        mine.refresh_from_db()
        self.assertEqual(mine.rating, 7)
        self.client.post(reverse('reviews:movie_delete', args=[mine.pk]))
        self.assertEqual(MovieReview.objects.count(), 1)


class CinemaReviewTests(TestCase):
    def test_cinema_review_flow(self):
        user = make_user()
        cinema = make_cinema()
        self.client.force_login(user)
        self.client.post(reverse('reviews:cinema_create', args=[cinema.slug]), {'rating': 8, 'comfort': 7, 'text': 'ok'})
        review = CinemaReview.objects.get()
        self.assertEqual((review.rating, review.comfort), (8, 7))
        self.client.post(reverse('reviews:cinema_delete', args=[review.pk]))
        self.assertFalse(CinemaReview.objects.exists())

    def test_guest_redirected(self):
        cinema = make_cinema()
        response = self.client.get(reverse('reviews:cinema_create', args=[cinema.slug]))
        self.assertTrue(response['Location'].startswith(reverse('login')))
