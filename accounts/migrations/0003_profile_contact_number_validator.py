import django.core.validators
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0002_profile_last_reminder_for'),
    ]

    operations = [
        migrations.AlterField(
            model_name='profile',
            name='contact_number',
            field=models.CharField(
                blank=True,
                max_length=20,
                validators=[
                    django.core.validators.RegexValidator(
                        message='Enter a valid contact number, for example 09171234567 or +63 917 123 4567.',
                        regex='^\\+?[0-9][0-9 \\-]{6,18}$',
                    )
                ],
            ),
        ),
    ]
