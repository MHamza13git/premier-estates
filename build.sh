#!/usr/bin/env bash
# Render build script: install, collect static files, migrate, load demo data.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
# Fresh fake demo data on every deploy (the free disk is not persistent).
python manage.py seed_data --flush
