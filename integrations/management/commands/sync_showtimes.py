from ._base import SyncCommand


class Command(SyncCommand):
    help = 'Синхронизация: showtimes'
    steps = ['sync_showtimes']
