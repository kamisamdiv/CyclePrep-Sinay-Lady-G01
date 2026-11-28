from django.conf import settings
from django.core.validators import MaxLengthValidator
from django.db import models
from django.db.models import F, Q

DEFAULT_SYMPTOMS = [
    'Cramps',
    'Headache',
    'Bloating',
    'Fatigue',
    'Back pain',
    'Mood changes',
    'Acne',
    'Breast tenderness',
]


class Symptom(models.Model):
    """A symptom a member can tag on a cycle log (e.g. Cramps, Headache)."""

    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class CycleLog(models.Model):
    """One logged period, owned by the member who created it."""

    # CASCADE: a member's logs are personal data, so they are removed
    # together with the account and never left without an owner.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='cycle_logs',
    )
    start_date = models.DateField()
    end_date = models.DateField(
        null=True,
        blank=True,
        help_text='Leave blank if your period is still ongoing.',
    )
    # Deleting a Symptom only removes its tag from logs, never the logs.
    symptoms = models.ManyToManyField(Symptom, blank=True, related_name='cycle_logs')
    notes = models.TextField(max_length=500, blank=True, validators=[MaxLengthValidator(500)])
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date']
        # Database-level copies of the form rules, so bad rows cannot be
        # saved even outside the form (Django admin, shell, scripts).
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__isnull=True) | Q(end_date__gte=F('start_date')),
                name='cyclelog_end_after_start',
                violation_error_message='The end date cannot be before the start date.',
            ),
            models.UniqueConstraint(
                fields=['user', 'start_date'],
                name='cyclelog_unique_start_per_user',
                violation_error_message='You already logged a period with this start date.',
            ),
            models.UniqueConstraint(
                fields=['user'],
                condition=Q(end_date__isnull=True),
                name='cyclelog_one_ongoing_per_user',
                violation_error_message='You can only have one ongoing period at a time.',
            ),
        ]
        indexes = [models.Index(fields=['user', '-start_date'], name='cyclelog_user_start_idx')]

    def __str__(self):
        end = self.end_date or 'ongoing'
        return f'{self.user.username}: {self.start_date} to {end}'

    @property
    def is_ongoing(self):
        return self.end_date is None

    @property
    def period_length(self):
        """Number of days the period lasted (start and end day included)."""
        if self.end_date is None:
            return None
        return (self.end_date - self.start_date).days + 1
