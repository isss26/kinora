from django.test import TestCase
from django.urls import reverse
from core.tests import make_user, make_movie, make_cinema, make_showtime
from favorites.models import ViewHistory, TrailerView
from reviews.models import MovieReview
from .models import Movie, Genre


class MovieModelTests(TestCase):
    def test_cyrillic_slug_and_unique(self):
        first = make_movie('Ҷангҳои ситораҳо')
        second = make_movie('Ҷангҳои ситораҳо')
        self.assertEqual(first.slug, 'janghoi-sitoraho')
        self.assertEqual(second.slug, first.slug + '-2')

    def test_soft_delete_and_restore(self):
        movie = make_movie()
        movie.delete()
        self.assertFalse(Movie.objects.filter(pk=movie.pk).exists())
        self.assertTrue(Movie.all_objects.filter(pk=movie.pk, is_deleted=True).exists())
        movie.restore()
        self.assertTrue(Movie.objects.filter(pk=movie.pk).exists())

    def test_genre_localized_name(self):
        genre = Genre.objects.create(name='Comedy', name_ru='Комедия', name_tg='Мазҳака')
        self.assertEqual(genre.localized_name('tg'), 'Мазҳака')
        self.assertEqual(genre.localized_name('en'), 'Comedy')
        self.assertEqual(genre.slug, 'comedy')


class MovieViewTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.genre = Genre.objects.create(name='Drama')
        self.movie = make_movie('Фильм', trailer_url='https://www.youtube.com/watch?v=abcdefghijk')
        self.movie.genres.add(self.genre)
        self.other = make_movie('Похожий')
        self.other.genres.add(self.genre)

    def test_public_lists(self):
        for name in ['movies:list', 'movies:cartoons', 'movies:soon']:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200)
        response = self.client.get(reverse('movies:genre', args=[self.genre.slug]))
        self.assertEqual(len(response.context['movies']), 2)

    def test_guest_redirected_from_detail_and_trailer(self):
        for name in ['movies:detail', 'movies:trailer']:
            url = reverse(name, args=[self.movie.slug])
            response = self.client.get(url)
            self.assertRedirects(response, f"{reverse('login')}?next={url}", fetch_redirect_response=False)

    def test_detail_context_and_history(self):
        other_user = make_user('b@test.tj')
        MovieReview.objects.create(movie=self.movie, author=self.user, rating=8)
        MovieReview.objects.create(movie=self.movie, author=other_user, rating=6)
        cinema = make_cinema(website='https://c.tj')
        make_showtime(self.movie, cinema, language='ru', format='2D')
        make_showtime(self.movie, cinema, hours=48, language='tg', format='3D')
        self.client.force_login(self.user)
        response = self.client.get(reverse('movies:detail', args=[self.movie.slug]))
        self.assertEqual(response.context['rating']['avg'], 7)
        self.assertEqual(response.context['rating']['count'], 2)
        self.assertEqual(response.context['my_review'].rating, 8)
        self.assertIn(self.other, list(response.context['similar']))
        self.assertEqual(len(response.context['showtimes_by_cinema'][0]['showtimes']), 2)
        self.assertEqual(response.context['languages'], ['ru', 'tg'])
        self.assertTrue(ViewHistory.objects.filter(user=self.user, movie=self.movie).exists())
        response = self.client.get(reverse('movies:detail', args=[self.movie.slug]), {'format': '3D'})
        self.assertEqual(len(response.context['showtimes_by_cinema'][0]['showtimes']), 1)
        self.client.get(reverse('movies:detail', args=[self.movie.slug]))
        self.assertEqual(ViewHistory.objects.count(), 1)

    def test_trailer_records_view(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('movies:trailer', args=[self.movie.slug]))
        self.assertEqual(response.context['embed_url'], 'https://www.youtube-nocookie.com/embed/abcdefghijk')
        self.assertEqual(TrailerView.objects.count(), 1)

    def test_deleted_movie_404(self):
        self.client.force_login(self.user)
        self.movie.soft_delete()
        self.assertEqual(self.client.get(reverse('movies:detail', args=[self.movie.slug])).status_code, 404)
