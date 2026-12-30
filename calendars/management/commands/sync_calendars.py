from django.core.management.base import BaseCommand, CommandError
from calendars.services.sync import sync_all, sync_account
from calendars.models import CalendarAccount

class Command(BaseCommand):
    """
    Commande de synchronisation, à lancer à la main ou par une tâche planifiée.

        python manage.py sync_calendars               tous les comptes actifs
        python manage.py sync_calendars --account 1   un seul compte
        python manage.py sync_calendars --force       ignore les ETag
    """
    help = "Synchroniser tous les comptes actifs ou un compte précis."

    def handle(self, *args, **options):
        self.stdout.write("Synchronisation en cours...")

        force = options["force"]
        account_id = options["account"]

        if force:
            self.stdout.write(self.style.WARNING("Synchronisation forcée..."))

        if account_id is None:
            # Une panne de compte est comptée, mais n'arrête pas les autres.
            result = sync_all(force=force)
        else:
            try:
                account = CalendarAccount.objects.get(
                    pk=account_id,
                    is_active=True,
                )
            except CalendarAccount.DoesNotExist:
                raise CommandError(
                    f"Le compte {account_id} est inexistant ou inactif."
                )

            try:
                # Un seul compte demandé : sa panne fait échouer la commande.
                result = sync_account(account, force=force)
            except Exception as exc:
                raise CommandError(
                    f"Échec de synchronisation du compte {account.id}."
                ) from exc

        success = result["success"]
        failed = result["failed"]

        # "type" distingue un compte inaccessible d'un calendrier en échec.
        failed_accounts = [
            item for item in failed
            if item["type"] == "account"
        ]

        failed_calendars = [
            item for item in failed
            if item["type"] == "calendar"
        ]

        self.stdout.write(
            f"Calendriers synchronisés : {len(success)}"
        )

        self.stdout.write(
            f"Calendriers en échec : {len(failed_calendars)}"
        )

        self.stdout.write(
            f"Comptes en échec : {len(failed_accounts)}"
        )

        if failed:
            self.stdout.write(
                self.style.WARNING("Synchronisation terminée avec des erreurs.")
            )
        else:
            self.stdout.write(
                self.style.SUCCESS("Synchronisation terminée avec succès.")
            )

    def add_arguments(self, parser):
        parser.add_argument(
            "--force",
            action="store_true",
            help="Forcer la mise à jour de tous les événements locaux.",
        )
        parser.add_argument(
            "--account",
            type=int,
            help="Identifiant du compte à synchroniser.",
        )