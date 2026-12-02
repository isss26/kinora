import django.db.models.deletion
import django.db.models.manager
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('integrations', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Genre',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=60, verbose_name='название (en)')),
                ('name_ru', models.CharField(blank=True, max_length=60, verbose_name='название (ru)')),
                ('name_tg', models.CharField(blank=True, max_length=60, verbose_name='название (tg)')),
                ('slug', models.SlugField(unique=True)),
            ],
            options={
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Person',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150, unique=True, verbose_name='имя')),
                ('photo_url', models.URLField(blank=True, verbose_name='фото')),
            ],
            options={
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Movie',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title', models.CharField(max_length=200, verbose_name='название')),
                ('original_title', models.CharField(blank=True, max_length=200, verbose_name='оригинальное название')),
                ('slug', models.SlugField(blank=True, max_length=220, unique=True)),
                ('description', models.TextField(blank=True, verbose_name='описание')),
                ('poster_url', models.URLField(blank=True, max_length=500, verbose_name='постер')),
                ('backdrop_url', models.URLField(blank=True, max_length=500, verbose_name='фон')),
                ('trailer_url', models.URLField(blank=True, max_length=500, verbose_name='трейлер')),
                ('year', models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='год')),
                ('duration_min', models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='длительность, мин')),
                ('country', models.CharField(blank=True, max_length=100, verbose_name='страна')),
                ('age_rating', models.CharField(blank=True, max_length=10, verbose_name='возраст')),
                ('languages', models.CharField(blank=True, max_length=100, verbose_name='языки')),
                ('formats', models.CharField(blank=True, max_length=100, verbose_name='форматы')),
                ('is_animation', models.BooleanField(default=False, verbose_name='мультфильм')),
                ('release_date', models.DateField(blank=True, null=True, verbose_name='дата выхода')),
                ('status', models.CharField(choices=[('now', 'В прокате'), ('soon', 'Скоро'), ('archive', 'Архив')], default='now', max_length=10, verbose_name='статус')),
                ('external_rating', models.DecimalField(blank=True, decimal_places=1, max_digits=3, null=True, verbose_name='внешний рейтинг')),
                ('external_rating_source', models.CharField(blank=True, max_length=100, verbose_name='источник рейтинга')),
                ('source_url', models.URLField(blank=True, max_length=500, verbose_name='ссылка на источник')),
                ('search_text', models.TextField(blank=True, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('is_deleted', models.BooleanField(default=False, verbose_name='удалён')),
                ('genres', models.ManyToManyField(blank=True, related_name='movies', to='movies.genre', verbose_name='жанры')),
                ('source', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='movies', to='integrations.datasource')),
                ('cast', models.ManyToManyField(blank=True, related_name='acted', to='movies.person', verbose_name='в ролях')),
                ('directors', models.ManyToManyField(blank=True, related_name='directed', to='movies.person', verbose_name='режиссёры')),
            ],
            options={
                'ordering': ['-release_date', 'title'],
                'base_manager_name': 'all_objects',
                'indexes': [models.Index(fields=['status', 'is_deleted'], name='movies_movi_status_e1d3e6_idx')],
            },
            managers=[
                ('objects', django.db.models.manager.Manager()),
                ('all_objects', django.db.models.manager.Manager()),
            ],
        ),
    ]
