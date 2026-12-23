from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from openpyxl import load_workbook
from PIL import Image

from causeries.models import BilanSeance, Photo, Seance, Service

from .base import SEANCE_PEDIATRIE, SEANCE_PHARMACIE, BaseTest, bilan


def image(format="JPEG", gps=False):
    sortie, img = BytesIO(), Image.new("RGB", (2400, 1200), "green")
    exif = img.getexif()
    if gps:
        exif[0x010F] = "MARQUE-SECRETE"
    img.save(sortie, format, exif=exif)
    return SimpleUploadedFile("photo.jpg", sortie.getvalue(), "image/jpeg")


class ProgrammeTest(BaseTest):
    def test_calendrier(self):
        seances = list(Seance.objects.all())
        self.assertEqual((len(seances), Service.objects.count()), (48, 10))
        self.assertTrue(all(s.date.weekday() == 0 for s in seances))
        for a, b in zip(seances, seances[1:]):
            self.assertNotEqual(a.service_id, b.service_id)
            self.assertNotEqual({a.service_id, b.service_id}, {"vaccination", "hygiene"})


class SeanceTest(BaseTest):
    url = f"/api/seances/{SEANCE_PEDIATRIE}/bilan/"

    def test_saisie_et_correction(self):
        client = self.en_tant_que(self.agent)
        self.assertEqual(client.put(self.url, bilan()).data["bilan"]["total"], 40)
        client.put(self.url, bilan(questions=5))
        self.assertEqual(BilanSeance.objects.get().questions, 5)
        self.assertEqual(client.delete(self.url).status_code, 204)

    def test_autre_service_refuse(self):
        client = self.en_tant_que(self.agent)
        self.assertEqual(client.put(f"/api/seances/{SEANCE_PHARMACIE}/bilan/", bilan()).status_code, 403)
        self.assertEqual(self.en_tant_que(self.soignant).put(self.url, bilan()).status_code, 403)
        self.assertEqual(self.en_tant_que(self.admin).put(self.url, bilan()).status_code, 200)

    def test_incoherences(self):
        client = self.en_tant_que(self.agent)
        for faux in [
            {"accompagnants": 14}, {"hommes": 11}, {"enceintes": 31}, {"questions": 41}, {"satisfaits": 41},
            {"apres": [41, 0, 0]}, {"avant": [1, 2]}, {"total": -1}, {"avant": []},
        ]:
            self.assertEqual(client.put(self.url, bilan(**faux)).status_code, 400, faux)
        incomplet = bilan()
        incomplet.pop("satisfaits")
        self.assertEqual(client.put(self.url, incomplet).status_code, 400)

    def test_annulation(self):
        client = self.en_tant_que(self.agent)
        self.assertEqual(client.put(self.url, {"tenue": False}).status_code, 400)
        self.assertEqual(client.put(self.url, bilan(tenue=False, motif="Pluie")).data["bilan"]["total"], 0)


