# SchoolHub - Backend

The API behind SchoolHub, a multi-school management system for primary and secondary schools in Nigeria.
One installation serves many schools. Every school only ever sees its own data.

- Frontend repo: `schoolhub-frontend` (React website that uses this API)
- Full documentation: [docs/PROJECT_DOCUMENTATION.md](docs/PROJECT_DOCUMENTATION.md)
- Backup and restore guide: [docs/BACKUP_AND_RESTORE.md](docs/BACKUP_AND_RESTORE.md)

## Stack

Django, Django REST Framework (token authentication), PostgreSQL, django-axes (login lockout),
gunicorn and WhiteNoise for production. Hosted on Render.

## Run it on your computer (Windows, PowerShell)

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create a file named `.env` in this folder (never commit it). See the settings table below for the names.
Then:

```powershell
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver 8001
```

The API is now at `http://localhost:8001/api/`.

### Demo data (fake school, for testing only)

```powershell
$env:DEMO_PASSWORD = "choose-a-password"
python manage.py seed_demo
```

This creates "Demo Academy" with an admin, two teachers, a parent and six students. The command is safe to run twice.
Usernames: `demo_admin`, `demo_teacher1`, `demo_teacher2`, `demo_parent`, `demo_student1` to `demo_student6`.

## Settings (environment variables)

| Name | What it is |
|---|---|
| `SECRET_KEY` | Django secret key. Required in production. |
| `DEBUG` | `True` on your laptop only. |
| `PRODUCTION` | `True` on Render. Turns on production hardening and JSON-only API responses. |
| `ALLOWED_HOSTS` | Hostnames the API answers to. |
| `DATABASE_URL` | Database address on Render. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | Local database settings. |
| `CORS_ALLOWED_ORIGINS` | Websites allowed to call the API (comma separated). |
| `FRONTEND_URL` | Address of the website (used in emails). |
| `TOKEN_LIFETIME_DAYS` | Login token lifetime. Default 7. |
| `EMAIL_*` | Email settings for password reset codes. |
| `DEMO_PASSWORD`, `SEED_DEMO` | Demo data password, and whether to load demo data on deploy. |
| `DJANGO_SUPERUSER_*` | Creates the platform Super Admin on deploy. |

## Tests

```powershell
python manage.py test accounts.tests_notifications accounts.tests_token_expiry academics.tests_isolation academics.tests_isolation_people academics.tests_roles --noinput
```

These check that schools cannot see each other, that roles are respected, and that tokens expire.

## Deploy

Render web service. Build command `bash build.sh`, start command `gunicorn schoolhub_backend.wsgi:application`.
Details, backups and known gaps are in the project documentation.