import secrets
from django.contrib.auth.hashers import make_password
from django.core.mail import send_mail
from django.utils import timezone
from django.utils.translation import gettext as _
from .models import EmailCode


def send_email_code(user):
    code = f'{secrets.randbelow(1000000):06d}'
    EmailCode.objects.update_or_create(user=user, defaults={'code_hash': make_password(code), 'created_at': timezone.now(), 'attempts': 0})
    text = _('Ваш код подтверждения: %(code)s\nКод действует %(minutes)s минут.') % {'code': code, 'minutes': EmailCode.LIFETIME_MINUTES}
    send_mail(_('Код подтверждения KINORA'), text, None, [user.email])
