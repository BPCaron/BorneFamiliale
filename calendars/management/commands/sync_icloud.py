from django.core.management.base import BaseCommand
from calendars.services.sync import sync_all


class Command(BaseCommand):
    help = "Synchroniser les calendriers iCloud"

    def handle(self, *args, **options):
        self.stdout.write("Synchronisation en cours...")

        result = sync_all()

        success = result["success"]
        failed = result["failed"]

        self.stdout.write(f"{len(success)} calendriers synchronisés et {len(failed)} ont échoués!")
        self.stdout.write(self.style.SUCCESS("Synchronisation terminée"))