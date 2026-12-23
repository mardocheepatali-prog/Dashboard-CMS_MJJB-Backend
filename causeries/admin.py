from django.contrib import admin

from .models import ActiviteInterne, Campagne, Seance, Service


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ["nom", "nom_court", "couleur", "ordre"]


@admin.register(Seance)
class SeanceAdmin(admin.ModelAdmin):
    """Pour corriger un thème, une date ou un service du calendrier."""

    list_display = ["date", "theme", "service"]
    list_filter = ["service"]
    date_hierarchy = "date"


@admin.register(Campagne)
class CampagneAdmin(admin.ModelAdmin):
    list_display = ["date", "titre"]


@admin.register(ActiviteInterne)
class ActiviteAdmin(admin.ModelAdmin):
    list_display = ["date", "service", "theme", "total"]
