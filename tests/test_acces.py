from unittest.mock import patch

from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient

from comptes.models import Membre

from .base import BaseTest

ROUTES = [
    "services", "seances", "activites", "campagnes", "impact", "temoignages", "photos", "reglages", "export/excel",
    "patients", "patients/journal", "membres",
]


class AccesTest(BaseTest):
    def test_sans_connexion_tout_est_ferme(self):
        for route in ROUTES:
            self.assertEqual(self.client.get(f"/api/{route}/").status_code, 401, route)

    def test_en_attente_tout_est_ferme(self):
        client = self.en_tant_que(self.attente)
        for route in ROUTES:
            self.assertEqual(client.get(f"/api/{route}/").status_code, 403, route)
        self.assertEqual(client.get("/api/auth/moi/").data["etat"], "attente")

    def test_agent_ne_voit_ni_patients_ni_equipe(self):
        client = self.en_tant_que(self.agent)
        for route in ["patients", "patients/journal", "membres"]:
            self.assertEqual(client.get(f"/api/{route}/").status_code, 403, route)

    def test_admin_accepte_puis_retire(self):
        client = self.en_tant_que(self.admin)
        url = f"/api/membres/{self.attente.pk}/"
        self.assertEqual(client.patch(url, {"etat": "accepte"}).status_code, 400)  # service manquant
        self.assertEqual(client.patch(url, {"etat": "accepte", "service": "cpn", "role": "admin"}).status_code, 400)
        self.assertEqual(client.patch(url, {"etat": "accepte", "service": "cpn"}).status_code, 200)
        self.attente.refresh_from_db()
        self.assertEqual(self.en_tant_que(self.attente).get("/api/seances/").status_code, 200)
        self.assertEqual(self.en_tant_que(self.admin).delete(url).status_code, 204)

    def test_personne_ne_change_son_propre_role(self):
        client = self.en_tant_que(self.agent)
        self.assertEqual(client.patch(f"/api/membres/{self.agent.pk}/", {"role": "soignant"}).status_code, 403)


@override_settings(GOOGLE_CLIENT_ID="client-test", ADMIN_EMAIL="chef@gmail.com")
class ConnexionTest(BaseTest):
    def setUp(self):
        super().setUp()
        cache.clear()

    def google(self, email, client=None, verifie=True):
        with patch("comptes.views.id_token.verify_oauth2_token") as verifier:
            verifier.return_value = {"email": email, "email_verified": verifie, "name": "Test"}
            return (client or self.client).post("/api/auth/google/", {"credential": "x"})

    def test_nouveau_compte_en_attente(self):
        self.assertEqual(self.google("collegue@gmail.com").data["etat"], "attente")
        self.assertEqual(self.client.get("/api/auth/moi/").status_code, 200)
        self.assertEqual(self.client.get("/api/seances/").status_code, 403)

    def test_seule_l_adresse_prevue_devient_admin(self):
        self.assertEqual(self.google("Chef@gmail.com").data["role"], "admin")
        self.assertEqual(self.google("autre@gmail.com").data["role"], "agent")

    def test_adresse_non_verifiee_ou_faux_jeton(self):
        self.assertIn(self.google("chef@gmail.com", verifie=False).status_code, (401, 403))
        self.assertIn(self.client.post("/api/auth/google/", {"credential": "faux"}).status_code, (401, 403))
        self.assertFalse(Membre.objects.filter(email="chef@gmail.com").exists())

    def test_csrf_exige(self):
        client = APIClient(enforce_csrf_checks=True)
        self.assertEqual(self.google("collegue@gmail.com", client).status_code, 403)

    def test_connexion_essai_fermee_par_defaut(self):
        with override_settings(CONNEXION_ESSAI=False):
            self.assertEqual(self.client.post("/api/auth/essai/", {"compte": "admin"}).status_code, 404)
        with override_settings(CONNEXION_ESSAI=True):
            self.assertEqual(self.client.post("/api/auth/essai/", {"compte": "agent"}).data["service"], "pediatrie")

    def test_retrait_ferme_la_session(self):
        self.google("collegue@gmail.com")
        Membre.objects.get(email="collegue@gmail.com").delete()
        self.assertEqual(self.client.get("/api/auth/moi/").status_code, 401)


class RedirectionTest(BaseTest):
    @override_settings(CSRF_TRUSTED_ORIGINS=["https://site.exemple.test", "http://localhost:5173"])
    def test_adresse_principale_renvoie_vers_le_site_pour_tous(self):
        for client in [self.client, *map(self.en_tant_que, [self.attente, self.agent, self.soignant, self.admin])]:
            reponse = client.get("/?suite=https://autre.test")
            self.assertEqual((reponse.status_code, reponse["Location"]), (302, "https://site.exemple.test"))

    @override_settings(CSRF_TRUSTED_ORIGINS=[])
    def test_sans_site_configure(self):
        self.assertEqual(self.client.get("/").status_code, 404)

    def test_les_autres_adresses_ne_redirigent_pas(self):
        self.assertEqual(self.client.get("/inconnue/").status_code, 404)
        self.assertEqual(self.client.get("/api/seances/").status_code, 401)
