from django.conf import settings
from django.db import transaction
from django.http import FileResponse, HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from comptes.permissions import EstAccepte, EstAdmin, LectureAjoutOuAdmin, LectureOuAdmin, LectureOuSoignant

from . import donnees_exemple
from .export_excel import classeur_complet
from .images import reduire
from .models import (
    ActiviteInterne, BilanCampagne, BilanSeance, Campagne, Photo, Reglages, ReponseImpact, Seance, Service, Temoignage,
)
from .serializers import (
    ActiviteSerializer, BilanCampagneSerializer, BilanSeanceSerializer, CampagneSerializer, ImpactSerializer,
    PhotoSerializer, ReglagesSerializer, SeanceSerializer, ServiceSerializer, TemoignageSerializer,
)


def image_privee(fichier):
    """Envoie une image sans la laisser dans un cache partagé."""
    if not fichier or not fichier.storage.exists(fichier.name):
        raise NotFound()
    reponse = FileResponse(fichier.open("rb"), content_type="image/jpeg")
    reponse["Cache-Control"] = "private, max-age=86400"
    reponse["X-Content-Type-Options"] = "nosniff"
    return reponse


class ServiceViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Service.objects.all()
    serializer_class = ServiceSerializer


class SeanceViewSet(viewsets.ReadOnlyModelViewSet):
    """Le calendrier. Le bilan d'une séance se saisit sur /api/seances/2027-01-04/bilan/."""

    queryset = Seance.objects.select_related("bilan")
    serializer_class = SeanceSerializer
    lookup_field = "date"
    lookup_value_regex = r"\d{4}-\d{2}-\d{2}"

    @action(detail=True, methods=["put", "delete"])
    def bilan(self, request, date=None):
        seance = self.get_object()
        if not request.user.anime(seance.service_id):
            raise PermissionDenied("Seul le service qui anime cette séance peut la renseigner.")
        if request.method == "DELETE":
            BilanSeance.objects.filter(seance=seance).delete()
            return Response(status=204)
        serie = BilanSeanceSerializer(data=request.data)
        serie.is_valid(raise_exception=True)
        BilanSeance.objects.update_or_create(seance=seance, defaults={**serie.validated_data, "saisi_par": request.user})
        return Response(SeanceSerializer(self.get_queryset().get(pk=seance.pk)).data)


class ActiviteViewSet(viewsets.ModelViewSet):
    queryset = ActiviteInterne.objects.all()
    serializer_class = ActiviteSerializer

    def check_object_permissions(self, request, activite):
        super().check_object_permissions(request, activite)
        if request.method not in ("GET", "HEAD", "OPTIONS") and not request.user.anime(activite.service_id):
            raise PermissionDenied("Cette activité appartient à un autre service.")

    def perform_create(self, serie):
        serie.save(saisi_par=self.request.user)


class CampagneViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Campagne.objects.select_related("bilan")
    serializer_class = CampagneSerializer
    permission_classes = [LectureOuSoignant]

    @action(detail=True, methods=["put"])
    def bilan(self, request, pk=None):
        campagne = self.get_object()
        serie = BilanCampagneSerializer(data=request.data, context=self.get_serializer_context())
        serie.is_valid(raise_exception=True)
        BilanCampagne.objects.update_or_create(campagne=campagne, defaults={**serie.validated_data, "saisi_par": request.user})
        return Response(self.get_serializer(self.get_queryset().get(pk=campagne.pk)).data)


class ImpactViewSet(viewsets.ModelViewSet):
    queryset = ReponseImpact.objects.all()
    serializer_class = ImpactSerializer
    permission_classes = [LectureAjoutOuAdmin]


class TemoignageViewSet(viewsets.ModelViewSet):
    queryset = Temoignage.objects.all()
    serializer_class = TemoignageSerializer
    permission_classes = [LectureAjoutOuAdmin]


