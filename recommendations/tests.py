from django.test import TestCase
from django.urls import reverse
from core.tests import make_user, make_movie
from favorites.models import FavoriteMovie
from movies.models import Genre
from .services import recommend_for


class RecommendationTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.horror = Genre.objects.create(name='Horror')
        comedy = Genre.objects.create(name='Comedy')
        self.liked = make_movie('Liked')
        self.liked.genres.add(self.horror)
        self.match = make_movie('Match')
        self.match.genres.add(self.horror)
        self.other = make_movie('Other')
        self.other.genres.add(comedy)

    def test_fallback_popular(self):
        self.assertEqual(len(recommend_for(self.user)), 3)

    def test_genre_affinity_excludes_favorites(self):
        FavoriteMovie.objects.create(user=self.user, movie=self.liked)
        result = recommend_for(self.user)
        self.assertEqual(result[0], self.match)
        self.assertNotIn(self.liked, result)

    def test_page(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse('recommendations:list')).status_code, 200)
