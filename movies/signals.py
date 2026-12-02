from django.db.models.signals import m2m_changed
from django.dispatch import receiver
from .models import Movie


def refresh_search_text(sender, instance, action, **kwargs):
    if action in ('post_add', 'post_remove', 'post_clear') and isinstance(instance, Movie):
        Movie.all_objects.filter(pk=instance.pk).update(search_text=instance.build_search_text())


for through in (Movie.genres.through, Movie.directors.through, Movie.cast.through):
    m2m_changed.connect(refresh_search_text, sender=through, dispatch_uid=f'search_{through.__name__}')