class PhotoViewSet(
    mixins.ListModelMixin, mixins.CreateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet
):
    """Filtres : ?seance=2027-01-04 ou ?campagne=c1. Sans filtre : les 24 plus récentes."""

    queryset = Photo.objects.select_related("seance")
    serializer_class = PhotoSerializer

    def list(self, request):
        photos = self.get_queryset()
        if seance := request.query_params.get("seance"):
            photos = photos.filter(seance=get_object_or_404(Seance.objects.filter(date__isnull=False), date=self._date(seance)))
        elif campagne := request.query_params.get("campagne"):
            photos = photos.filter(campagne=campagne)
        else:
            photos = photos[:24]
        return Response(self.get_serializer(photos, many=True).data)

    @staticmethod
    def _date(texte):
        from django.utils.dateparse import parse_date

        try:
            jour = parse_date(texte)
        except ValueError:
            jour = None
        if jour is None:
            raise ValidationError({"seance": ["Date invalide."]})
        return jour

    def _verifier(self, seance, campagne):
        membre = self.request.user
        permis = membre.anime(seance.service_id) if seance else membre.est_soignant
        if not permis:
            raise PermissionDenied("Vous ne pouvez pas changer les photos de cet événement.")

    @transaction.atomic
    def perform_create(self, serie):
        seance, campagne = serie.validated_data.get("seance"), serie.validated_data.get("campagne")
        self._verifier(seance, campagne)
        if Photo.objects.filter(seance=seance, campagne=campagne).count() >= settings.PHOTOS_MAX_PAR_EVENEMENT:
            raise ValidationError(f"Limite de {settings.PHOTOS_MAX_PAR_EVENEMENT} photos atteinte.")
        fichier = serie.validated_data["image"]
        serie.save(image=reduire(fichier, 1600), miniature=reduire(fichier, 320, 70), ajoutee_par=self.request.user)

    def perform_destroy(self, photo):
        self._verifier(photo.seance, photo.campagne)
        photo.delete()

    @action(detail=True)
    def fichier(self, request, pk=None):
        return image_privee(self.get_object().image)

    @action(detail=True)
    def miniature(self, request, pk=None):
        return image_privee(self.get_object().miniature)


class ReglagesView(APIView):
    permission_classes = [LectureOuAdmin]

    def get(self, request):
        return Response(ReglagesSerializer(Reglages.lire()).data)

    def patch(self, request):
        reglages = Reglages.lire()
        serie = ReglagesSerializer(reglages, data=request.data, partial=True)
        serie.is_valid(raise_exception=True)
        serie.save()
        return Response(serie.data)


class PhotoCentreView(APIView):
    permission_classes = [LectureOuAdmin]

    def get(self, request):
        return image_privee(Reglages.lire().photo)

    def put(self, request):
        fichier = request.FILES.get("image")
        if fichier is None:
            raise ValidationError({"image": ["Choisissez une photo."]})
        nouvelle = reduire(fichier, 1200)
        reglages = Reglages.lire()
        if reglages.photo:
            reglages.photo.delete(save=False)
        reglages.photo.save("centre.jpg", nouvelle)
        return Response(ReglagesSerializer(reglages).data)

    def delete(self, request):
        reglages = Reglages.lire()
        if reglages.photo:
            reglages.photo.delete()
        return Response(ReglagesSerializer(reglages).data)


class ExemplesView(APIView):
    """Pour présenter le site : POST charge les exemples, DELETE vide toutes les saisies."""

    permission_classes = [EstAdmin]

    def post(self, request):
        donnees_exemple.charger_exemples()
        return Response(status=204)

    def delete(self, request):
        donnees_exemple.vider()
        return Response(status=204)


class ExportExcelView(APIView):
    permission_classes = [EstAccepte]

    def get(self, request):
        reponse = HttpResponse(
            classeur_complet(request.user),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        reponse["Content-Disposition"] = 'attachment; filename="Donnees CMS 2027.xlsx"'
        return reponse
