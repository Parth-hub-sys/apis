# User Item API

FastAPI CRUD service using the `user-item-db` shared database package.

## Start

```bash
uv run uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive Swagger UI.

Before starting, set `DATABASE_URL` (or the supported `Postgres_*` variables)
in `.env`. Apply the database package migrations to that same database:

```bash
cd ../databse
uv run alembic upgrade head
```

If the API uses a different `.env` file from the database repository, export
the API's `DATABASE_URL` before running Alembic so both projects use the same
database.

## Endpoints

- `GET /health`
- CRUD: `/users`
- CRUD: `/items`
- Create, list, update, and delete: `/user-items`
