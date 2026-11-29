"""The database refuses bad cycle logs even when the form is skipped."""
from django.db import IntegrityError, transaction
from django.test import TestCase

from .helpers import days_ago, make_log, make_user


class CycleLogConstraintTests(TestCase):
    def setUp(self):
        self.member = make_user('maria')

    def test_end_date_before_start_date_is_refused(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_log(self.member, days_ago(3), days_ago(6))

    def test_same_start_date_twice_is_refused(self):
        make_log(self.member, days_ago(10), days_ago(6))
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_log(self.member, days_ago(10), days_ago(8))

    def test_two_ongoing_periods_are_refused(self):
        make_log(self.member, days_ago(40))
        with self.assertRaises(IntegrityError), transaction.atomic():
            make_log(self.member, days_ago(2))

    def test_deleting_a_member_deletes_their_logs(self):
        make_log(self.member, days_ago(10), days_ago(6))
        self.member.delete()
        from cycles.models import CycleLog

        self.assertEqual(CycleLog.objects.count(), 0)
