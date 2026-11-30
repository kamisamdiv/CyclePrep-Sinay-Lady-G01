"""Email reminders (PD2 issue ISS-01)."""
from io import StringIO

from django.core import mail
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone

from accounts.models import Profile
from cycles.reminders import send_due_reminders

from .helpers import days_ago, make_log, make_user


class ReminderTests(TestCase):
    def setUp(self):
        # One log that started 20 days ago: the 22-28 day window is close
        self.due = make_user('maria')
        make_log(self.due, days_ago(20), days_ago(16))

    def test_member_in_reminder_window_gets_one_email(self):
        sent = send_due_reminders(timezone.localdate())
        self.assertEqual(sent, 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].to, ['maria@example.com'])
        self.due.profile.refresh_from_db()
        self.assertIsNotNone(self.due.profile.last_reminder_for)

    def test_reminder_is_not_sent_twice(self):
        send_due_reminders(timezone.localdate())
        self.assertEqual(send_due_reminders(timezone.localdate()), 0)
        self.assertEqual(len(mail.outbox), 1)

    def test_member_not_due_and_admin_get_no_email(self):
        recent = make_user('bella')
        make_log(recent, days_ago(3), days_ago(1))
        admin = make_user('admin1', role=Profile.Role.ADMIN)
        make_log(admin, days_ago(20), days_ago(16))
        send_due_reminders(timezone.localdate())
        self.assertEqual([m.to for m in mail.outbox], [['maria@example.com']])

    def test_management_command(self):
        out = StringIO()
        call_command('send_reminders', stdout=out)
        self.assertIn('Sent 1 reminder', out.getvalue())
