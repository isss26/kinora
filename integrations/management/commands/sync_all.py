from ._base import SyncCommand


class Command(SyncCommand):
    help = 'Синхронизация кинотеатров, фильмов и сеансов (по порядку)'
    steps = ['sync_cinemas', 'sync_movies', 'sync_showtimes']
