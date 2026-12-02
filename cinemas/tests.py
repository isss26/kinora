from django.test import TestCase
from django.urls import reverse
from core.tests import make_user, make_movie, make_cinema, make_showtime
from reviews.models import CinemaReview
from .models import CinemaHall, CinemaFloor


class CinemaTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.cinema = make_cinema('Кайҳон')
        floor = CinemaFloor.objects.create(cinema=self.cinema, number=1)
        self.hall = CinemaHall.objects.create(cinema=self.cinema, floor=floor, name='Зал 1', layout={
            'rows': [{'label': '1', 'seats': 3}, {'label': '2', 'seats': 2, 'category': 'vip', 'price': 50}]})

    def test_build_seats(self):
        self.assertEqual(self.hall.build_seats(), 5)
        self.assertEqual(self.hall.seats.filter(category='vip', row=2).count(), 2)
        self.hall.refresh_from_db()
        self.assertEqual(self.hall.capacity, 5)
        hall = CinemaHall.objects.create(cinema=self.cinema, name='Зал 2', rows=2, seats_per_row=4)
        self.assertEqual(hall.build_seats(), 8)

    def test_list_annotations(self):
        CinemaReview.objects.create(cinema=self.cinema, author=self.user, rating=9, comfort=8)
        make_showtime(make_movie(), self.cinema)
        response = self.client.get(reverse('cinemas:list'))
        cinema = response.context['cinemas'][0]
        self.assertEqual((cinema.avg_rating, cinema.showtimes_count), (9, 1))

    def test_detail_public_short_and_full(self):
        make_showtime(make_movie(), self.cinema)
        response = self.client.get(reverse('cinemas:detail', args=[self.cinema.slug]))
        self.assertTrue(response.context['is_short'])
        self.assertEqual(response.context['showtimes_by_movie'], [])
        self.client.force_login(self.user)
        response = self.client.get(reverse('cinemas:detail', args=[self.cinema.slug]))
        self.assertEqual(len(response.context['showtimes_by_movie']), 1)

    def test_hall_view_login_and_note(self):
        url = reverse('cinemas:hall', args=[self.cinema.slug, self.hall.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        self.hall.build_seats()
        self.client.force_login(self.user)
        response = self.client.get(url)
        self.assertEqual(len(response.context['rows']), 2)
        self.assertEqual(response.context['accuracy'], 'illustrative')
        self.assertContains(response, 'Доступность уточняется на сайте кинотеатра')
