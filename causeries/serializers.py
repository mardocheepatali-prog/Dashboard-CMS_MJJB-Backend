from django.utils import timezone
from rest_framework import serializers

from .models import (
    ActiviteInterne, BilanCampagne, BilanSeance, Campagne, Photo, Reglages, ReponseImpact, Seance, Service, Temoignage,
)


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ["code", "nom", "nom_court", "couleur"]


class TroisReponses(serializers.ListField):
    child = serializers.IntegerField(min_value=0)

    def __init__(self, **kwargs):
        super().__init__(min_length=3, max_length=3, **kwargs)


class BilanSeanceSerializer(serializers.ModelSerializer):
    COMPTES = ["total", "patients", "accompagnants", "hommes", "femmes", "enceintes", "questions", "satisfaits"]
    avant = TroisReponses(required=False)
    apres = TroisReponses(required=False)

    class Meta:
        model = BilanSeance
        fields = [
            "tenue", "motif", "total", "patients", "accompagnants", "hommes", "femmes", "enceintes",
            "questions", "satisfaits", "avant", "apres", "note",
        ]

    def validate(self, d):
        if not d.get("tenue", True):
            if not d.get("motif"):
                raise serializers.ValidationError({"motif": ["Indiquez le motif d'annulation."]})
            vide = {c: 0 for c in self.COMPTES} | {"avant": [], "apres": []}
            return vide | {"tenue": False, "motif": d["motif"], "note": d.get("note", "")}

        manque = [c for c in [*self.COMPTES, "avant", "apres"] if c not in d]
        if manque:
            raise serializers.ValidationError("Remplissez toutes les cases. Mettez 0 s'il n'y a personne.")
        total = d["total"]
        if d["patients"] + d["accompagnants"] != total:
            raise serializers.ValidationError(
                f"Patients et accompagnants font {d['patients'] + d['accompagnants']}, mais le total est {total}."
            )
        if d["hommes"] + d["femmes"] != total:
            raise serializers.ValidationError(
                f"Hommes et femmes font {d['hommes'] + d['femmes']}, mais le total est {total}."
            )
        if d["enceintes"] > d["femmes"]:
            raise serializers.ValidationError("Il y a plus de femmes enceintes que de femmes.")
        if max(d["questions"], d["satisfaits"], *d["avant"], *d["apres"]) > total:
            raise serializers.ValidationError("Un nombre dépasse le total des participants.")
        return d | {"motif": ""}


class SeanceSerializer(serializers.ModelSerializer):
    bilan = BilanSeanceSerializer(read_only=True, default=None)

    class Meta:
        model = Seance
        fields = ["date", "theme", "message_cle", "journee", "organisme", "service", "bilan"]


class ActiviteSerializer(serializers.ModelSerializer):
    class Meta:
        model = ActiviteInterne
        fields = ["id", "date", "service", "theme", "total", "questions", "note"]

    def validate(self, d):
        lire = lambda champ: d.get(champ, getattr(self.instance, champ, 0))
        if lire("questions") > lire("total"):
            raise serializers.ValidationError("Les questions ne peuvent pas dépasser les participants.")
        service = d.get("service") or self.instance.service
        if not self.context["request"].user.anime(service.pk):
            raise serializers.ValidationError("Vous ne pouvez saisir que pour votre service.")
        return d


class BilanCampagneSerializer(serializers.ModelSerializer):
    class Meta:
        model = BilanCampagne
        fields = ["hommes", "femmes", "anormaux", "orientes", "vaccines", "recettes", "depenses"]

    def get_fields(self):
        champs = super().get_fields()
        if not self.context["request"].user.est_admin:
            champs.pop("recettes")
            champs.pop("depenses")
        return champs

    def validate(self, d):
        depistes = d["hommes"] + d["femmes"]
        if d["anormaux"] > depistes:
            raise serializers.ValidationError("Les résultats anormaux dépassent le nombre de personnes dépistées.")
        return d


class CampagneSerializer(serializers.ModelSerializer):
    bilan = BilanCampagneSerializer(read_only=True, default=None)

    class Meta:
        model = Campagne
        fields = ["code", "date", "titre", "depistage", "vaccination", "bilan"]


class ImpactSerializer(serializers.ModelSerializer):
    date = serializers.DateField(required=False)

    class Meta:
        model = ReponseImpact
        fields = ["id", "date", "motif", "jours", "geste"]

    def validate(self, d):
        d.setdefault("date", timezone.localdate())
        if d.get("motif") == ReponseImpact.Motif.MALADIE:
            if d.get("jours") is None:
                raise serializers.ValidationError({"jours": ["Indiquez depuis combien de jours la personne est malade."]})
        else:
            d["jours"] = None
        return d


class TemoignageSerializer(serializers.ModelSerializer):
    date = serializers.DateField(required=False)

    class Meta:
        model = Temoignage
        fields = ["id", "date", "texte"]

    def validate(self, d):
        d.setdefault("date", timezone.localdate())
        return d


class PhotoSerializer(serializers.ModelSerializer):
    seance = serializers.SlugRelatedField(slug_field="date", queryset=Seance.objects.all(), required=False)
    campagne = serializers.PrimaryKeyRelatedField(queryset=Campagne.objects.all(), required=False)
    image = serializers.FileField(write_only=True)
    url = serializers.SerializerMethodField()
    miniature = serializers.SerializerMethodField()

    class Meta:
        model = Photo
        fields = ["id", "seance", "campagne", "image", "url", "miniature", "ajoutee_le"]
        read_only_fields = ["ajoutee_le"]

    def get_url(self, photo):
        return f"/api/photos/{photo.pk}/fichier/"

    def get_miniature(self, photo):
        return f"/api/photos/{photo.pk}/miniature/"

    def validate(self, d):
        if ("seance" in d) == ("campagne" in d):
            raise serializers.ValidationError("Choisissez une séance ou une campagne.")
        return d


class ReglagesSerializer(serializers.ModelSerializer):
    photo = serializers.SerializerMethodField()

    class Meta:
        model = Reglages
        fields = ["couleurs", "photo", "exemples"]
        read_only_fields = ["exemples"]

    def get_photo(self, reglages):
        # Le nom du fichier change à chaque photo : le navigateur ne garde pas l'ancienne.
        return f"/api/reglages/photo/?v={reglages.photo.name[-12:-4]}" if reglages.photo else None
