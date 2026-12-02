import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('integrations', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Cinema',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150, verbose_name='название')),
                ('slug', models.SlugField(blank=True, max_length=170, unique=True)),
                ('logo_url', models.URLField(blank=True, max_length=500, verbose_name='логотип')),
                ('address', models.CharField(blank=True, max_length=255, verbose_name='адрес')),
                ('latitude', models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
                ('longitude', models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
                ('phone', models.CharField(blank=True, max_length=100, verbose_name='телефон')),
                ('email', models.EmailField(blank=True, max_length=254)),
                ('website', models.URLField(blank=True, max_length=500, verbose_name='сайт')),
                ('tickets_url', models.URLField(blank=True, max_length=500, verbose_name='покупка билетов')),
                ('instagram', models.URLField(blank=True, max_length=500)),
                ('description', models.TextField(blank=True, verbose_name='описание')),
                ('floors_count', models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='этажей')),
                ('halls_count', models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='залов')),
                ('formats', models.CharField(blank=True, max_length=100, verbose_name='форматы')),
                ('is_active', models.BooleanField(default=True, verbose_name='работает')),
                ('source_url', models.URLField(blank=True, max_length=500, verbose_name='ссылка на источник')),
                ('verified_at', models.DateTimeField(blank=True, null=True, verbose_name='проверено')),
                ('search_text', models.TextField(blank=True, editable=False)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('source', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='cinemas', to='integrations.datasource')),
            ],
            options={
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='CinemaFloor',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('number', models.SmallIntegerField(verbose_name='номер')),
                ('name', models.CharField(blank=True, max_length=100, verbose_name='название')),
                ('cinema', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='floors', to='cinemas.cinema')),
            ],
            options={
                'ordering': ['cinema', 'number'],
            },
        ),
        migrations.CreateModel(
            name='CinemaHall',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, verbose_name='название')),
                ('rows', models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='рядов')),
                ('seats_per_row', models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='мест в ряду')),
                ('capacity', models.PositiveSmallIntegerField(blank=True, null=True, verbose_name='вместимость')),
                ('formats', models.CharField(blank=True, max_length=100, verbose_name='форматы')),
                ('is_vip', models.BooleanField(default=False, verbose_name='VIP')),
                ('layout', models.JSONField(blank=True, default=dict, verbose_name='схема')),
                ('layout_verified', models.BooleanField(default=False, verbose_name='схема подтверждена')),
                ('cinema', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='halls', to='cinemas.cinema')),
                ('floor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='halls', to='cinemas.cinemafloor')),
            ],
            options={
                'ordering': ['cinema', 'name'],
            },
        ),
        migrations.CreateModel(
            name='CinemaPhoto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('image_url', models.URLField(max_length=500, verbose_name='фото')),
                ('kind', models.CharField(choices=[('exterior', 'Снаружи'), ('interior', 'Внутри'), ('hall', 'Зал'), ('plan', 'План')], default='exterior', max_length=10, verbose_name='тип')),
                ('caption', models.CharField(blank=True, max_length=200, verbose_name='подпись')),
                ('source_url', models.URLField(blank=True, max_length=500, verbose_name='источник')),
                ('cinema', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='photos', to='cinemas.cinema')),
            ],
            options={
                'ordering': ['cinema', 'kind', 'id'],
            },
        ),
        migrations.CreateModel(
            name='Seat',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('row', models.PositiveSmallIntegerField(verbose_name='ряд')),
                ('number', models.PositiveSmallIntegerField(verbose_name='место')),
                ('category', models.CharField(choices=[('standard', 'Стандарт'), ('vip', 'VIP'), ('love', 'Диван для двоих'), ('accessible', 'Для маломобильных')], default='standard', max_length=12, verbose_name='категория')),
                ('price', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True, verbose_name='цена, TJS')),
                ('hall', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='seats', to='cinemas.cinemahall')),
            ],
            options={
                'ordering': ['hall', 'row', 'number'],
            },
        ),
        migrations.AddConstraint(
            model_name='cinemafloor',
            constraint=models.UniqueConstraint(fields=('cinema', 'number'), name='unique_cinema_floor'),
        ),
        migrations.AddConstraint(
            model_name='cinemahall',
            constraint=models.UniqueConstraint(fields=('cinema', 'name'), name='unique_cinema_hall'),
        ),
        migrations.AddConstraint(
            model_name='seat',
            constraint=models.UniqueConstraint(fields=('hall', 'row', 'number'), name='unique_hall_seat'),
        ),
    ]
