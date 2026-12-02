import logging
from datetime import timedelta
from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from .models import Notification, NotificationSettings

logger = logging.getLogger(__name__)


def send_email(title, text, url, email):
    try:
        send_mail(f'KINORA: {title}', f'{text}\n\n{url}', None, [email])
    except Exception as error:
        logger.warning('Email notification failed: %s', error)


def notify(users, category, title, text='', url=''):
    day_ago = timezone.now() - timedelta(days=1)
    users = users.filter(**{f'notification_settings__{category}': True}).distinct()
    already = set(Notification.objects.filter(user__in=users, category=category, url=url, created_at__gte=day_ago).values_list('user_id', flat=True))
    new, emails = [], []
    for user in users.select_related('notification_settings'):
        if user.pk in already:
            continue
        new.append(Notification(user=user, category=category, title=title[:200], text=text, url=url))
        if settings.EMAIL_ENABLED and user.email and user.notification_settings.email_enabled:
            emails.append(user.email)
    created = Notification.objects.bulk_create(new)
    for email in emails:
        transaction.on_commit(lambda email=email: send_email(title, text, url, email))
    return created


def ensure_settings(user):
    return NotificationSettings.objects.get_or_create(user=user)[0]
