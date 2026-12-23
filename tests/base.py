import shutil
import tempfile

from django.test import override_settings
from rest_framework.test import APITestCase

from causeries.donnees_exemple import charger_programme
from comptes.models import Membre

SEANCE_PEDIATRIE = "2027-02-15"
SEANCE_PHARMACIE = "2027-02-08"


def bilan(**changements):
    return {
        "tenue": True, "total": 40, "patients": 25, "accompagnants": 15, "hommes": 10, "femmes": 30, "enceintes": 3,
        "questions": 12, "satisfaits": 36, "avant": [10, 12, 9], "apres": [33, 35, 30], "note": "", **changements,
    }


class BaseTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        charger_programme()
        creer = Membre.objects.create_user
        cls.admin = creer("admin@test.tg", nom="Admin", role="admin", etat="accepte")
        cls.soignant = creer("soin@test.tg", nom="Soignant", role="soignant", etat="accepte", service_id="laboratoire")
        cls.agent = creer("agent@test.tg", nom="Agent", role="agent", etat="accepte", service_id="pediatrie")
        cls.attente = creer("nouveau@test.tg", nom="Nouveau")

    def setUp(self):
        self.dossier = tempfile.mkdtemp()
        reglage = override_settings(MEDIA_ROOT=self.dossier)
        reglage.enable()
        self.addCleanup(shutil.rmtree, self.dossier, ignore_errors=True)
        self.addCleanup(reglage.disable)

    def en_tant_que(self, membre):
        self.client.force_authenticate(membre)
        return self.client
