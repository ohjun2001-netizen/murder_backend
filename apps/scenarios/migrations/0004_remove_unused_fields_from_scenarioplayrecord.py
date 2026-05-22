from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("scenarios", "0003_scenarioplayrecord"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="scenarioplayrecord",
            name="is_winner",
        ),
        migrations.RemoveField(
            model_name="scenarioplayrecord",
            name="my_rating",
        ),
        migrations.RemoveField(
            model_name="scenarioplayrecord",
            name="role",
        ),
        migrations.RemoveField(
            model_name="scenarioplayrecord",
            name="status",
        ),
    ]
