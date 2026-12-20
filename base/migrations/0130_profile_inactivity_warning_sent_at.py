from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("base", "0129_world_newbie_ratio"),
    ]

    operations = [
        migrations.AddField(
            model_name="profile",
            name="inactivity_warning_sent_at",
            field=models.DateTimeField(blank=True, default=None, null=True),
        ),
    ]
