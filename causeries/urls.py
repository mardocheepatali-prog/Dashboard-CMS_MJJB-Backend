from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

routeur = SimpleRouter()
routeur.register("services", views.ServiceViewSet)
routeur.register("seances", views.SeanceViewSet)
routeur.register("activites", views.ActiviteViewSet)
routeur.register("campagnes", views.CampagneViewSet)
routeur.register("impact", views.ImpactViewSet)
routeur.register("temoignages", views.TemoignageViewSet)
routeur.register("photos", views.PhotoViewSet)

urlpatterns = [
    path("reglages/", views.ReglagesView.as_view()),
    path("reglages/photo/", views.PhotoCentreView.as_view()),
    path("exemples/", views.ExemplesView.as_view()),
    path("export/excel/", views.ExportExcelView.as_view()),
    *routeur.urls,
]
