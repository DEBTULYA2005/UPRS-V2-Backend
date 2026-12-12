# UPRS V2 Backend

Django REST Framework backend for the Universal Recommendation System V2. This version extends the supplied UPRS backend and retains the existing `Client` model as the registered application entity and the original Lesson 6 recommendation implementation.

## Local setup

Python 3.13 is recommended.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The example environment uses SQLite for quick local setup. Use PostgreSQL for staging/production. Generate a strong `SECRET_KEY` before deployment.

## Demo seed

```bash
python manage.py seed_demo_data
```

Creates a demo organization with Fashion, Learning and Cinema applications, sample schemas, catalogues and interaction history. It prints each newly created application's API key once. Save those keys in the matching demo proxy `.env` files. Default demo owner: `demo@uprs.local` / `ChangeMe-12345!`; override with `--email` and `--password`. Change this password outside a disposable local environment.

## Routes

- `GET /api/health/` — public health check.
- `/api/v1/auth/*`, `/api/v1/organizations/*`, `/api/v1/applications/*` — dashboard JWT APIs.
- `/api/v1/schema-templates/`, `/api/v1/applications/{id}/schemas/*` — schema management.
- `/api/v1/applications/{id}/content/*`, `/analytics/*`, `/interactions/`, `/recommendations/test/` — dashboard-scoped APIs.
- `/api/v1/content/*`, `/api/v1/events/*`, `/api/v1/recommendations/*` — external application APIs using `X-API-Key`.
- Existing `/api/content/`, `/api/events/`, `/api/recommendations/` routes remain for compatibility.
- Swagger `/api/docs/`; ReDoc `/api/redoc/`.

## Recommendation engine

The existing Lesson 6 engine remains in `recommendation_engine/engine.py`; the untouched reference is in `recommendation_engine/reference/lesson6_original.py`. Existing 0.8 personalization / 0.2 popularity blend and event weights (view=1, search=2, like=3, save=4) remain. Active searchable metadata fields from an application's published schema are appended to the existing description text feature using repeated tokens as an approximate field-weighting method. Applications without an active schema retain the original title/category/description text.

## Migration note

Migration `clients.0002_client_organization_and_keys` adds organization ownership, application metadata and API key history. Existing client rows are attached to generated legacy organizations without deleting existing application content or interaction records. Back up any hosted database before migrating. The generated `uprs-legacy-owner` is an unusable-password superuser for administrative ownership of pre-existing client records; set up a proper platform administrator and transfer legacy organization ownership before exposing the dashboard to production users.

## Important implementation status

See `../documentation/BUILD_STATUS.md` for implemented functionality and unverified or pending production items. Django migrations/runtime tests have not been executed in the build environment because Django dependencies could not be installed there. Run `python manage.py check`, `python manage.py makemigrations --check --dry-run`, migrations and tests in a Python 3.13 environment before deployment.
