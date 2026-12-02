import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('cinemas', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='VirtualTour',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('accuracy', models.CharField(choices=[('verified', 'Verified'), ('reconstructed', 'Reconstructed'), ('illustrative', 'Illustrative')], default='illustrative', max_length=15, verbose_name='точность')),
                ('model_url', models.CharField(blank=True, max_length=500, verbose_name='GLB-модель')),
                ('scene', models.JSONField(blank=True, default=dict, verbose_name='сцена')),
                ('notes', models.TextField(blank=True, verbose_name='заметки')),
                ('sources', models.TextField(blank=True, verbose_name='источники')),
                ('cinema', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='tour', to='cinemas.cinema')),
            ],
        ),
        migrations.CreateModel(
            name='VirtualTourPoint',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, verbose_name='название')),
                ('kind', models.CharField(choices=[('entrance', 'Вход'), ('lobby', 'Холл'), ('tickets', 'Кассы'), ('waiting', 'Зона ожидания'), ('corridor', 'Коридор'), ('stairs', 'Лестница'), ('hall_entry', 'Вход в зал')], default='lobby', max_length=12, verbose_name='тип')),
                ('x', models.FloatField(default=0)),
                ('y', models.FloatField(default=0)),
                ('z', models.FloatField(default=0)),
                ('floor', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='tour_points', to='cinemas.cinemafloor')),
                ('hall', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='tour_points', to='cinemas.cinemahall')),
                ('tour', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='points', to='virtual_tours.virtualtour')),
            ],
            options={
                'ordering': ['tour', 'id'],
            },
        ),
    ]
