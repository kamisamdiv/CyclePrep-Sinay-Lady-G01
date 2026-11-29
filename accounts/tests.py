"""Tests for the standard features: registration, login/logout,
role-based dashboards, and the user profile.

Run with: python manage.py test accounts
"""
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from cycles.tests.helpers import PASSWORD, make_user

from .models import Profile


class RegistrationTests(TestCase):
    def data(self, **overrides):
        data = {
            'username': 'newmember',
            'first_name': 'New',
            'last_name': 'Member',
            'email': 'New@Example.com',
            'cycle_type': 'irregular',
            'password1': PASSWORD,
            'password2': PASSWORD,
        }
        data.update(overrides)
        return data

    def test_valid_registration_creates_member(self):
        response = self.client.post(reverse('register'), self.data())
        self.assertRedirects(response, reverse('login'))
        user = User.objects.get(username='newmember')
        self.assertEqual(user.email, 'new@example.com')
        self.assertEqual(user.profile.role, Profile.Role.MEMBER)
        self.assertEqual(user.profile.cycle_type, Profile.CycleType.IRREGULAR)
        self.assertNotEqual(user.password, PASSWORD)  # stored hashed

    def test_duplicate_email_is_rejected(self):
        make_user('maria')
        response = self.client.post(reverse('register'), self.data(email='MARIA@example.com'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors['email'])
        self.assertFalse(User.objects.filter(username='newmember').exists())

    def test_mismatched_passwords_are_rejected(self):
        response = self.client.post(reverse('register'), self.data(password2='Different-2026!'))
        self.assertTrue(response.context['form'].errors['password2'])
        self.assertFalse(User.objects.filter(username='newmember').exists())


class LoginLogoutTests(TestCase):
    def setUp(self):
        self.member = make_user('maria')

    def test_valid_login_goes_to_dashboard(self):
        response = self.client.post(
            reverse('login'), {'username': 'maria', 'password': PASSWORD}
        )
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_wrong_password_is_rejected(self):
        response = self.client.post(reverse('login'), {'username': 'maria', 'password': 'wrong'})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].non_field_errors())
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_logout_ends_session(self):
        self.client.login(username='maria', password=PASSWORD)
        self.client.post(reverse('logout'))
        self.assertNotIn('_auth_user_id', self.client.session)


class DashboardTests(TestCase):
    def setUp(self):
        self.member = make_user('maria')
        self.admin = make_user('admin1', role=Profile.Role.ADMIN)

    def test_dashboard_requires_login(self):
        response = self.client.get(reverse('member_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login')))

    def test_each_role_goes_to_its_own_dashboard(self):
        self.client.login(username='maria', password=PASSWORD)
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('member_dashboard'))
        self.client.login(username='admin1', password=PASSWORD)
        self.assertRedirects(self.client.get(reverse('dashboard')), reverse('admin_dashboard'))

    def test_member_cannot_open_admin_dashboard(self):
        self.client.login(username='maria', password=PASSWORD)
        response = self.client.get(reverse('admin_dashboard'))
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)


class ProfileTests(TestCase):
    def setUp(self):
        self.member = make_user('maria')

    def data(self, **overrides):
        data = {
            'first_name': 'Maria',
            'last_name': 'Santos',
            'email': 'maria@example.com',
            'contact_number': '09171234567',
            'cycle_type': 'regular',
        }
        data.update(overrides)
        return data

    def test_profile_requires_login(self):
        response = self.client.get(reverse('profile_edit'))
        self.assertTrue(response.url.startswith(reverse('login')))

    def test_valid_profile_update(self):
        self.client.login(username='maria', password=PASSWORD)
        response = self.client.post(reverse('profile_edit'), self.data())
        self.assertRedirects(response, reverse('profile'))
        self.member.refresh_from_db()
        self.assertEqual(self.member.last_name, 'Santos')
        self.assertEqual(self.member.profile.contact_number, '09171234567')

    def test_invalid_contact_number_is_rejected(self):
        self.client.login(username='maria', password=PASSWORD)
        response = self.client.post(reverse('profile_edit'), self.data(contact_number='call me'))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['profile_form'].errors['contact_number'])
        self.member.profile.refresh_from_db()
        self.assertEqual(self.member.profile.contact_number, '')


class ErrorPageTests(TestCase):
    def test_unknown_url_shows_custom_404_page(self):
        response = self.client.get('/this-page-does-not-exist/')
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')
        self.assertContains(response, 'Page not found', status_code=404)
