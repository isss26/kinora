import re
from urllib.parse import urlparse
from django.utils.http import url_has_allowed_host_and_scheme


def safe_next(request, default='home'):
    url = request.POST.get('next') or request.GET.get('next') or ''
    if url and url_has_allowed_host_and_scheme(url, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        return url
    return default


def host_of(url):
    try:
        return (urlparse(url).hostname or '').lower()
    except ValueError:
        return ''


def split_domains(text):
    return [d.strip().lower().lstrip('.') for d in re.split(r'[\s,;]+', text or '') if d.strip()]


def is_allowed_url(url, domains):
    if not url or urlparse(url).scheme not in ('http', 'https'):
        return False
    host = host_of(url)
    if host.startswith('www.'):
        host = host[4:]
    for domain in domains:
        domain = domain[4:] if domain.startswith('www.') else domain
        if domain and (host == domain or host.endswith('.' + domain)):
            return True
    return False


def allowed_domains_for(cinema, showtime=None):
    from integrations.models import DataSource
    domains = [host_of(cinema.website), host_of(cinema.tickets_url)]
    for source in DataSource.objects.filter(is_active=True).exclude(allowed_domains=''):
        domains += split_domains(source.allowed_domains)
    return [d for d in domains if d]


def clean_seat(value):
    return re.sub(r'[^\w\s\-]', '', value or '')[:20].strip()
