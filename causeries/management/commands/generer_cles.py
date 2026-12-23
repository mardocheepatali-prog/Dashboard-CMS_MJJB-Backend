from cryptography.fernet import Fernet
from django.core.management.base import BaseCommand
from django.core.management.utils import get_random_secret_key


class Command(BaseCommand):
    help = "Affiche deux nouvelles clés à copier dans le fichier .env."
    requires_system_checks = []

    def handle(self, *args, **options):
        self.stdout.write(f"SECRET_KEY='{get_random_secret_key()}'")
        self.stdout.write(f"CLE_CHIFFREMENT={Fernet.generate_key().decode()}")
