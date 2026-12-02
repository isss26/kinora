from ._base import SyncCommand


class Command(SyncCommand):
    help = 'Синхронизация: movies'
    steps = ['sync_movies']
