from django.conf import settings
from django.db import models

from causeries.models import Campagne

from .champs import TexteChiffre


class FichePatient(models.Model):
    """Personne à suivre après un dépistage. N'est volontairement pas dans l'administration Django :
    chaque consultation doit passer par l'API, qui l'inscrit au journal."""

    class Statut(models.TextChoices):
        A_RAPPELER = "a_rappeler", "À rappeler"
        EN_COURS = "en_cours", "Suivi en cours"
        PERDU = "perdu", "Perdu de vue"
        TERMINE = "termine", "Suivi terminé"

    code = models.CharField(max_length=12, unique=True, editable=False)
    campagne = models.ForeignKey(Campagne, on_delete=models.PROTECT)
    nom = TexteChiffre()
    telephone = TexteChiffre()
    dossier = TexteChiffre(blank=True)
    orientation = TexteChiffre(blank=True)
    note = TexteChiffre(blank=True)
    rendez_vous = models.DateField(null=True, blank=True)
    statut = models.CharField(max_length=12, choices=Statut.choices, default=Statut.A_RAPPELER)
    accord = models.BooleanField("accord écrit")
    modifie_le = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "fiche patient"
        ordering = [models.F("rendez_vous").asc(nulls_last=True), "id"]

    def save(self, *args, **kwargs):
        if not self.code:
            prefixe = f"{self.campagne_id.upper()}-"
            # Le journal est aussi consulté : le code d'une fiche supprimée n'est jamais redonné.
            codes = {
                code
                for modele in (FichePatient, LigneJournal)
                for code in modele.objects.filter(code__startswith=prefixe).values_list("code", flat=True)
            }
            self.code = f"{prefixe}{max([int(c[len(prefixe):]) for c in codes], default=0) + 1:03d}"
        super().save(*args, **kwargs)

    @property
    def initiales(self):
        return " ".join(f"{mot[0].upper()}." for mot in self.nom.split())


class LigneJournal(models.Model):
    """Qui a ouvert, changé ou supprimé quelle fiche. L'API ne permet ni de modifier ni d'effacer le journal."""

    quand = models.DateTimeField(auto_now_add=True)
    membre = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name="+")
    email = models.EmailField()
    action = models.CharField(max_length=40)
    code = models.CharField(max_length=12)

    class Meta:
        verbose_name = "ligne du journal"
        ordering = ["-id"]

    @classmethod
    def noter(cls, membre, action, fiche):
        cls.objects.create(membre=membre, email=membre.email, action=action, code=fiche.code)
