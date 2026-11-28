import django.core.validators
import django.db.models.expressions
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('cycles', '0001_initial'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AlterField(
            model_name='cyclelog',
            name='notes',
            field=models.TextField(
                blank=True,
                max_length=500,
                validators=[django.core.validators.MaxLengthValidator(500)],
            ),
        ),
        migrations.AddIndex(
            model_name='cyclelog',
            index=models.Index(fields=['user', '-start_date'], name='cyclelog_user_start_idx'),
        ),
        migrations.AddConstraint(
            model_name='cyclelog',
            constraint=models.CheckConstraint(
                condition=models.Q(
                    ('end_date__isnull', True),
                    ('end_date__gte', django.db.models.expressions.F('start_date')),
                    _connector='OR',
                ),
                name='cyclelog_end_after_start',
                violation_error_message='The end date cannot be before the start date.',
            ),
        ),
        migrations.AddConstraint(
            model_name='cyclelog',
            constraint=models.UniqueConstraint(
                fields=('user', 'start_date'),
                name='cyclelog_unique_start_per_user',
                violation_error_message='You already logged a period with this start date.',
            ),
        ),
        migrations.AddConstraint(
            model_name='cyclelog',
            constraint=models.UniqueConstraint(
                condition=models.Q(('end_date__isnull', True)),
                fields=('user',),
                name='cyclelog_one_ongoing_per_user',
                violation_error_message='You can only have one ongoing period at a time.',
            ),
        ),
    ]
