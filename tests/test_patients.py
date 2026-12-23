from django.db import connection

from patients.models import FichePatient, LigneJournal

from .base import BaseTest

FICHE = {
    "campagne": "c1", "nom": "Exemple Awa", "telephone": "90 00 00 01", "dossier": "D-1", "orientation": "Maternité",
    "rendez_vous": "2027-03-20", "statut": "a_rappeler", "note": "", "accord": True,
}


class PatientTest(BaseTest):
    def test_accord_obligatoire(self):
        client = self.en_tant_que(self.soignant)
        self.assertEqual(client.post("/api/patients/", {**FICHE, "accord": False}).status_code, 400)
        self.assertEqual(client.post("/api/patients/", {k: v for k, v in FICHE.items() if k != "accord"}).status_code, 400)

    def test_liste_sans_nom_et_journal(self):
        client = self.en_tant_que(self.soignant)
        fiche = client.post("/api/patients/", FICHE).data
        self.assertEqual(fiche["code"], "C1-001")
        ligne = client.get("/api/patients/").data[0]
        self.assertEqual(ligne["initiales"], "E. A.")
        self.assertNotIn("nom", ligne)
        self.assertNotIn("telephone", ligne)
        self.assertEqual(client.get(f"/api/patients/{fiche['id']}/").data["nom"], "Exemple Awa")
        client.patch(f"/api/patients/{fiche['id']}/", {"statut": "en_cours"})
        self.assertEqual(
            list(LigneJournal.objects.order_by("id").values_list("action", flat=True)),
            ["a créé la fiche", "a ouvert la fiche", "a modifié la fiche"],
        )
        self.assertEqual(client.get("/api/patients/journal/").status_code, 403)
        self.assertEqual(client.delete(f"/api/patients/{fiche['id']}/").status_code, 403)
        client = self.en_tant_que(self.admin)
        self.assertEqual(client.delete(f"/api/patients/{fiche['id']}/").status_code, 204)
        self.assertEqual(client.get("/api/patients/journal/").data[0]["action"], "a supprimé la fiche")
        self.assertEqual(client.post("/api/patients/", FICHE).data["code"], "C1-002")

    def test_chiffre_dans_la_base(self):
        self.en_tant_que(self.soignant).post("/api/patients/", FICHE)
        with connection.cursor() as curseur:
            curseur.execute("SELECT nom, telephone, dossier, orientation FROM patients_fichepatient")
            brut = " ".join(curseur.fetchone())
        for secret in ["Awa", "90 00", "D-1", "Maternité"]:
            self.assertNotIn(secret, brut)
        self.assertEqual(FichePatient.objects.get().telephone, "90 00 00 01")
