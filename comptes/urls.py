from django.urls import path
from rest_framework.routers import SimpleRouter

from . import views

routeur = SimpleRouter()
routeur.register("membres", views.MembreViewSet, basename="membre")

urlpatterns = [
    path("auth/configuration/", views.ConfigurationView.as_view()),
    path("auth/google/", views.ConnexionGoogleView.as_view()),
    path("auth/essai/", views.ConnexionEssaiView.as_view()),
    path("auth/deconnexion/", views.DeconnexionView.as_view()),
    path("auth/moi/", views.MoiView.as_view()),
    *routeur.urls,
]
