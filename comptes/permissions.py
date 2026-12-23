"""Qui a le droit de faire quoi. Ces règles sont la vraie protection : l'écran ne fait que les refléter."""
from rest_framework.permissions import SAFE_METHODS, BasePermission


class EstAccepte(BasePermission):
    message = "Votre compte n'a pas encore été accepté par l'administrateur."

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.accepte)


class EstAdmin(BasePermission):
    message = "Cette action est réservée à l'administrateur."

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.est_admin)


class EstSoignant(BasePermission):
    message = "Cette partie est réservée aux soignants désignés."

    def has_permission(self, request, view):
        return bool(request.user.is_authenticated and request.user.est_soignant)


class LectureOuSoignant(EstAccepte):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in SAFE_METHODS or request.user.est_soignant


class LectureOuAdmin(EstAccepte):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in SAFE_METHODS or request.user.est_admin


class LectureAjoutOuAdmin(EstAccepte):
    """Tout le personnel accepté lit et ajoute ; seul l'administrateur modifie ou supprime."""

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        return request.method in (*SAFE_METHODS, "POST") or request.user.est_admin
