from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("scenarios", "0002_scenario_upload_fields"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="ScenarioPlayRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("participants", models.JSONField(blank=True, default=list)),
                ("status", models.CharField(choices=[("READY", "Ready"), ("COMPLETED", "Completed")], default="COMPLETED", max_length=20)),
                ("is_winner", models.BooleanField(default=False)),
                ("role", models.CharField(blank=True, max_length=50)),
                ("summary", models.TextField(blank=True)),
                ("my_rating", models.DecimalField(decimal_places=1, default=0.0, max_digits=3)),
                ("played_at", models.DateTimeField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("scenario", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="play_records", to="scenarios.scenario")),
                ("user", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="scenario_play_records", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["-played_at", "-created_at"],
            },
        ),
    ]
