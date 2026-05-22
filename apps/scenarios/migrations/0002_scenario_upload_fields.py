from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("scenarios", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="scenario",
            name="characters_data",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="scenario",
            name="created_by",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="created_scenarios", to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name="scenario",
            name="rooms_data",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="scenario",
            name="truths_data",
            field=models.JSONField(blank=True, default=list),
        ),
    ]
