#!/usr/bin/env bash
# Arranque para Render: garantiza migraciones, estáticos y datos demo en cada arranque.
set -e
# Prepara la base arbnb_villa dentro de la instancia Postgres (solo si POSTGRES_MASTER_URL existe)
python manage.py prepara_postgres || echo "aviso: prepara_postgres no pudo correr; continúo"
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py seed_demo
exec gunicorn villaallende.wsgi:application --bind 0.0.0.0:$PORT
