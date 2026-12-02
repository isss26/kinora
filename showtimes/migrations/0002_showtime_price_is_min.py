from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('showtimes', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='showtime',
            name='price_is_min',
            field=models.BooleanField(default=False, verbose_name='минимальная цена («от»)'),
        ),
    ]
