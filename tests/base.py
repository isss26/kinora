from datetime import timedelta
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from cinemas.models import Cinema, CinemaHall
from core.tests import make_user, PASSWORD
from movies.models import Movie, Genre, Person
from showtimes.models import Showtime


class KinoraTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        cls.drama = Genre.objects.create(name='Drama', name_ru='Драма', name_tg='Драма', slug='drama')
        cls.comedy = Genre.objects.create(name='Comedy', name_ru='Комедия', name_tg='Мазҳака', slug='comedy')
        cls.cinema = Cinema.objects.create(name='Кайхон Тест', slug='kayhon-test', address='проспект Рудаки 1',
                                           website='https://kayhon.tj/', tickets_url='https://kayhon.tj/tickets/')
        cls.hall = CinemaHall.objects.create(cinema=cls.cinema, name='Зал 1', rows=3, seats_per_row=4)
        cls.hall.build_seats()
        cls.movie = Movie.objects.create(title='Ёвар Ҷасур', original_title='Brave Hero', status='now',
                                         trailer_url='https://www.youtube.com/watch?v=abcdefghijk',
                                         languages='ru, tg', formats='2D, 3D')
        cls.movie.genres.add(cls.drama)
        cls.movie.directors.add(Person.objects.create(name='Джамшед Усмонов'))
        cls.movie.cast.add(Person.objects.create(name='Мунира Шахидӣ'))
        cls.movie.save()
        cls.other_movie = Movie.objects.create(title='Смешная История', status='now')
        cls.other_movie.genres.add(cls.comedy)
        cls.other_movie.save()
        tomorrow = timezone.localtime() + timedelta(days=1)
        cls.day = tomorrow.date()
        start = tomorrow.replace(hour=18, minute=0, second=0, microsecond=0)
        cls.show_min = Showtime.objects.create(movie=cls.movie, cinema=cls.cinema, hall=cls.hall, starts_at=start,
                                               format='3D', language='tg', price=30, price_verified=True, price_is_min=True,
                                               tickets_url='https://kayhon.tj/tickets/1')
        cls.show_exact = Showtime.objects.create(movie=cls.movie, cinema=cls.cinema, starts_at=start.replace(hour=11),
                                                 format='2D', language='ru', price=45, price_verified=True)
        cls.show_unknown = Showtime.objects.create(movie=cls.other_movie, cinema=cls.cinema, starts_at=start + timedelta(days=1),
                                                   format='2D', language='ru')
        cls.user = make_user('user@test.tj', 'Али')
        cls.other = make_user('other@test.tj', 'Вали')

    def setUp(self):
        cache.clear()

    def login(self, user=None):
        self.client.force_login(user or self.user)


__all__ = ['KinoraTestCase', 'PASSWORD']
