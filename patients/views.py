from django.db import transaction
from rest_framework import generics, viewsets
from rest_framework.exceptions import PermissionDenied

from comptes.permissions import EstAdmin, EstSoignant

from .models import FichePatient, LigneJournal
from .serializers import FicheResumeSerializer, FicheSerializer, JournalSerializer


class FicheViewSet(viewsets.ModelViewSet):
    queryset = FichePatient.objects.all()
    permission_classes = [EstSoignant]

    def get_serializer_class(self):
        return FicheResumeSerializer if self.action == "list" else FicheSerializer

    def retrieve(self, request, *args, **kwargs):
        LigneJournal.noter(request.user, "a ouvert la fiche", self.get_object())
        return super().retrieve(request, *args, **kwargs)

    @transaction.atomic
    def perform_create(self, serie):
        LigneJournal.noter(self.request.user, "a créé la fiche", serie.save())

    @transaction.atomic
    def perform_update(self, serie):
        LigneJournal.noter(self.request.user, "a modifié la fiche", serie.save())

    @transaction.atomic
    def perform_destroy(self, fiche):
        if not self.request.user.est_admin:
            raise PermissionDenied("Seul l'administrateur peut supprimer une fiche.")
        LigneJournal.noter(self.request.user, "a supprimé la fiche", fiche)
        fiche.delete()


class JournalView(generics.ListAPIView):
    serializer_class = JournalSerializer
    permission_classes = [EstAdmin]

    def get_queryset(self):
        return LigneJournal.objects.all()[:100]
