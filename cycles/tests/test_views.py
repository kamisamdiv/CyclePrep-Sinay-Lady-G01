"""Tests for the core feature: cycle logging (create, read, update, delete).

Covers valid input, invalid input and business rules, login required,
role checks, and blocked access to another member's logs.

Run with: python manage.py test cycles
"""
from django.contrib.messages import get_messages
from django.test import TestCase
from django.urls import reverse

from accounts.models import Profile
from cycles.models import CycleLog, Symptom

from .helpers import PASSWORD, days_ago, make_log, make_user


class CycleTestCase(TestCase):
    def setUp(self):
        self.member = make_user('maria')
        self.other = make_user('bella')
        self.admin = make_user('admin1', role=Profile.Role.ADMIN)
        self.cramps, _ = Symptom.objects.get_or_create(name='Cramps')

    def login(self, user):
        self.client.login(username=user.username, password=PASSWORD)

    def post_create(self, **data):
        return self.client.post(reverse('cycle_create'), data)


class LoginRequiredTests(CycleTestCase):
    def test_list_requires_login(self):
        url = reverse('cycle_list')
        response = self.client.get(url)
        self.assertRedirects(response, f"{reverse('login')}?next={url}")

    def test_create_requires_login_and_saves_nothing(self):
        response = self.post_create(start_date=days_ago(3))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse('login')))
        self.assertEqual(CycleLog.objects.count(), 0)


class CreateLogTests(CycleTestCase):
    def setUp(self):
        super().setUp()
        self.login(self.member)

    def test_valid_log_is_saved_for_the_logged_in_member(self):
        response = self.post_create(
            start_date=days_ago(5),
            end_date=days_ago(1),
            symptoms=[self.cramps.pk],
            notes='Mild cramps',
        )
        self.assertRedirects(response, reverse('cycle_list'))
        log = CycleLog.objects.get()
        self.assertEqual(log.user, self.member)
        self.assertEqual(log.period_length, 5)
        self.assertEqual(list(log.symptoms.all()), [self.cramps])
        messages = [str(m) for m in get_messages(response.wsgi_request)]
        self.assertIn('Your period was logged.', messages)

    def test_ongoing_log_without_end_date_is_allowed(self):
        self.post_create(start_date=days_ago(2))
        self.assertTrue(CycleLog.objects.get().is_ongoing)

    def test_missing_start_date_is_rejected(self):
        response = self.post_create(start_date='')
        self.assertEqual(response.status_code, 200)
        self.assertFormError(response.context['form'], 'start_date', 'This field is required.')
        self.assertEqual(CycleLog.objects.count(), 0)

    def test_invalid_date_text_is_rejected(self):
        response = self.post_create(start_date='not-a-date')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors['start_date'])
        self.assertEqual(CycleLog.objects.count(), 0)

    def test_future_start_date_is_rejected(self):
        response = self.post_create(start_date=days_ago(-3))
        self.assertFormError(
            response.context['form'], 'start_date', 'The start date cannot be in the future.'
        )
        self.assertEqual(CycleLog.objects.count(), 0)

    def test_end_date_before_start_date_is_rejected(self):
        response = self.post_create(start_date=days_ago(3), end_date=days_ago(6))
        self.assertFormError(
            response.context['form'], 'end_date', 'The end date cannot be before the start date.'
        )
        self.assertEqual(CycleLog.objects.count(), 0)

    def test_period_longer_than_15_days_is_rejected(self):
        response = self.post_create(start_date=days_ago(20), end_date=days_ago(2))
        self.assertTrue(response.context['form'].errors['end_date'])
        self.assertEqual(CycleLog.objects.count(), 0)

    def test_overlapping_log_is_rejected(self):
        make_log(self.member, days_ago(10), days_ago(6))
        response = self.post_create(start_date=days_ago(8), end_date=days_ago(7))
        self.assertIn('overlap', response.context['form'].non_field_errors()[0])
        self.assertEqual(CycleLog.objects.count(), 1)

    def test_second_ongoing_period_is_rejected(self):
        make_log(self.member, days_ago(40))
        response = self.post_create(start_date=days_ago(2))
        self.assertIn('ongoing period', response.context['form'].non_field_errors()[0])
        self.assertEqual(CycleLog.objects.count(), 1)

    def test_other_members_logs_do_not_cause_overlap(self):
        make_log(self.other, days_ago(5), days_ago(1))
        response = self.post_create(start_date=days_ago(5), end_date=days_ago(1))
        self.assertRedirects(response, reverse('cycle_list'))
        self.assertEqual(CycleLog.objects.filter(user=self.member).count(), 1)

    def test_notes_longer_than_500_characters_are_rejected(self):
        response = self.post_create(start_date=days_ago(3), notes='x' * 501)
        self.assertTrue(response.context['form'].errors['notes'])
        self.assertEqual(CycleLog.objects.count(), 0)

    def test_unknown_symptom_id_is_rejected(self):
        response = self.post_create(start_date=days_ago(3), symptoms=[999999])
        self.assertTrue(response.context['form'].errors['symptoms'])
        self.assertEqual(CycleLog.objects.count(), 0)


