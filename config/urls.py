from django.conf import settings
from django.contrib import admin
from django.http import Http404, HttpResponseRedirect
from django.urls import include, path


def vers_le_site(request):
    """L'adresse principale du backend n'a pas de page : elle renvoie vers le site (1re adresse d'ORIGINES_AUTORISEES)."""
    if not settings.CSRF_TRUSTED_ORIGINS:
        raise Http404
    return HttpResponseRedirect(settings.CSRF_TRUSTED_ORIGINS[0])


urlpatterns = [
    path("", vers_le_site),
    path("admin/", admin.site.urls),
    path("api/", include("comptes.urls")),
    path("api/", include("causeries.urls")),
    path("api/", include("patients.urls")),
]
