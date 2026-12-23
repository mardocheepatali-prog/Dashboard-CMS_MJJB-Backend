from django.core.management.base import BaseCommand

from causeries.donnees_exemple import charger_exemples, charger_programme


class Command(BaseCommand):
    help = "Charge les services, les 48 lundis et les 4 campagnes de 2027."

    def add_arguments(self, parser):
        parser.add_argument("--exemples", action="store_true", help="Remplace les saisies par des données d'exemple.")

    def handle(self, *args, exemples, **options):
        charger_programme()
        self.stdout.write(self.style.SUCCESS("Programme 2027 chargé : 10 services, 48 séances, 4 campagnes."))
        if exemples:
            charger_exemples()
            self.stdout.write(self.style.SUCCESS("Données d'exemple chargées."))
