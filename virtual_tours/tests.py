from django.test import TestCase
from django.urls import reverse
from cinemas.models import CinemaHall
from core.tests import make_user, make_cinema
from .models import VirtualTour, VirtualTourPoint


class TourTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.cinema = make_cinema(halls_count=3, floors_count=2)
        self.hall = CinemaHall.objects.create(cinema=self.cinema, name='A', rows=2, seats_per_row=3)
        self.hall.build_seats()
        self.urls = [
            reverse('tours:tour', args=[self.cinema.slug]),
            reverse('tours:hall', args=[self.cinema.slug, self.hall.pk]),
            reverse('tours:scene_json', args=[self.cinema.slug]),
            reverse('tours:hall_json', args=[self.cinema.slug, self.hall.pk]),
        ]

    def test_guest_redirected(self):
        for url in self.urls:
            self.assertTrue(self.client.get(url)['Location'].startswith(reverse('login')), url)

    def test_pages_and_default_scene(self):
        self.client.force_login(self.user)
        for url in self.urls:
            self.assertEqual(self.client.get(url).status_code, 200, url)
        data = self.client.get(self.urls[2]).json()
        self.assertEqual(data['accuracy'], 'illustrative')
        self.assertEqual(len(data['scene']['floors']), 2)
        self.assertEqual(len(data['halls'][0]['seats']), 6)
        hall = self.client.get(self.urls[3]).json()
        self.assertEqual(hall['seats'][0], {'row': 1, 'number': 1, 'category': 'standard', 'price': None})

    def test_tour_scene_and_points(self):
        tour = VirtualTour.objects.create(cinema=self.cinema, accuracy='reconstructed', scene={'building': {'width': 10}})
        VirtualTourPoint.objects.create(tour=tour, name='Вход', kind='entrance')
        self.client.force_login(self.user)
        data = self.client.get(self.urls[2]).json()
        self.assertEqual(data['scene'], {'building': {'width': 10}})
        self.assertEqual(data['points'][0]['kind'], 'entrance')
        self.assertEqual(data['accuracy'], 'reconstructed')
