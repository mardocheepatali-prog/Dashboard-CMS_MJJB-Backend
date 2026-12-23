"""Toutes les données dans un classeur Excel. Les fiches des patients n'y sont jamais."""
from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import ActiviteInterne, Campagne, ReponseImpact, Seance


def _feuille(classeur, titre, entetes, lignes):
    feuille = classeur.create_sheet(titre)
    for ligne in [entetes, *lignes]:
        feuille.append([None] * len(entetes))
        for colonne, valeur in enumerate(ligne, 1):
            case = feuille.cell(row=feuille.max_row, column=colonne)
            case.value = valeur
            if isinstance(valeur, str):
                case.data_type = "s"  # un texte qui commence par « = » ne devient jamais une formule
    for case in feuille[1]:
        case.font = Font(bold=True, color="FFFFFF")
        case.fill = PatternFill("solid", fgColor="0B4A38")
    for i, entete in enumerate(entetes, 1):
        largeur = max([len(entete), *(len(str(ligne[i - 1] or "")) for ligne in lignes)])
        feuille.column_dimensions[get_column_letter(i)].width = min(50, largeur + 3)
    feuille.freeze_panes = "A2"


def classeur_complet(membre):
    classeur = Workbook()
    classeur.remove(classeur.active)
    lignes = []
    for s in Seance.objects.select_related("service", "bilan"):
        b = getattr(s, "bilan", None)
        debut = [s.date, s.theme, s.service.nom]
        if b is None:
            lignes.append(debut + [None] * 13)
        elif not b.tenue:
            lignes.append(debut + ["Non", b.motif] + [None] * 10 + [b.note])
        else:
            lignes.append(debut + [
                "Oui", None, b.total, b.patients, b.accompagnants, b.hommes, b.femmes, b.enceintes, b.questions,
                sum(b.avant), sum(b.apres), b.satisfaits, b.note,
            ])
    _feuille(classeur, "Séances", [
        "Date", "Thème", "Service", "Tenue", "Motif", "Participants", "Patients", "Accompagnants", "Hommes", "Femmes",
        "Femmes enceintes", "Ont posé une question", "Bonnes réponses avant", "Bonnes réponses après", "Satisfaits", "Remarque",
    ], lignes)
    _feuille(classeur, "Activités internes", ["Date", "Service", "Thème", "Participants", "Ont posé une question", "Remarque"], [
        [a.date, a.service.nom, a.theme, a.total, a.questions, a.note]
        for a in ActiviteInterne.objects.select_related("service")
    ])
    champs = ["hommes", "femmes", "anormaux", "orientes", "vaccines"] + (["recettes", "depenses"] if membre.est_admin else [])
    titres = ["Hommes", "Femmes", "Résultats anormaux", "Orientées", "Vaccinées", "Recettes", "Dépenses"][: len(champs)]
    _feuille(classeur, "Campagnes", ["Date", "Campagne", *titres], [
        [c.date, c.titre, *(getattr(getattr(c, "bilan", None), f, None) for f in champs)]
        for c in Campagne.objects.select_related("bilan")
    ])
    _feuille(classeur, "Impact", ["Date", "Motif", "Jours de maladie", "Geste changé"], [
        [r.date, r.get_motif_display(), r.jours, r.get_geste_display()] for r in ReponseImpact.objects.all()
    ])
    sortie = BytesIO()
    classeur.save(sortie)
    return sortie.getvalue()
