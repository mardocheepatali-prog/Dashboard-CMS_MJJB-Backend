from django.contrib import admin

from .models import Membre


@admin.register(Membre)
class MembreAdmin(admin.ModelAdmin):
    list_display = ["nom", "email", "role", "service", "etat"]
    list_filter = ["etat", "role", "service"]
    search_fields = ["nom", "email"]
    exclude = ["password", "groups", "user_permissions"]
