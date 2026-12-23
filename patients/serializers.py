from rest_framework import serializers

from .models import FichePatient, LigneJournal


class FicheResumeSerializer(serializers.ModelSerializer):
    """La liste : jamais de nom complet ni de téléphone."""

    class Meta:
        model = FichePatient
        fields = ["id", "code", "initiales", "campagne", "rendez_vous", "statut"]


class FicheSerializer(serializers.ModelSerializer):
    nom = serializers.CharField(max_length=120)
    telephone = serializers.CharField(max_length=30)
    dossier = serializers.CharField(max_length=40, required=False, allow_blank=True)
    orientation = serializers.CharField(max_length=200, required=False, allow_blank=True)
    note = serializers.CharField(max_length=200, required=False, allow_blank=True)

    class Meta:
        model = FichePatient
        fields = [
            "id", "code", "campagne", "nom", "telephone", "dossier", "orientation", "rendez_vous", "statut", "note", "accord",
        ]
        read_only_fields = ["code"]

    def validate_accord(self, accord):
        if not accord:
            raise serializers.ValidationError("Sans accord écrit, la fiche ne peut pas être enregistrée.")
        return accord

    def validate_campagne(self, campagne):
        if self.instance and self.instance.campagne != campagne:
            raise serializers.ValidationError("La campagne d'une fiche ne change pas : créez une nouvelle fiche.")
        return campagne


class JournalSerializer(serializers.ModelSerializer):
    class Meta:
        model = LigneJournal
        fields = ["id", "quand", "email", "action", "code"]
