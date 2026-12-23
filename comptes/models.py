from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models


class GestionnaireMembre(BaseUserManager):
    def create_user(self, email, password=None, **champs):
        if not email:
            raise ValueError("L'adresse e-mail est obligatoire.")
        membre = self.model(email=email.strip().lower(), **champs)
        membre.set_password(password)  # None : mot de passe inutilisable, connexion Google seulement
        membre.save(using=self._db)
        return membre

    def create_superuser(self, email, password=None, **champs):
        champs.update(is_staff=True, is_superuser=True, role=Membre.Role.ADMIN, etat=Membre.Etat.ACCEPTE)
        return self.create_user(email, password, **champs)


class Membre(AbstractBaseUser, PermissionsMixin):
    """Un collègue. Il se connecte avec Google et attend que l'administrateur l'accepte."""

    class Role(models.TextChoices):
        ADMIN = "admin", "Administrateur"
        SOIGNANT = "soignant", "Soignant"
        AGENT = "agent", "Agent"

    class Etat(models.TextChoices):
        ATTENTE = "attente", "En attente"
        ACCEPTE = "accepte", "Accepté"

    email = models.EmailField(unique=True)
    nom = models.CharField(max_length=80, blank=True)
    service = models.ForeignKey("causeries.Service", null=True, blank=True, on_delete=models.SET_NULL)
    role = models.CharField(max_length=10, choices=Role.choices, default=Role.AGENT)
    etat = models.CharField(max_length=10, choices=Etat.choices, default=Etat.ATTENTE)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    cree_le = models.DateTimeField(auto_now_add=True)

    objects = GestionnaireMembre()
    USERNAME_FIELD = "email"

    class Meta:
        verbose_name = "membre"
        ordering = ["-etat", "nom"]

    def __str__(self):
        return self.nom or self.email

    @property
    def accepte(self):
        return self.is_active and self.etat == self.Etat.ACCEPTE

    @property
    def est_admin(self):
        return self.accepte and self.role == self.Role.ADMIN

    @property
    def est_soignant(self):
        return self.accepte and self.role in (self.Role.ADMIN, self.Role.SOIGNANT)

    def anime(self, service_id):
        """Vrai si ce membre peut saisir pour ce service."""
        return self.est_admin or (self.accepte and self.service_id is not None and self.service_id == service_id)
