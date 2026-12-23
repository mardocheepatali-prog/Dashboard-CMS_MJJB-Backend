"""Programme officiel 2027 et données d'exemple pour présenter le site."""
import json
from datetime import date, timedelta
from pathlib import Path

from django.db import transaction

from .models import (
    ActiviteInterne, BilanCampagne, BilanSeance, Campagne, Photo, Reglages, ReponseImpact, Seance, Service, Temoignage,
)

PROGRAMME = Path(__file__).parent / "donnees" / "programme_2027.json"


@transaction.atomic
def charger_programme():
    """Services, 48 lundis et 4 campagnes. Peut être relancé sans créer de doublon ni effacer les bilans."""
    donnees = json.loads(PROGRAMME.read_text(encoding="utf-8"))
    for s in donnees["services"]:
        Service.objects.update_or_create(code=s["code"], defaults=s)
    for s in donnees["seances"]:
        s = {**s, "service_id": s["service"]}
        s.pop("service")
        Seance.objects.update_or_create(date=s["date"], defaults=s)
    for c in donnees["campagnes"]:
        Campagne.objects.update_or_create(code=c["code"], defaults=c)
    Reglages.lire()


@transaction.atomic
def vider():
    """Efface tout ce qui a été saisi. Le programme et les comptes restent."""
    from patients.models import FichePatient

    for photo in Photo.objects.all():
        photo.delete()
    for modele in (BilanSeance, ActiviteInterne, BilanCampagne, ReponseImpact, Temoignage, FichePatient):
        modele.objects.all().delete()
    Reglages.objects.filter(pk=1).update(exemples=False)


@transaction.atomic
def charger_exemples():
    from patients.models import FichePatient

    vider()
    totaux = [34, 28, 31, 26, 38, 24, 52, 29, 36, 33, 21, 34]
    questions = [7, 5, 6, 4, 8, 3, 9, 5, 6, 5, 2, 14]
    for i, seance in enumerate(Seance.objects.all()[: len(totaux)]):
        t = totaux[i]
        femmes, patients = round(t * 0.68), round(t * 0.6)
        BilanSeance.objects.create(
            seance=seance, total=t, patients=patients, accompagnants=t - patients, femmes=femmes, hommes=t - femmes,
            enceintes=i % 3 + 2, questions=questions[i], satisfaits=round(t * (0.82 + i % 4 * 0.03)),
            avant=[round(t * r) for r in (0.42, 0.5, 0.38)], apres=[round(t * r) for r in (0.8, 0.84, 0.71)],
        )
    for jour, service, theme, total, q in [
        ("2027-01-13", "pediatrie", "Allaitement et repas du bébé", 14, 2),
        ("2027-02-10", "hygiene", "Tri des déchets de soins", 11, 3),
        ("2027-02-24", "cpn", "Moustiquaire pendant la grossesse", 18, 4),
        ("2027-03-10", "laboratoire", "Pourquoi venir à jeun pour certains examens", 9, 5),
        ("2027-03-17", "pediatrie", "Reconnaître la déshydratation de l’enfant", 16, 6),
    ]:
        ActiviteInterne.objects.create(date=jour, service_id=service, theme=theme, total=total, questions=q)
    BilanCampagne.objects.create(
        campagne_id="c1", hommes=4, femmes=63, anormaux=5, orientes=5, vaccines=31, recettes=412000, depenses=236000
    )
    motifs = ["maladie", "depistage", "vaccin", "cpn", "carnet"]
    gestes = ["mains", "moustiquaire", "medicaments", "aucun"]
    for i in range(34):
        ReponseImpact.objects.create(
            date=date(2027, 1, 5) + timedelta(days=i * 2), motif=motifs[i % 5],
            jours=[1, 2, 5, 3][i // 5 % 4] if i % 5 == 0 else None, geste=gestes[i % 4],
        )
    Temoignage.objects.create(
        date="2027-02-18", texte="Depuis la causerie, je fais boire mon enfant dès le début de la diarrhée et je viens tout de suite."
    )
    Temoignage.objects.create(date="2027-03-09", texte="J’ai compris pourquoi on mesure ma tension à chaque visite.")
    commun = {"campagne_id": "c1", "accord": True}
    FichePatient.objects.create(
        nom="Exemple Awa", telephone="90 00 00 01", dossier="D-0001", orientation="Maternité, examen de contrôle",
        rendez_vous="2027-03-29", statut="a_rappeler", note="Premier contrôle à confirmer", **commun,
    )
    FichePatient.objects.create(
        nom="Exemple Afi", telephone="90 00 00 02", dossier="D-0002", orientation="Gynécologue, centre de référence",
        rendez_vous="2027-03-18", statut="en_cours", **commun,
    )
    Reglages.objects.filter(pk=1).update(exemples=True)
