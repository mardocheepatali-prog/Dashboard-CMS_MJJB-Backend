from rest_framework import serializers

from .models import Membre


class MembreSerializer(serializers.ModelSerializer):
    class Meta:
        model = Membre
        fields = ["id", "nom", "email", "service", "role", "etat"]
        read_only_fields = ["id", "nom", "email"]

    def validate_role(self, role):
        if role == Membre.Role.ADMIN:
            raise serializers.ValidationError("Il n'y a qu'un seul administrateur.")
        return role

    def validate(self, donnees):
        etat = donnees.get("etat", self.instance.etat)
        service = donnees.get("service", self.instance.service)
        if etat == Membre.Etat.ACCEPTE and service is None:
            raise serializers.ValidationError({"service": "Choisissez d'abord le service de ce collègue."})
        return donnees


class MoiSerializer(serializers.ModelSerializer):
    class Meta:
        model = Membre
        fields = ["id", "nom", "email", "service", "role", "etat"]
