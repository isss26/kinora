import re
from urllib.parse import quote
from django.core import mail
from django.urls import reverse
from accounts.models import User
from .base import KinoraTestCase, PASSWORD


class AuthFlowTests(KinoraTestCase):
    def test_register_creates_user_and_logs_in(self):
        response = self.client.post(reverse('register'), {'name': 'Нигина', 'email': 'Nigina@Test.tj',
                                                          'password1': PASSWORD, 'password2': PASSWORD})
        self.assertRedirects(response, reverse('verify_email'))
        code = re.search(r'\b(\d{6})\b', mail.outbox[-1].body).group(1)
        response = self.client.post(reverse('verify_email'), {'code': code})
        self.assertRedirects(response, reverse('home'))
        user = User.objects.get(email='nigina@test.tj')
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)

    def test_login_logout(self):
        response = self.client.post(reverse('login'), {'email': 'USER@test.tj', 'password': PASSWORD})
        self.assertRedirects(response, reverse('home'))
        self.assertIn('_auth_user_id', self.client.session)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.client.post(reverse('logout'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_password_reset_full_flow(self):
        response = self.client.post(reverse('password_reset'), {'email': 'user@test.tj'})
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)
        link = re.search(r'/accounts/reset/[^/]+/[^/\s]+/', mail.outbox[0].body).group()
        response = self.client.get(link, follow=True)
        self.assertTrue(response.context['validlink'])
        response = self.client.post(response.redirect_chain[-1][0], {'new_password1': 'New-Kino-2026!', 'new_password2': 'New-Kino-2026!'})
        self.assertRedirects(response, reverse('password_reset_complete'))
        self.assertTrue(self.client.login(username='user@test.tj', password='New-Kino-2026!'))

    def test_password_reset_unknown_email_sends_nothing(self):
        self.client.post(reverse('password_reset'), {'email': 'nobody@test.tj'})
        self.assertEqual(len(mail.outbox), 0)


class NextRedirectTests(KinoraTestCase):
    def protected_urls(self):
        return [
            reverse('movies:detail', args=[self.movie.slug]),
            reverse('movies:trailer', args=[self.movie.slug]),
            reverse('showtimes:list') + '?cinema=' + self.cinema.slug,
            reverse('tours:tour', args=[self.cinema.slug]),
            reverse('tours:hall', args=[self.cinema.slug, self.hall.pk]),
            reverse('cinemas:hall', args=[self.cinema.slug, self.hall.pk]),
            reverse('core:go', args=[self.show_min.pk]),
        ]

    def test_guest_redirected_to_login_with_next(self):
        for url in self.protected_urls():
            response = self.client.get(url)
            self.assertEqual(response.status_code, 302, url)
            self.assertEqual(response['Location'], reverse('login') + '?next=' + quote(url, safe='/'), url)

    def test_favorite_toggle_guest_redirect(self):
        url = reverse('favorites:toggle_movie', args=[self.movie.pk])
        response = self.client.post(url)
        self.assertTrue(response['Location'].startswith(reverse('login') + '?next='))

    def test_login_returns_to_original_page(self):
        for url in self.protected_urls()[:-1]:
            login_url = self.client.get(url)['Location']
            page = self.client.get(login_url)
            self.assertContains(page, 'name="next" value="%s"' % url.replace('&', '&amp;'))
            response = self.client.post(login_url, {'email': 'user@test.tj', 'password': PASSWORD, 'next': page.context['next']})
            self.assertRedirects(response, url, fetch_redirect_response=False)
            self.assertEqual(self.client.get(url).status_code, 200, url)
            self.client.logout()

    def test_register_returns_to_original_page(self):
        url = reverse('movies:detail', args=[self.movie.slug])
        register_url = reverse('register') + '?next=' + quote(url)
        page = self.client.get(register_url)
        self.assertEqual(page.context['next'], url)
        response = self.client.post(register_url, {'name': 'Х', 'email': 'new@test.tj', 'password1': PASSWORD,
                                                   'password2': PASSWORD, 'next': url})
        self.assertRedirects(response, reverse('verify_email'))
        code = re.search(r'\b(\d{6})\b', mail.outbox[-1].body).group(1)
        self.assertRedirects(self.client.post(reverse('verify_email'), {'code': code}), url)

    def test_open_redirect_blocked_on_next(self):
        for evil in ['https://evil.com/', '//evil.com/', 'http://evil.com/x', 'javascript:alert(1)']:
            response = self.client.post(reverse('login'), {'email': 'user@test.tj', 'password': PASSWORD, 'next': evil})
            self.assertEqual(response['Location'], reverse('home'), evil)
            self.client.logout()
        self.login()
        response = self.client.post(reverse('favorites:toggle_movie', args=[self.movie.pk]), {'next': 'https://evil.com/'})
        self.assertEqual(response['Location'], reverse('favorites:list'))
        response = self.client.post(reverse('core:set_theme'), {'theme': 'light', 'next': '//evil.com'})
        self.assertEqual(response['Location'], reverse('home'))
