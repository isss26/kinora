from django.db.models import Avg
from django.urls import reverse
from movies.models import Movie
from reviews.models import MovieReview, CinemaReview
from recommendations.services import recommend_for
from .base import KinoraTestCase


class SearchTests(KinoraTestCase):
    def found(self, q):
        return list(self.client.get(reverse('core:search'), {'q': q}).context['movies'])

    def test_search_cyrillic_case_insensitive_and_tajik(self):
        for q in ['ёвар', 'ЁВАР ҶАСУР', 'ҷасур', 'brave', 'HERO']:
            self.assertIn(self.movie, self.found(q), q)
        self.assertNotIn(self.other_movie, self.found('ҷасур'))

    def test_search_by_actor_director_genre(self):
        for q in ['усмонов', 'ШАХИДӢ', 'драма']:
            self.assertIn(self.movie, self.found(q), q)
        self.assertIn(self.other_movie, self.found('комедия'))

    def test_search_cinema(self):
        response = self.client.get(reverse('core:search'), {'q': 'КАЙХОН'})
        self.assertEqual(list(response.context['cinemas']), [self.cinema])
        data = self.client.get(reverse('core:suggest'), {'q': 'рудаки'}).json()
        self.assertEqual(data['results'][0]['type'], 'cinema')

    def test_suggest_needs_two_chars(self):
        self.assertEqual(self.client.get(reverse('core:suggest'), {'q': 'ё'}).json(), {'results': []})


class ShowtimeFilterTests(KinoraTestCase):
    def listed(self, **params):
        self.login()
        return set(self.client.get(reverse('showtimes:list'), params).context['showtimes'])

    def test_filters(self):
        everything = {self.show_min, self.show_exact, self.show_unknown}
        self.assertEqual(self.listed(), everything)
        self.assertEqual(self.listed(date=self.day.isoformat()), {self.show_min, self.show_exact})
        self.assertEqual(self.listed(cinema=self.cinema.slug), everything)
        self.assertEqual(self.listed(cinema='nope'), set())
        self.assertEqual(self.listed(movie=self.movie.slug), {self.show_min, self.show_exact})
        self.assertEqual(self.listed(time_from='12:00', date=self.day.isoformat()), {self.show_min})
        self.assertEqual(self.listed(language='TG'), {self.show_min})
        self.assertEqual(self.listed(format='2d'), {self.show_exact, self.show_unknown})
        self.assertEqual(self.listed(price_max='40'), {self.show_min})

    def test_bad_filter_values_do_not_crash(self):
        self.assertEqual(len(self.listed(date='2026-13-40', time_from='99:99', price_max='abc')), 3)

    def test_movie_detail_filters(self):
        self.login()
        url = reverse('movies:detail', args=[self.movie.slug])
        groups = self.client.get(url, {'format': '3D'}).context['showtimes_by_cinema']
        self.assertEqual(groups[0]['showtimes'], [self.show_min])


class PriceDisplayTests(KinoraTestCase):
    def test_price_labels(self):
        self.login()
        html = self.client.get(reverse('showtimes:list')).content.decode()
        self.assertIn('от 30 TJS', html)
        self.assertIn('>45 TJS<', html)
        self.assertNotIn('от 45 TJS', html)
        self.assertIn('Цена уточняется', html)


class RatingAndRecommendationTests(KinoraTestCase):
    def test_avg_ratings_via_orm(self):
        MovieReview.objects.create(movie=self.movie, author=self.user, rating=8, text='a')
        MovieReview.objects.create(movie=self.movie, author=self.other, rating=5, text='b')
        movie = Movie.objects.annotate(avg_rating=Avg('reviews__rating')).get(pk=self.movie.pk)
        self.assertEqual(movie.avg_rating, 6.5)
        self.login()
        response = self.client.get(reverse('movies:detail', args=[self.movie.slug]))
        self.assertEqual(response.context['rating'], {'avg': 6.5, 'count': 2})
        CinemaReview.objects.create(cinema=self.cinema, author=self.user, rating=9, comfort=7, text='')
        rating = self.client.get(reverse('cinemas:detail', args=[self.cinema.slug])).context['rating']
        self.assertEqual((rating['avg'], rating['comfort'], rating['count']), (9, 7, 1))

    def test_recommendations_non_empty_and_exclude_rated(self):
        self.assertTrue(recommend_for(self.user))
        MovieReview.objects.create(movie=self.movie, author=self.user, rating=9, text='')
        recommended = recommend_for(self.user)
        self.assertTrue(recommended)
        self.assertNotIn(self.movie, recommended)
        self.login()
        movies = self.client.get(reverse('recommendations:list')).context['movies']
        self.assertNotIn(self.movie, movies)
