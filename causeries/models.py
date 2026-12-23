import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

AUTEUR = dict(to=settings.AUTH_USER_MODEL, null=True, blank=True, editable=False, on_delete=models.SET_NULL, related_name="+")


class Service(models.Model):
    code = models.SlugField(primary_key=True)
    nom = models.CharField(max_length=80)
    nom_court = models.CharField(max_length=30)
    couleur = models.CharField(max_length=7, default="#0B5A43")
    ordre = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["ordre"]

    def __str__(self):
        return self.nom


class Seance(models.Model):
    """Une causerie prévue au calendrier (un lundi à 08 h 10)."""

    date = models.DateField(unique=True)
    theme = models.CharField(max_length=200)
    message_cle = models.CharField(max_length=200)
    journee = models.CharField("journée de référence", max_length=200)
    organisme = models.CharField(max_length=120)
    service = models.ForeignKey(Service, on_delete=models.PROTECT)

    class Meta:
        verbose_name = "séance"
        ordering = ["date"]

    def __str__(self):
        return f"{self.date:%d/%m/%Y} : {self.theme}"


class BilanSeance(models.Model):
    """Ce que le service saisit après la causerie. Des nombres seulement, aucun nom de participant."""

    class Motif(models.TextChoices):
        PLUIE = "Pluie"
        FERIE = "Jour férié"
        AUTRE = "Autre"

    seance = models.OneToOneField(Seance, on_delete=models.CASCADE, related_name="bilan")
    tenue = models.BooleanField(default=True)
    motif = models.CharField(max_length=20, choices=Motif.choices, blank=True)
    total = models.PositiveIntegerField(default=0)
    patients = models.PositiveIntegerField(default=0)
    accompagnants = models.PositiveIntegerField(default=0)
    hommes = models.PositiveIntegerField(default=0)
    femmes = models.PositiveIntegerField(default=0)
    enceintes = models.PositiveIntegerField(default=0)
    questions = models.PositiveIntegerField("ont posé une question", default=0)
    satisfaits = models.PositiveIntegerField(default=0)
    avant = models.JSONField("bonnes réponses avant", default=list)
    apres = models.JSONField("bonnes réponses après", default=list)
    note = models.CharField(max_length=200, blank=True)
    saisi_par = models.ForeignKey(**AUTEUR)
    modifie_le = models.DateTimeField(auto_now=True)


class ActiviteInterne(models.Model):
    """Sensibilisation faite dans un service, en dehors des lundis."""

    date = models.DateField()
    service = models.ForeignKey(Service, on_delete=models.PROTECT)
    theme = models.CharField(max_length=140)
    total = models.PositiveIntegerField()
    questions = models.PositiveIntegerField(default=0)
    note = models.CharField(max_length=200, blank=True)
    saisi_par = models.ForeignKey(**AUTEUR)

    class Meta:
        verbose_name = "activité interne"
        ordering = ["-date", "-id"]


class Campagne(models.Model):
    code = models.SlugField(primary_key=True)
    date = models.DateField()
    titre = models.CharField(max_length=120)
    depistage = models.CharField(max_length=200)
    vaccination = models.CharField(max_length=200)

    class Meta:
        ordering = ["date"]

    def __str__(self):
        return self.titre


class BilanCampagne(models.Model):
    campagne = models.OneToOneField(Campagne, on_delete=models.CASCADE, related_name="bilan")
    hommes = models.PositiveIntegerField()
    femmes = models.PositiveIntegerField()
    anormaux = models.PositiveIntegerField("résultats anormaux")
    orientes = models.PositiveIntegerField("personnes orientées")
    vaccines = models.PositiveIntegerField("personnes vaccinées")
    # Visibles et modifiables par l'administrateur seulement
    recettes = models.PositiveIntegerField(default=0)
    depenses = models.PositiveIntegerField(default=0)
    saisi_par = models.ForeignKey(**AUTEUR)


class ReponseImpact(models.Model):
    """Réponse anonyme d'une personne venue après une causerie."""

    class Motif(models.TextChoices):
        MALADIE = "maladie", "Premiers signes d'une maladie"
        DEPISTAGE = "depistage", "Dépistage"
        VACCIN = "vaccin", "Vaccin"
        CPN = "cpn", "CPN"
        CARNET = "carnet", "Carnet de l'enfant"
        AUTRE = "autre", "Autre"

    class Geste(models.TextChoices):
        MAINS = "mains", "Lavage des mains"
        MOUSTIQUAIRE = "moustiquaire", "Moustiquaire"
        MEDICAMENTS = "medicaments", "Pas de médicaments de la rue"
        AUTRE = "autre", "Autre geste"
        AUCUN = "aucun", "Aucun"

    date = models.DateField()
    motif = models.CharField(max_length=10, choices=Motif.choices)
    jours = models.PositiveSmallIntegerField("jours de maladie", null=True, blank=True)
    geste = models.CharField(max_length=12, choices=Geste.choices, default=Geste.AUCUN)

    class Meta:
        verbose_name = "réponse sur l'impact"
        ordering = ["-date", "-id"]


class Temoignage(models.Model):
    date = models.DateField()
    texte = models.TextField(max_length=400)

    class Meta:
        verbose_name = "témoignage"
        ordering = ["-date", "-id"]


def chemin_photo(photo, _nom):
    return f"photos/{uuid.uuid4().hex}.jpg"


def chemin_miniature(photo, _nom):
    return f"miniatures/{uuid.uuid4().hex}.jpg"


class Photo(models.Model):
    """Photo facultative d'une séance ou d'une campagne : l'équipe et le matériel seulement."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seance = models.ForeignKey(Seance, null=True, blank=True, on_delete=models.CASCADE, related_name="photos")
    campagne = models.ForeignKey(Campagne, null=True, blank=True, on_delete=models.CASCADE, related_name="photos")
    image = models.FileField(upload_to=chemin_photo)
    miniature = models.FileField(upload_to=chemin_miniature)
    ajoutee_par = models.ForeignKey(**AUTEUR)
    ajoutee_le = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-ajoutee_le"]

    def clean(self):
        if bool(self.seance_id) == bool(self.campagne_id):
            raise ValidationError("Une photo appartient à une séance ou à une campagne.")

    def delete(self, *args, **kwargs):
        fichiers = [self.image, self.miniature]
        resultat = super().delete(*args, **kwargs)
        for fichier in fichiers:
            fichier.storage.delete(fichier.name)
        return resultat


class Reglages(models.Model):
    """Une seule ligne : les réglages communs du site."""

    class Couleurs(models.TextChoices):
        VERT = "vert", "Vert et doré"
        BLEU = "bleu", "Bleu et turquoise"
        MULTI = "multi", "Multicolore"
        VIOLET = "violet", "Violet et corail"

    couleurs = models.CharField(max_length=10, choices=Couleurs.choices, default=Couleurs.VERT)
    photo = models.FileField(upload_to=chemin_photo, blank=True)
    exemples = models.BooleanField("données d'exemple chargées", default=False)

    class Meta:
        verbose_name = verbose_name_plural = "réglages"

    @classmethod
    def lire(cls):
        return cls.objects.get_or_create(pk=1)[0]
