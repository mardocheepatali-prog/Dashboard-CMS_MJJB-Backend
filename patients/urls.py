from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

routeur = SimpleRouter()
routeur.register("patients", views.FicheViewSet, basename="patient")

urlpatterns = [path("patients/journal/", views.JournalView.as_view()), *routeur.urls]
