from ._base import SyncCommand


class Command(SyncCommand):
    help = 'Синхронизация: cinemas'
    steps = ['sync_cinemas']
