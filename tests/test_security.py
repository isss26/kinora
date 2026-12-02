import io
from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse
from PIL import Image
from favorites.models import FavoriteMovie
from .base import KinoraTestCase, PASSWORD


def png_bytes(extra=0):
    buffer = io.BytesIO()
    Image.new('RGB', (4, 4), 'red').save(buffer, 'PNG')
    return buffer.getvalue() + b'\0' * extra


class SecurityTests(KinoraTestCase):
    def test_login_rate_limit(self):
        for _ in range(settings.LOGIN_RATE_LIMIT):
            self.client.post(reverse('login'), {'email': 'user@test.tj', 'password': 'wrong'})
        response = self.client.post(reverse('login'), {'email': 'user@test.tj', 'password': PASSWORD})
        self.assertEqual(response.status_code, 429)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_csrf_enforced(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        self.assertEqual(client.post(reverse('favorites:toggle_movie', args=[self.movie.pk])).status_code, 403)
        self.assertEqual(client.post(reverse('login'), {'email': 'user@test.tj', 'password': PASSWORD}).status_code, 403)
        self.assertFalse(FavoriteMovie.objects.exists())
        client.get(reverse('movies:detail', args=[self.movie.slug]))
        token = client.cookies['csrftoken'].value
        response = client.post(reverse('favorites:toggle_movie', args=[self.movie.pk]), HTTP_X_CSRFTOKEN=token, HTTP_X_REQUESTED_WITH='fetch')
        self.assertEqual(response.json(), {'active': True})

    def test_search_query_escaped(self):
        response = self.client.get(reverse('core:search'), {'q': '"><script>alert(1)</script>'})
        self.assertNotIn('<script>alert(1)</script>', response.content.decode())

    def test_go_open_redirect_blocked(self):
        self.login()
        self.show_exact.tickets_url = 'https://evil.example.com/kayhon.tj'
        self.show_exact.save()
        response = self.client.get(reverse('core:go', args=[self.show_exact.pk]))
        self.assertEqual(response['Location'], reverse('cinemas:detail', args=[self.cinema.slug]))
        self.show_exact.tickets_url = 'javascript:alert(1)//kayhon.tj'
        self.show_exact.save()
        response = self.client.get(reverse('core:go', args=[self.show_exact.pk]))
        self.assertEqual(response['Location'], reverse('cinemas:detail', args=[self.cinema.slug]))

    def avatar_errors(self, upload):
        self.login()
        data = {'first_name': 'Али', 'email': 'user@test.tj', 'language': 'ru', 'theme': 'dark', 'avatar': upload}
        response = self.client.post(reverse('profile_edit'), data)
        self.assertEqual(response.status_code, 200)
        return response.context['profile_form'].errors

    def test_avatar_must_be_image(self):
        self.assertIn('avatar', self.avatar_errors(SimpleUploadedFile('a.png', b'<?php echo 1; ?>', 'image/png')))

    def test_avatar_size_limit(self):
        self.assertIn('avatar', self.avatar_errors(SimpleUploadedFile('a.png', png_bytes(3 * 1024 * 1024), 'image/png')))

    def test_security_headers(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response['X-Frame-Options'], 'DENY')
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(response['Referrer-Policy'], 'same-origin')
