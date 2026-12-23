from django.conf import settings
from django.contrib.auth import login, logout
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests as transport_google
from google.oauth2 import id_token
from rest_framework import mixins, viewsets
from rest_framework.exceptions import AuthenticationFailed, NotFound
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import Membre
from .permissions import EstAdmin
from .serializers import MembreSerializer, MoiSerializer

MOTEUR = "django.contrib.auth.backends.ModelBackend"


class ConfigurationView(APIView):
    """Ce que la page de connexion doit savoir. Pose aussi le cookie CSRF."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        get_token(request)
        return Response({"google_client_id": settings.GOOGLE_CLIENT_ID, "connexion_essai": settings.CONNEXION_ESSAI})


@method_decorator(csrf_protect, name="dispatch")
class ConnexionGoogleView(APIView):
    """Reçoit le jeton signé par Google, le vérifie, puis ouvre une session."""

    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "connexion"

    def post(self, request):
        if not settings.GOOGLE_CLIENT_ID:
            raise AuthenticationFailed("La connexion Google n'est pas encore configurée.")
        try:
            infos = id_token.verify_oauth2_token(
                str(request.data.get("credential", "")), transport_google.Request(), settings.GOOGLE_CLIENT_ID
            )
        except (ValueError, GoogleAuthError):
            raise AuthenticationFailed("Google n'a pas confirmé cette connexion. Réessayez.")
        if not infos.get("email_verified"):
            raise AuthenticationFailed("Cette adresse n'est pas vérifiée par Google.")
        email = infos["email"].strip().lower()
        membre = Membre.objects.filter(email=email).first()
        if membre is None:
            membre = Membre.objects.create_user(email, nom=(infos.get("name") or email)[:80])
        if email == settings.ADMIN_EMAIL and not membre.est_admin:
            membre.role, membre.etat = Membre.Role.ADMIN, Membre.Etat.ACCEPTE
            membre.save(update_fields=["role", "etat"])
        if not membre.is_active:
            raise AuthenticationFailed("Ce compte est désactivé.")
        login(request, membre, backend=MOTEUR)
        return Response(MoiSerializer(membre).data)


@method_decorator(csrf_protect, name="dispatch")
class ConnexionEssaiView(APIView):
    """Développement seulement (DEBUG et CONNEXION_ESSAI) : entrer sans Google avec un compte fictif."""

    authentication_classes = []
    permission_classes = [AllowAny]
    COMPTES = {
        "admin": ("Administrateur d'essai", "admin", "accepte", None),
        "soignant": ("Soignant d'essai", "soignant", "accepte", "laboratoire"),
        "agent": ("Agent d'essai", "agent", "accepte", "pediatrie"),
        "attente": ("Nouveau collègue d'essai", "agent", "attente", None),
    }

    def post(self, request):
        compte = self.COMPTES.get(request.data.get("compte"))
        if not settings.CONNEXION_ESSAI or compte is None:
            raise NotFound()
        nom, role, etat, service = compte
        membre, _ = Membre.objects.update_or_create(
            email=f"{request.data['compte']}@essai.local",
            defaults={"nom": nom, "role": role, "etat": etat, "service_id": service},
        )
        login(request, membre, backend=MOTEUR)
        return Response(MoiSerializer(membre).data)


class DeconnexionView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response(status=204)


class MoiView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(MoiSerializer(request.user).data)


class MembreViewSet(mixins.ListModelMixin, mixins.UpdateModelMixin, mixins.DestroyModelMixin, viewsets.GenericViewSet):
    """L'administrateur accepte, change ou retire un collègue. L'effet est immédiat."""

    serializer_class = MembreSerializer
    permission_classes = [EstAdmin]

    def get_queryset(self):
        return Membre.objects.exclude(role=Membre.Role.ADMIN)
