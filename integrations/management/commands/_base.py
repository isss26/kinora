import time

from django.core.management.base import BaseCommand

from integrations import sync


class SyncCommand(BaseCommand):
    steps = []

    def add_arguments(self, parser):
        parser.add_argument('--offline', action='store_true', help='не ходить в сеть, брать integrations/data/*.json')
        parser.add_argument('--loop', type=int, metavar='MINUTES', help='повторять каждые N минут')

    def handle(self, *args, **options):
        try:
            while True:
                self.run_once(options['offline'])
                if not options['loop']:
                    break
                self.stdout.write(f'Следующий запуск через {options["loop"]} мин. (Ctrl+C — выход)')
                time.sleep(options['loop'] * 60)
        except KeyboardInterrupt:
            self.stdout.write('Остановлено.')

    def run_once(self, offline):
        for step in self.steps:
            for log in sync.run(step, offline=offline):
                style = self.style.SUCCESS if log.status == 'ok' else self.style.WARNING if log.status == 'partial' else self.style.ERROR
                self.stdout.write(style(f'{step} [{log.source}] {log.status}: +{log.created} ~{log.updated} | {log.message}'))
