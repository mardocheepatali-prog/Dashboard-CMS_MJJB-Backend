#!/usr/bin/env bash
# Préparation du backend sur Render, à chaque mise en ligne (remplace le Shell payant).
# Build Command : bash build.sh      Start Command : gunicorn config.wsgi
set -o errexit -o nounset -o pipefail

# Sans PostgreSQL, les données seraient perdues à chaque redémarrage du serveur.
if [ -z "${DATABASE_URL:-}" ]; then
  echo "DATABASE_URL est vide : ajoutez l'adresse de la base PostgreSQL dans Environment." >&2
  exit 1
fi

pip install -r requirements-prod.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

# Programme 2027 : seulement si la base est vide, pour ne jamais écraser de modifications.
VIDE=$(python manage.py shell -v 0 -c "from causeries.models import Service; print('non' if Service.objects.exists() else 'oui')")
if [ "$VIDE" = "oui" ]; then
  python manage.py initialiser
fi
