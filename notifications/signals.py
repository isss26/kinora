from django.contrib.auth import get_user_model
from django.db.models import Q
from django.db.models.signals import post_save, pre_save, m2m_changed
from django.dispatch import receiver
from django.utils import timezone
from django.utils.translation import gettext as _
from movies.models import Movie
from showtimes.models import Showtime
from .models import NotificationSettings
from .services import notify

User = get_user_model()


@receiver(post_save, sender=User)
def create_notification_settings(sender, instance, created, **kwargs):
    if created:
        NotificationSettings.objects.get_or_create(user=instance)


@receiver(post_save, sender=Movie)
def movie_created(sender, instance, created, **kwargs):
    if created and not instance.is_deleted:
        category = 'premiere' if instance.status == 'soon' else 'new_movie'
        notify(User.objects.filter(is_active=True), category, _('Новый фильм: %(title)s') % {'title': instance.title},
               instance.description[:200], instance.get_absolute_url())


@receiver(m2m_changed, sender=Movie.genres.through)
def movie_genres_added(sender, instance, action, pk_set, **kwargs):
    if action != 'post_add' or not isinstance(instance, Movie) or instance.is_deleted:
        return
    users = User.objects.filter(is_active=True, profile__favorite_genres__in=pk_set)
    notify(users, 'genre', _('Новинка в любимом жанре: %(title)s') % {'title': instance.title}, '', instance.get_absolute_url())


@receiver(post_save, sender=Showtime)
def showtime_created(sender, instance, created, **kwargs):
    if not created:
        return
    title = _('Новый сеанс: %(title)s') % {'title': instance.movie.title}
    text = f'{instance.cinema.name}, {timezone.localtime(instance.starts_at):%d.%m %H:%M}'
    url = instance.movie.get_absolute_url()
    watchers = User.objects.filter(is_active=True, watchlist__movie=instance.movie)
    notify(watchers, 'watchlist_start', title, text, url)
    fans = User.objects.filter(is_active=True, favorite_movies__movie=instance.movie).exclude(pk__in=watchers.values('pk'))
    notify(fans, 'new_showtime', title, text, url)


@receiver(pre_save, sender=Showtime)
def showtime_price_changed(sender, instance, **kwargs):
    if not instance.pk or not instance.price_verified:
        return
    old = Showtime.objects.filter(pk=instance.pk).values_list('price', flat=True).first()
    if old is None or old == instance.price:
        return
    users = User.objects.filter(Q(watchlist__movie=instance.movie_id) | Q(favorite_movies__movie=instance.movie_id), is_active=True)
    notify(users, 'price_change', _('Цена изменилась: %(title)s') % {'title': instance.movie.title},
           f'{instance.cinema.name}: {old} → {instance.price} TJS', instance.movie.get_absolute_url())
