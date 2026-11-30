"""Shared helpers for the CyclePrep tests."""
from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone

from accounts.models import Profile
from cycles.models import CycleLog

PASSWORD = 'Test-pass-2026!'


def days_ago(days):
    return timezone.localdate() - timedelta(days=days)


def make_user(username, role=Profile.Role.MEMBER, cycle_type=Profile.CycleType.REGULAR):
    """Create a user; the post_save signal creates the Profile."""
    user = User.objects.create_user(
        username=username,
        password=PASSWORD,
        email=f'{username}@example.com',
        first_name=username.title(),
    )
    user.profile.role = role
    user.profile.cycle_type = cycle_type
    user.profile.save()
    return user


def make_log(user, start, end=None, notes=''):
    return CycleLog.objects.create(user=user, start_date=start, end_date=end, notes=notes)