class AutresSaisiesTest(BaseTest):
    def test_activite_de_son_service(self):
        client = self.en_tant_que(self.agent)
        donnees = {"date": "2027-01-13", "service": "pediatrie", "theme": "Allaitement", "total": 10, "questions": 2}
        activite = client.post("/api/activites/", donnees)
        self.assertEqual(activite.status_code, 201)
        self.assertEqual(client.post("/api/activites/", {**donnees, "service": "cpn"}).status_code, 400)
        self.assertEqual(client.post("/api/activites/", {**donnees, "questions": 11}).status_code, 400)
        url = f"/api/activites/{activite.data['id']}/"
        self.assertEqual(self.en_tant_que(self.soignant).delete(url).status_code, 403)
        self.assertEqual(self.en_tant_que(self.agent).delete(url).status_code, 204)

    def test_argent_reserve_a_l_admin(self):
        chiffres = {"hommes": 4, "femmes": 60, "anormaux": 5, "orientes": 5, "vaccines": 30}
        url = "/api/campagnes/c1/bilan/"
        self.assertEqual(self.en_tant_que(self.agent).put(url, chiffres).status_code, 403)
        self.en_tant_que(self.admin).put(url, {**chiffres, "recettes": 400000, "depenses": 200000})
        client = self.en_tant_que(self.soignant)
        reponse = client.put(url, {**chiffres, "femmes": 61, "recettes": 1})
        self.assertNotIn("recettes", reponse.data["bilan"])
        self.assertNotIn("recettes", client.get("/api/campagnes/").data[0]["bilan"])
        final = self.en_tant_que(self.admin).get("/api/campagnes/").data[0]["bilan"]
        self.assertEqual((final["femmes"], final["recettes"]), (61, 400000))
        self.assertEqual(client.put(url, {**chiffres, "anormaux": 65}).status_code, 400)

    def test_impact_et_temoignage(self):
        client = self.en_tant_que(self.agent)
        self.assertEqual(client.post("/api/impact/", {"motif": "maladie", "geste": "mains"}).status_code, 400)
        r = client.post("/api/impact/", {"motif": "vaccin", "geste": "mains", "jours": 3})
        self.assertEqual((r.status_code, r.data["jours"]), (201, None))
        self.assertEqual(client.delete(f"/api/impact/{r.data['id']}/").status_code, 403)
        self.assertEqual(client.post("/api/temoignages/", {"texte": "x" * 401}).status_code, 400)
        self.assertEqual(client.post("/api/temoignages/", {"texte": "Merci"}).status_code, 201)

    def test_reglages_et_exemples(self):
        client = self.en_tant_que(self.agent)
        self.assertEqual(client.patch("/api/reglages/", {"couleurs": "bleu"}).status_code, 403)
        self.assertEqual(client.post("/api/exemples/").status_code, 403)
        client = self.en_tant_que(self.admin)
        self.assertEqual(client.patch("/api/reglages/", {"couleurs": "bleu"}).data["couleurs"], "bleu")
        client.post("/api/exemples/")
        self.assertEqual(BilanSeance.objects.count(), 12)
        client.delete("/api/exemples/")
        self.assertEqual((BilanSeance.objects.count(), Seance.objects.count()), (0, 48))

    def test_excel(self):
        self.en_tant_que(self.agent).put(f"/api/seances/{SEANCE_PEDIATRIE}/bilan/", bilan(note="=1+1"))
        classeur = load_workbook(BytesIO(self.client.get("/api/export/excel/").content))
        self.assertNotIn("Recettes", [c.value for c in classeur["Campagnes"][1]])
        note = classeur["Séances"].cell(row=8, column=16)
        self.assertEqual((note.value, note.data_type), ("=1+1", "s"))


class PhotoTest(BaseTest):
    def ajouter(self, client, fichier=None, **cible):
        return client.post("/api/photos/", {"image": fichier or image(), **(cible or {"seance": SEANCE_PEDIATRIE})}, format="multipart")

    def test_ajout_nettoyage_et_limite(self):
        client = self.en_tant_que(self.agent)
        reponse = self.ajouter(client, image(gps=True))
        self.assertEqual(reponse.status_code, 201)
        contenu = b"".join(client.get(reponse.data["url"]).streaming_content)
        self.assertNotIn(b"MARQUE-SECRETE", contenu)
        self.assertEqual(Image.open(BytesIO(contenu)).size, (1600, 800))
        for _ in range(3):
            self.ajouter(client)
        self.assertEqual(self.ajouter(client).status_code, 400)
        self.assertEqual(len(client.get(f"/api/photos/?seance={SEANCE_PEDIATRIE}").data), 4)
        fichier = Photo.objects.first().image
        client.delete(f"/api/photos/{Photo.objects.first().pk}/")
        self.assertFalse(fichier.storage.exists(fichier.name))

    def test_refus(self):
        client = self.en_tant_que(self.agent)
        self.assertEqual(self.ajouter(client, seance=SEANCE_PHARMACIE).status_code, 403)
        self.assertEqual(self.ajouter(client, campagne="c1").status_code, 403)
        self.assertEqual(self.ajouter(client, SimpleUploadedFile("a.jpg", b"<script>", "image/jpeg")).status_code, 400)
        self.assertEqual(client.get("/api/photos/?seance=2027-99-99").status_code, 400)
        url = self.ajouter(client).data["url"]
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get(url).status_code, 401)
