from cryptography.fernet import Fernet, InvalidToken
from django.conf import settings
from django.db import models


def _coffre():
    return Fernet(settings.CLE_CHIFFREMENT.encode())


class TexteChiffre(models.TextField):
    """Texte chiffré dans la base : une copie de la base ne suffit pas pour lire les fiches.
    On ne peut donc pas filtrer ni trier sur ce champ."""

    def get_prep_value(self, valeur):
        valeur = super().get_prep_value(valeur)
        return valeur if not valeur else _coffre().encrypt(valeur.encode()).decode()

    def from_db_value(self, valeur, expression, connection):
        if not valeur:
            return valeur
        try:
            return _coffre().decrypt(valeur.encode()).decode()
        except InvalidToken:
            raise ValueError("Fiche illisible : CLE_CHIFFREMENT n'est pas celle qui a servi à l'enregistrer.")
