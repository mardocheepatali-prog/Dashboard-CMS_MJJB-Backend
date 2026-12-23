# Consignes pour Claude Code (backend)

Django 5.2 + DRF. Le frontend React est un projet séparé qui appelle `/api/`.
L'utilisateur parle français et n'est pas développeur : expliquer simplement, étape par étape.

## Commandes (environnement .venv activé)
- `python manage.py test` : obligatoire avant de dire qu'un travail est terminé
- `python manage.py makemigrations` puis `migrate` après un changement de modèle
- `python manage.py initialiser [--exemples]` : `--exemples` REMPLACE les données saisies

## Applications
- `comptes` : utilisateurs (e-mail), connexion Google, rôles admin / soignant / agent, état attente / accepte
- `causeries` : services, séances, bilans, activités, campagnes, impact, témoignages, photos, réglages, Excel
- `patients` : fiches chiffrées et journal des consultations
- `causeries/donnees/programme_2027.json` : programme officiel, ne pas modifier sans demande
- `config/urls.py` : toutes les routes

## Règles de sécurité à ne jamais affaiblir
- Seul `ADMIN_EMAIL` est administrateur ; lui seul accepte les collègues. Aucune API ne donne le rôle admin.
- Toute vue exige un compte accepté. Un agent n'écrit que pour son service. Chaque nouvelle route a un test d'accès par rôle.
- Patients : soignant et admin seulement ; champs chiffrés ; chaque ouverture, création, modification et suppression va au journal ; jamais dans l'admin Django, l'Excel, les logs ou les messages d'erreur.
- Séances, impact, témoignages : aucun nom de participant.
- Recettes et dépenses des campagnes : admin seulement.
- Photos : servies par l'API à un compte accepté, réencodées sans EXIF, jamais par une adresse publique.
- `CONNEXION_ESSAI` ne doit fonctionner qu'avec DEBUG=True.
- Ne jamais afficher ni committer `.env`, `db.sqlite3`, `media/`. Ne pas changer `CLE_CHIFFREMENT` s'il existe des fiches.
