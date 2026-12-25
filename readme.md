# Building Water Management API

Backend REST API for managing building water consumption, subscriber ledgers, treasury cash flow, tank inventory, notifications, and audit logs.

## Tech Stack

- **Framework:** Django 6.1.3, Django REST Framework
- **Database:** PostgreSQL (`psycopg[binary]`)
- **WSGI & Static Files:** Gunicorn, WhiteNoise
- **Dependency & Container Tooling:** Pipenv, Docker, Docker Compose
- **Authentication:** SimpleJWT (`ACCESS` / `REFRESH`, rotation & blacklist enabled)
- **Filtering & Docs:** `django-filter`, `drf-spectacular` (OpenAPI 3 / Swagger UI)
- **CORS & Config:** `django-cors-headers`, `python-decouple`
- **Testing & CI:** `pytest`, GitHub Actions (`.github/workflows/ci.yml`)

## Project Modules

| App | Responsibility |
| --- | --- |
| `accounts` | Custom User model (phone-based login), JWT auth, logout/blacklist, roles (`ADMIN`, `CO_ADMIN`, `SUBSCRIBER`), and subscriber profiles. |
| `meters` | Default cup pricing config, water meters, actual meter readings & estimated consumption records. |
| `billing` | Subscriber wallets (supports negative balances), payments, expenses, and building treasury summary. |
| `tanks` | Building water tank inventory tracking and manual stock updates. |
| `notifications` | Notification logs linked to consumption records with generated SMS/WhatsApp URLs and sent confirmation. |
| `audit` | Immutable audit log tracking critical administrative actions. |

## Role-Based Access Control (RBAC)

| Resource / Action | `ADMIN` | `CO_ADMIN` | `SUBSCRIBER` |
| --- | :---: | :---: | :---: |
| Create subscriber | Yes | No | No |
| List subscribers | Yes | Yes | No |
| View subscriber detail | Yes | Yes | Self only |
| Update default cup pricing (`PATCH`) | Yes | No | No |
| View pricing & last meter reading | Yes | Yes | No |
| Record consumption / payment / expense | Yes | Yes | No |
| View consumption & payment history | All | All | Self only |
| Treasury summary | Yes | Yes | No |
| Tank inventory (`GET` / `PATCH`) | Yes | Yes | No |
| Notifications (`GET` / mark sent) | Yes | Yes | No |
| Audit logs | Yes | No | No |

## Environment Variables

Copy `.env.example` to `.env` and fill in your local or production values (never commit `.env` to Git):

| Variable | Description | Default / Example |
| --- | --- | --- |
| `ENVIRONMENT` | Runtime environment (`development` / `production`) | `development` |
| `SECRET_KEY` | Strong random Django secret key | *required* |
| `DEBUG` | Must be `False` when `ENVIRONMENT=production` | `False` |
| `ALLOWED_HOSTS` | Comma-separated allowed hosts | `127.0.0.1,localhost` |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated trusted HTTPS origins (required for production admin) | `https://water-management-api.onrender.com` |
| `DB_ENGINE` | Django DB engine | `django.db.backends.postgresql` |
| `DB_NAME` | PostgreSQL database name | `water_management` |
| `DB_USER` | PostgreSQL database user | `water_user` |
| `DB_PASSWORD` | PostgreSQL user password | *required* |
| `DB_HOST` | PostgreSQL host | `127.0.0.1` |
| `DB_PORT` | PostgreSQL port | `5432` |
| `DB_CONN_MAX_AGE` | Persistent DB connection lifetime (seconds) | `60` |
| `DB_SSLMODE` | PostgreSQL SSL mode (`prefer` / `require`) | `prefer` |
| `JWT_ACCESS_TOKEN_LIFETIME_MINUTES` | Access token lifetime in minutes | `60` |
| `JWT_REFRESH_TOKEN_LIFETIME_DAYS` | Refresh token lifetime in days | `7` |
| `JWT_ROTATE_REFRESH_TOKENS` | Rotate refresh tokens on refresh | `True` |
| `JWT_BLACKLIST_AFTER_ROTATION` | Blacklist old refresh tokens after rotation | `True` |
| `CORS_ALLOWED_ORIGINS` | Comma-separated allowed frontend origins | `http://127.0.0.1:3000,http://localhost:3000` |

## Local Setup

1. **Install dependencies**
   ```bash
   pipenv install --dev
   ```
   *(Or install from your active virtual environment.)*

2. **Create PostgreSQL database and user**
   ```sql
   CREATE USER water_user WITH PASSWORD 'your-strong-password';
   CREATE DATABASE water_management OWNER water_user;
   GRANT ALL ON SCHEMA public TO water_user;
   ```

3. **Configure environment**
   ```bash
   cp .env.example .env
   # Update .env with your local database credentials and SECRET_KEY
   ```

4. **Apply migrations and run checks**
   ```bash
   python manage.py check
   python manage.py migrate
   ```

5. **Run the development server**
   ```bash
   python manage.py runserver
   ```

## Docker & CI/CD

- **Local containers:** `docker compose up --build` runs the API container with an isolated local PostgreSQL service and volume.
- **GitHub Actions CI:** `.github/workflows/ci.yml` provisions PostgreSQL, runs migrations, and executes `pytest` on pushes and pull requests to `master` / `main`.
- **Production deployment:** Deployed as a Docker Web Service on Render (`https://water-management-api.onrender.com`) connected to managed PostgreSQL on Aiven (`DB_SSLMODE=require`), with Render `Auto-Deploy` set to **After CI Checks Pass**.
- **Migrations in production:** Database migrations are not applied automatically on container boot; run `python manage.py migrate --noinput` against Aiven with production environment variables whenever new migrations are introduced.

## Rate Limiting (Throttling)

Default DRF throttle rates configured in `config/settings.py`:

- `anon`: `30/min` (unauthenticated requests)
- `user`: `120/min` (authenticated requests per user)
- `login`: `10/min` (scoped rate limit on login token endpoint)

## Testing & Schema Validation

Run the full test suite:
```bash
pytest -v
```

Validate OpenAPI schema (fails on any warning or error):
```bash
python manage.py spectacular --validate --fail-on-warn
```

Check for pending or missing migrations:
```bash
python manage.py makemigrations --check --dry-run
```

## API Documentation

- **Production (Swagger UI):** `https://water-management-api.onrender.com/api/docs/`
- **Production (Admin):** `https://water-management-api.onrender.com/admin/`
- **Local:** When running locally, interactive API documentation is served by `drf-spectacular` (`/api/schema/`, `/api/docs/`, or `/api/redoc/`).

## Database Backup (PostgreSQL)

Before running major schema upgrades in production:
```bash
pg_dump -U water_user -h 127.0.0.1 -Fc water_management > backup.dump
```