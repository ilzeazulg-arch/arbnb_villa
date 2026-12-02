#!/usr/bin/env bash
# Arranque para Render: garantiza migraciones, estáticos y datos demo en cada arranque.
set -e
python manage.py migrate --noinput
python manage.py collectstatic --noinput
python manage.py seed_demo
exec gunicorn villaallende.wsgi:application --bind 0.0.0.0:$PORT
