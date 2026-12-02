import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('cinemas', '0001_initial'),
        ('integrations', '0001_initial'),
        ('movies', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Showtime',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('starts_at', models.DateTimeField(verbose_name='начало')),
                ('format', models.CharField(blank=True, max_length=20, verbose_name='формат')),
                ('language', models.CharField(blank=True, max_length=30, verbose_name='язык')),
                ('price', models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True, verbose_name='цена, TJS')),
                ('price_verified', models.BooleanField(default=False, verbose_name='цена подтверждена')),
                ('tickets_url', models.URLField(blank=True, max_length=500, verbose_name='покупка билета')),
                ('external_id', models.CharField(blank=True, max_length=100)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('cinema', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='showtimes', to='cinemas.cinema')),
                ('hall', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='showtimes', to='cinemas.cinemahall')),
                ('movie', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='showtimes', to='movies.movie')),
                ('source', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='showtimes', to='integrations.datasource')),
            ],
            options={
                'ordering': ['starts_at'],
                'indexes': [models.Index(fields=['starts_at'], name='showtimes_s_starts__64fcb4_idx')],
                'constraints': [models.UniqueConstraint(fields=('cinema', 'movie', 'starts_at', 'hall'), name='unique_showtime')],
            },
        ),
    ]
