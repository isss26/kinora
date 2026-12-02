from django.db import models


class DataSource(models.Model):
    KIND_CHOICES = (
        ('official_site', 'Official site'),
        ('official_social', 'Official social'),
        ('ticketing', 'Ticketing'),
        ('public_db', 'Public database'),
        ('manual', 'Manual verified snapshot'),
    )
    name = models.CharField(max_length=150, unique=True)
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default='manual')
    url = models.URLField(blank=True)
    adapter = models.CharField(max_length=200, blank=True, help_text='python path, e.g. integrations.adapters.cinematica.Adapter')
    is_active = models.BooleanField(default=True)
    allowed_domains = models.TextField(blank=True, help_text='one domain per line or comma-separated')
    last_success_at = models.DateTimeField(null=True, blank=True)
    last_error = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def domains(self):
        return [d.strip().lower() for d in self.allowed_domains.replace(',', '\n').splitlines() if d.strip()]


class SyncLog(models.Model):
    STATUS_CHOICES = (('ok', 'OK'), ('partial', 'Partial'), ('error', 'Error'))
    source = models.ForeignKey(DataSource, on_delete=models.SET_NULL, null=True, blank=True, related_name='logs')
    command = models.CharField(max_length=50)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ok')
    created = models.PositiveIntegerField(default=0)
    updated = models.PositiveIntegerField(default=0)
    message = models.TextField(blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.command} -- {self.status} -- {self.started_at:%Y-%m-%d %H:%M}'
