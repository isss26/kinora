import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='NotificationSettings',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('new_movie', models.BooleanField(default=True, verbose_name='Новые фильмы')),
                ('premiere', models.BooleanField(default=True, verbose_name='Премьеры')),
                ('new_showtime', models.BooleanField(default=True, verbose_name='Новые сеансы')),
                ('watchlist_start', models.BooleanField(default=True, verbose_name='Фильмы из «Хочу посмотреть»')),
                ('price_change', models.BooleanField(default=True, verbose_name='Изменение цен')),
                ('genre', models.BooleanField(default=True, verbose_name='Новинки любимых жанров')),
                ('email_enabled', models.BooleanField(default=False, verbose_name='Дублировать на email')),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='notification_settings', to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('category', models.CharField(choices=[('new_movie', 'Новый фильм'), ('premiere', 'Премьера'), ('new_showtime', 'Новый сеанс'), ('watchlist_start', 'Фильм из «Хочу посмотреть» в прокате'), ('price_change', 'Изменение цены'), ('genre', 'Новинка любимого жанра')], max_length=20, verbose_name='категория')),
                ('title', models.CharField(max_length=200, verbose_name='заголовок')),
                ('text', models.TextField(blank=True, verbose_name='текст')),
                ('url', models.CharField(blank=True, max_length=500)),
                ('is_read', models.BooleanField(default=False, verbose_name='прочитано')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['-created_at'],
                'indexes': [models.Index(fields=['user', 'is_read'], name='notificatio_user_id_427e4b_idx')],
            },
        ),
    ]
