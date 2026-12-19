from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("base", "0131_profile_language"),
    ]

    operations = [
        migrations.AlterField(
            model_name="stats",
            name="owner_name",
            field=models.CharField(db_index=True, max_length=300),
        ),
    ]
