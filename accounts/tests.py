from django.core import mail
from django.test import TestCase
from django.urls import reverse
from core.tests import make_user, PASSWORD
import re
from datetime import timedelta
from django.utils import timezone
from .models import User, EmailCode


def email_code(index=-1):
    return re.search(r'\b(\d{6})\b', mail.outbox[index].body).group(1)


class AuthTests(TestCase):
    def test_register_sends_code_then_logs_in(self):
        response = self.client.post(reverse('register'), {
            'name': 'Али', 'email': 'Ali@Test.tj', 'password1': PASSWORD, 'password2': PASSWORD, 'next': '/movies/'})
        self.assertRedirects(response, reverse('verify_email'))
        user = User.objects.get()
        self.assertFalse(user.is_active)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(mail.outbox[0].to, ['ali@test.tj'])
        response = self.client.post(reverse('verify_email'), {'code': email_code()})
        self.assertRedirects(response, '/movies/')
        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertEqual(user.username, 'ali@test.tj')
        self.assertEqual(user.first_name, 'Али')
        self.assertTrue(hasattr(user, 'profile'))
        self.assertTrue(hasattr(user, 'notification_settings'))
        self.assertEqual(int(self.client.session['_auth_user_id']), user.pk)
        self.assertFalse(EmailCode.objects.exists())

    def test_register_validation(self):
        make_user('a@test.tj')
        response = self.client.post(reverse('register'), {'name': 'X', 'email': 'a@test.tj', 'password1': '123', 'password2': '124'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('email', response.context['form'].errors)
        self.assertIn('password2', response.context['form'].errors)
        response = self.client.post(reverse('register'), {'name': 'X', 'email': 'b@test.tj', 'password1': '12345678', 'password2': '12345678'})
        self.assertIn('password1', response.context['form'].errors)

    def test_login_by_email_remember(self):
        make_user()
        response = self.client.post(reverse('login'), {'email': 'USER@test.tj', 'password': PASSWORD, 'remember_me': 'on'})
        self.assertRedirects(response, reverse('home'), fetch_redirect_response=False)
        self.assertFalse(self.client.session.get_expire_at_browser_close())

    def test_login_without_remember_expires_on_close(self):
        make_user()
        self.client.post(reverse('login'), {'email': 'user@test.tj', 'password': PASSWORD})
        self.assertTrue(self.client.session.get_expire_at_browser_close())

    def test_login_wrong_password(self):
        make_user()
        response = self.client.post(reverse('login'), {'email': 'user@test.tj', 'password': 'nope'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['error'])

    def test_next_redirect_and_open_redirect_blocked(self):
        make_user()
        response = self.client.post(reverse('login') + '?next=/cinemas/', {'email': 'user@test.tj', 'password': PASSWORD})
        self.assertEqual(response['Location'], '/cinemas/')
        self.client.logout()
        response = self.client.post(reverse('login'), {'email': 'user@test.tj', 'password': PASSWORD, 'next': 'https://evil.com/'})
        self.assertEqual(response['Location'], reverse('home'))

    def test_logout_post_only(self):
        user = make_user()
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('logout')).status_code, 405)
        self.client.post(reverse('logout'))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_password_reset_sends_email(self):
        make_user()
        response = self.client.post(reverse('password_reset'), {'email': 'user@test.tj'})
        self.assertRedirects(response, reverse('password_reset_done'))
        self.assertEqual(len(mail.outbox), 1)

    def test_profile_pages(self):
        user = make_user()
        self.assertEqual(self.client.get(reverse('profile')).status_code, 302)
        self.client.force_login(user)
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 200)
        for key in ['favorite_movies', 'watchlist', 'history', 'booking_redirects', 'recommended', 'notifications']:
            self.assertIn(key, response.context)
        response = self.client.post(reverse('profile_edit'), {'first_name': 'Новое', 'email': 'new@test.tj', 'language': 'tg', 'theme': 'light'})
        self.assertRedirects(response, reverse('profile'), fetch_redirect_response=False)
        user.refresh_from_db()
        self.assertEqual((user.email, user.username, user.profile.theme), ('new@test.tj', 'new@test.tj', 'light'))

    def test_change_password(self):
        user = make_user()
        self.client.force_login(user)
        response = self.client.post(reverse('change_password'), {
            'old_password': PASSWORD, 'new_password1': 'Another-Pass-77', 'new_password2': 'Another-Pass-77'})
        self.assertRedirects(response, reverse('profile'), fetch_redirect_response=False)
        user.refresh_from_db()
        self.assertTrue(user.check_password('Another-Pass-77'))


class EmailCodeTests(TestCase):
    def setUp(self):
        self.client.post(reverse('register'), {'name': 'Зарина', 'email': 'zarina@test.tj', 'password1': PASSWORD, 'password2': PASSWORD})
        self.user = User.objects.get(email='zarina@test.tj')
        self.code = email_code()

    def wrong(self):
        return '000000' if self.code != '000000' else '111111'

    def test_code_is_six_digits_and_stored_hashed(self):
        self.assertRegex(self.code, r'^\d{6}$')
        self.assertNotEqual(EmailCode.objects.get().code_hash, self.code)

    def test_wrong_code_counts_attempts_and_blocks_after_limit(self):
        for _ in range(EmailCode.MAX_ATTEMPTS):
            response = self.client.post(reverse('verify_email'), {'code': self.wrong()})
            self.assertEqual(response.status_code, 200)
        response = self.client.post(reverse('verify_email'), {'code': self.code})
        self.assertIn('code', response.context['form'].errors)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_active)

    def test_expired_code_rejected(self):
        EmailCode.objects.update(created_at=timezone.now() - timedelta(minutes=EmailCode.LIFETIME_MINUTES + 1))
        response = self.client.post(reverse('verify_email'), {'code': self.code})
        self.assertIn('code', response.context['form'].errors)
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_resend_waits_a_minute_then_sends_new_code(self):
        self.client.post(reverse('resend_code'))
        self.assertEqual(len(mail.outbox), 1)
        EmailCode.objects.update(created_at=timezone.now() - timedelta(seconds=EmailCode.RESEND_SECONDS + 1))
        self.client.post(reverse('resend_code'))
        self.assertEqual(len(mail.outbox), 2)
        response = self.client.post(reverse('verify_email'), {'code': email_code()})
        self.assertRedirects(response, reverse('home'))

    def test_unverified_user_cannot_log_in_and_gets_new_code(self):
        self.client.logout()
        response = self.client.post(reverse('login'), {'email': 'zarina@test.tj', 'password': PASSWORD})
        self.assertRedirects(response, reverse('verify_email'))
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertEqual(len(mail.outbox), 2)

    def test_verify_page_without_registration_redirects(self):
        self.client.logout()
        self.assertRedirects(self.client.get(reverse('verify_email')), reverse('register'))

    def test_unverified_email_can_register_again(self):
        self.client.logout()
        response = self.client.post(reverse('register'), {'name': 'Зарина', 'email': 'zarina@test.tj', 'password1': PASSWORD, 'password2': PASSWORD})
        self.assertRedirects(response, reverse('verify_email'))
        self.assertEqual(User.objects.filter(email='zarina@test.tj').count(), 1)
