# Backend : tableau de bord du CMS Miséricorde Jean-Jacques Bazin

Django 5.2 + Django REST Framework. Base SQLite sur l'ordinateur, PostgreSQL en ligne.

## Démarrer (Windows, VS Code)

1. Installer **Python 3.13** : https://www.python.org/downloads/ (cocher « Add python.exe to PATH »).
2. Dans VS Code : Terminal > Nouveau terminal, choisir « Invite de commandes » (flèche à côté du +), puis :

```
cd backend
py -3.13 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py initialiser --exemples
python manage.py runserver
```

(Mac / Linux : `python3 -m venv .venv`, `source .venv/bin/activate`, `cp .env.example .env`.)

3. Laisser ce terminal ouvert et démarrer le frontend dans un deuxième terminal.

Les fois suivantes : `cd backend`, `.venv\Scripts\activate`, `python manage.py runserver`.

`initialiser` charge les services, les 48 lundis et les 4 campagnes. **Attention : `--exemples` remplace les données saisies par des exemples.** Ne pas l'utiliser une fois la vraie saisie commencée.

## Vérifier que tout va bien

`python manage.py test` doit finir par `OK`.

## Activer la connexion Gmail

1. Aller sur https://console.cloud.google.com, créer un projet.
2. Configurer l'écran de consentement OAuth (type « Externe »).
3. Créer un identifiant : « ID client OAuth », type « Application Web ».
4. Origines JavaScript autorisées : `http://localhost`, `http://localhost:5173`, puis plus tard l'adresse du site.
5. Copier l'**ID client** (pas le « code secret ») dans `.env` : `GOOGLE_CLIENT_ID=...`, puis relancer le serveur.

Le compte Google de `ADMIN_EMAIL` devient administrateur. Tous les autres restent « en attente » jusqu'à son accord.

## Avant de mettre en ligne

- [ ] `python manage.py generer_cles` : copier les deux clés dans le `.env` du serveur. Garder `CLE_CHIFFREMENT` en lieu sûr : sans elle, les fiches des patients sont illisibles pour toujours.
- [ ] `DEBUG=False`, `CONNEXION_ESSAI=False`, `ALLOWED_HOSTS`, `ORIGINES_AUTORISEES` (avec https://) et `DATABASE_URL`.
- [ ] `pip install -r requirements-prod.txt`, `migrate`, `initialiser` (sans `--exemples`), `collectstatic`, puis gunicorn (`config.wsgi`).
- [ ] HTTPS, et le site et `/api` à la même adresse.
- [ ] Sauvegarde régulière de la base **et** du dossier `media/`.
- [ ] Vrais patients : seulement après l'accord de la direction et les formalités de protection des données (loi togolaise 2019-014, IPDCP).

Ne jamais partager `.env`, `db.sqlite3` ni `media/`.
