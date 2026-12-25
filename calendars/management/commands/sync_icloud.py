from django.core.management.base import BaseCommand
from calendars.services.sync import sync_all


class Command(BaseCommand):
    help = "Synchroniser les calendriers iCloud"

    def handle(self, *args, **options):
        self.stdout.write("Synchronisation en cours...")

        force = options["force"]
        result = sync_all(force=force)

        if force:
            self.stdout.write(self.style.WARNING("Synchronisation forcée..."))
        else:
            self.stdout.write("Synchronisation en cours...")

        success = result["success"]
        failed = result["failed"]

        self.stdout.write(f"{len(success)} calendriers synchronisés et {len(failed)} ont échoués!")
        self.stdout.write(self.style.SUCCESS("Synchronisation terminée"))

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Forcer la mise à jour de tous les événements locaux.",
        )