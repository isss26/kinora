import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='DataSource',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=150, unique=True)),
                ('kind', models.CharField(choices=[('official_site', 'Official site'), ('official_social', 'Official social'), ('ticketing', 'Ticketing'), ('public_db', 'Public database'), ('manual', 'Manual verified snapshot')], default='manual', max_length=20)),
                ('url', models.URLField(blank=True)),
                ('adapter', models.CharField(blank=True, help_text='python path, e.g. integrations.adapters.cinematica.Adapter', max_length=200)),
                ('is_active', models.BooleanField(default=True)),
                ('allowed_domains', models.TextField(blank=True, help_text='one domain per line or comma-separated')),
                ('last_success_at', models.DateTimeField(blank=True, null=True)),
                ('last_error', models.TextField(blank=True)),
            ],
            options={
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='SyncLog',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('command', models.CharField(max_length=50)),
                ('started_at', models.DateTimeField(auto_now_add=True)),
                ('finished_at', models.DateTimeField(blank=True, null=True)),
                ('status', models.CharField(choices=[('ok', 'OK'), ('partial', 'Partial'), ('error', 'Error')], default='ok', max_length=10)),
                ('created', models.PositiveIntegerField(default=0)),
                ('updated', models.PositiveIntegerField(default=0)),
                ('message', models.TextField(blank=True)),
                ('source', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='logs', to='integrations.datasource')),
            ],
            options={
                'ordering': ['-started_at'],
            },
        ),
    ]
