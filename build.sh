#!/usr/bin/env bash
# Runs on every deploy.
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input
python manage.py createcachetable

# First deploy only: create the Super Admin from environment variables.
if [ -n "$DJANGO_SUPERUSER_USERNAME" ]; then
  python manage.py createsuperuser --no-input || true
  python manage.py shell -c "from accounts.models import User; User.objects.filter(is_superuser=True, role='').update(role='super_admin')"
fi

# Optional: fill in a demo school (only when SEED_DEMO=True is set).
if [ "$SEED_DEMO" = "True" ]; then
  python manage.py seed_demo || echo "Demo data step failed (the site still deploys)."
fi