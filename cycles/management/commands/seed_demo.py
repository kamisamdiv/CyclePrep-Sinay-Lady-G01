"""Create one test account per role plus sample cycle logs for the demo.

Usage (run once on the deployed database, e.g. in the Render Shell):

    python manage.py seed_demo --password <test-password>

Running it again is safe: existing accounts get the password reset and
logs are only added to accounts that have none yet.
"""
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import Profile
from cycles.models import CycleLog, Symptom

# (days ago the period started, period length in days, symptoms, notes)
REGULAR_LOGS = [
    (104, 5, ['Cramps', 'Fatigue'], 'Heavy on day 2.'),
    (76, 5, ['Cramps', 'Bloating'], ''),
    (48, 4, ['Headache'], 'Exam week, bought extra pads.'),
    (20, 5, ['Cramps', 'Mood changes'], ''),
]
IRREGULAR_LOGS = [
    (130, 6, ['Back pain', 'Fatigue'], ''),
    (85, 5, ['Cramps'], 'Came later than expected.'),
    (38, 4, ['Acne', 'Bloating'], ''),
]


class Command(BaseCommand):
    help = 'Create the test accounts (admin, regular member, irregular member) and sample logs.'

    def add_arguments(self, parser):
        parser.add_argument('--password', required=True, help='Password for all test accounts.')

    @transaction.atomic
    def handle(self, *args, **options):
        password = options['password']
        today = timezone.localdate()

        admin = self._user('testadmin', 'testadmin@cycleprep.test', 'Test', 'Admin', password,
                           superuser=True)
        admin.profile.role = Profile.Role.ADMIN
        admin.profile.save()

        accounts = [
            ('testmember', 'testmember@cycleprep.test', 'Maria', 'Regular',
             Profile.CycleType.REGULAR, REGULAR_LOGS),
            ('testirregular', 'testirregular@cycleprep.test', 'Ana', 'Irregular',
             Profile.CycleType.IRREGULAR, IRREGULAR_LOGS),
        ]
        for username, email, first, last, cycle_type, logs in accounts:
            user = self._user(username, email, first, last, password)
            user.profile.role = Profile.Role.MEMBER
            user.profile.cycle_type = cycle_type
            user.profile.save()
            if user.cycle_logs.exists():
                self.stdout.write(f'{username}: already has logs, skipped')
                continue
            for days_ago, length, symptom_names, notes in logs:
                start = today - timedelta(days=days_ago)
                log = CycleLog.objects.create(
                    user=user,
                    start_date=start,
                    end_date=start + timedelta(days=length - 1),
                    notes=notes,
                )
                log.symptoms.set(Symptom.objects.filter(name__in=symptom_names))
            self.stdout.write(f'{username}: added {len(logs)} logs')

        self.stdout.write(self.style.SUCCESS(
            'Test accounts ready: testadmin, testmember, testirregular'
        ))

    def _user(self, username, email, first, last, password, superuser=False):
        user, created = User.objects.get_or_create(
            username=username,
            defaults={'email': email, 'first_name': first, 'last_name': last,
                      'is_staff': superuser, 'is_superuser': superuser},
        )
        user.set_password(password)
        user.save()
        self.stdout.write(f'{username}: {"created" if created else "password reset"}')
        return user