class ReadUpdateDeleteTests(CycleTestCase):
    def setUp(self):
        super().setUp()
        self.own_log = make_log(self.member, days_ago(30), days_ago(26))
        self.others_log = make_log(self.other, days_ago(12), days_ago(8), notes='private')
        self.login(self.member)

    def test_list_shows_only_own_logs(self):
        response = self.client.get(reverse('cycle_list'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['logs'], [self.own_log])
        self.assertNotContains(response, 'private')

    def test_update_own_log(self):
        response = self.client.post(
            reverse('cycle_update', args=[self.own_log.pk]),
            {'start_date': days_ago(30), 'end_date': days_ago(25), 'notes': 'updated'},
        )
        self.assertRedirects(response, reverse('cycle_list'))
        self.own_log.refresh_from_db()
        self.assertEqual(self.own_log.end_date, days_ago(25))
        self.assertEqual(self.own_log.notes, 'updated')

    def test_cannot_open_another_members_log_for_editing(self):
        url = reverse('cycle_update', args=[self.others_log.pk])
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_cannot_change_another_members_log(self):
        url = reverse('cycle_update', args=[self.others_log.pk])
        response = self.client.post(url, {'start_date': days_ago(12), 'notes': 'hacked'})
        self.assertEqual(response.status_code, 404)
        self.others_log.refresh_from_db()
        self.assertEqual(self.others_log.notes, 'private')

    def test_cannot_delete_another_members_log(self):
        url = reverse('cycle_delete', args=[self.others_log.pk])
        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(CycleLog.objects.filter(pk=self.others_log.pk).exists())

    def test_unknown_log_id_returns_404_page(self):
        response = self.client.get(reverse('cycle_update', args=[999999]))
        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, '404.html')

    def test_delete_get_only_shows_confirmation(self):
        url = reverse('cycle_delete', args=[self.own_log.pk])
        response = self.client.get(url)
        self.assertTemplateUsed(response, 'cycles/cycle_confirm_delete.html')
        self.assertTrue(CycleLog.objects.filter(pk=self.own_log.pk).exists())

    def test_delete_post_removes_own_log(self):
        response = self.client.post(reverse('cycle_delete', args=[self.own_log.pk]))
        self.assertRedirects(response, reverse('cycle_list'))
        self.assertFalse(CycleLog.objects.filter(pk=self.own_log.pk).exists())

    def test_other_http_methods_are_refused(self):
        url = reverse('cycle_delete', args=[self.own_log.pk])
        self.assertEqual(self.client.put(url).status_code, 405)
        self.assertEqual(self.client.delete(url).status_code, 405)
        self.assertTrue(CycleLog.objects.filter(pk=self.own_log.pk).exists())


class RoleCheckTests(CycleTestCase):
    def test_admin_cannot_create_logs(self):
        self.login(self.admin)
        response = self.post_create(start_date=days_ago(2))
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)
        self.assertEqual(CycleLog.objects.count(), 0)

    def test_member_cannot_open_admin_log_list(self):
        self.login(self.member)
        response = self.client.get(reverse('cycle_admin_list'))
        self.assertRedirects(response, reverse('dashboard'), fetch_redirect_response=False)

    def test_admin_sees_all_logs_read_only(self):
        make_log(self.member, days_ago(10), days_ago(6))
        make_log(self.other, days_ago(40), days_ago(36))
        self.login(self.admin)
        response = self.client.get(reverse('cycle_admin_list'), {'q': 'maria'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([log.user for log in response.context['logs']], [self.member])
