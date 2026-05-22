from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("scenarios", "0004_remove_unused_fields_from_scenarioplayrecord"),
    ]

    operations = [
        migrations.AddField(
            model_name="scenarioplayrecord",
            name="my_rating",
            field=models.DecimalField(
                decimal_places=1,
                default=0.0,
                max_digits=2,
                validators=[MinValueValidator(0.0), MaxValueValidator(5.0)],
            ),
        ),
    ]
