from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [
        ('core', '0008_backfill_profiles'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='MoodCheckIn',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateField()),
                ('period', models.CharField(choices=[('AM', 'Morning'), ('PM', 'Evening')], max_length=2)),
                ('feeling', models.CharField(choices=[('calm', 'Calm'), ('energized', 'Energized'), ('curious', 'Curious'), ('tired', 'A little tired'), ('social', 'Ready to socialize')], max_length=20)),
                ('experience', models.CharField(choices=[('focus', 'Get some focused work done'), ('unwind', 'Take it easy'), ('food', 'Find something good to eat'), ('social', 'Catch up with friends'), ('explore', 'Explore somewhere new')], max_length=20)),
                ('max_price', models.PositiveIntegerField(default=500)),
                ('preferences', models.JSONField(blank=True, default=list)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('suggested_spots', models.ManyToManyField(blank=True, related_name='recommendation_checkins', to='core.spot')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='mood_checkins', to=settings.AUTH_USER_MODEL)),
            ],
            options={'ordering': ['-date', '-created_at']},
        ),
        migrations.AddConstraint(
            model_name='moodcheckin',
            constraint=models.UniqueConstraint(fields=('user', 'date', 'period'), name='one_checkin_per_user_period_day'),
        ),
    ]
