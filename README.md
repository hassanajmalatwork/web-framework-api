# fastapi-mysql-docker

A small, production-shaped REST API that demonstrates a clean FastAPI + MySQL
+ Docker stack. It exposes a tasks resource (create / list / get / delete),
runs against MySQL via SQLAlchemy ORM, and ships with a `docker-compose.yml`
that brings up both the API and the database with one command.

It is intentionally compact so the moving parts are easy to follow — useful
as a starting template or a portfolio reference.

## Highlights

- **FastAPI** with automatic OpenAPI docs at `/docs` and `/redoc`
- **SQLAlchemy 2.x** ORM with typed `Mapped[...]` columns
- **MySQL 8** via the pure-Python `PyMySQL` driver (no compilation step)
- **Pydantic v2 settings** — every secret comes from environment variables
- **docker-compose** that wires API → DB with health checks and `depends_on: service_healthy`
- **Automatic schema creation on startup**, with a retry loop for the
  "MySQL container still warming up" case
- **pytest + TestClient** suite that runs entirely against an in-memory
  SQLite database, so it doesn't need MySQL to execute
- **No hard-coded secrets** — `.env` drives everything

## Project layout

```
fastapi-mysql-docker/
├── app/
│   ├── __init__.py
│   ├── main.py             # FastAPI app, lifespan, /health, /
│   ├── config.py           # Pydantic-settings, env-driven
│   ├── database.py         # SQLAlchemy engine, Base, get_db, init_db
│   ├── models.py           # Task ORM model
│   ├── schemas.py          # Pydantic request/response schemas
│   ├── crud.py             # Database operations
│   └── routers/
│       ├── __init__.py
│       └── tasks.py        # /tasks endpoints
├── tests/
│   ├── conftest.py         # SQLite test fixtures + get_db override
│   ├── test_config.py
│   ├── test_health.py
│   └── test_tasks.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml
├── .env.example
└── README.md
```

---

## Run it with Docker (recommended)

This is the one-command path.

```bash
cp .env.example .env             # edit if you want different credentials
docker compose up --build
```

The compose file starts two services:

| Service | Image | Port (host:container) | Notes |
|---|---|---|---|
| `db` | `mysql:8.0` | `3306:3306` | Persists data in the `mysql_data` named volume; uses `mysqladmin ping` as its healthcheck. |
| `api` | built from this repo | `8000:8000` | Waits for `db` to be **healthy** (not just started) before booting. |

Once both containers are up, open:

- API docs (Swagger): <http://localhost:8000/docs>
- API docs (ReDoc): <http://localhost:8000/redoc>
- Health: <http://localhost:8000/health>

Stop with `Ctrl-C`, or `docker compose down`. Add `-v` to also delete the
MySQL volume.

### Customizing ports / credentials

Every value the API and MySQL care about is driven by environment variables.
Edit `.env` before running `docker compose up`:

```ini
API_PUBLIC_PORT=8000              # host-side port for the API
MYSQL_PUBLIC_PORT=3306            # host-side port for MySQL

MYSQL_USER=tasks_user
MYSQL_PASSWORD=change_me
MYSQL_DATABASE=tasks
MYSQL_ROOT_PASSWORD=change_me_root
```

The API reads `MYSQL_HOST=db` from compose and builds the SQLAlchemy URL
internally — you don't need to set `DATABASE_URL` unless you want to point
at a fully external database.

---

## Run it locally (without Docker)

You need Python **3.10+** and a reachable MySQL instance (a containerized
MySQL is fine — just run `docker compose up db` and skip the API service).

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .                   # optional, only if you want the package importable

cp .env.example .env
# edit .env: set MYSQL_HOST=localhost (or 127.0.0.1) instead of "db"

uvicorn app.main:app --reload
```

The first request triggers the `lifespan` callback, which:

1. Pings MySQL (with retries — handy when the container is still warming up).
2. Creates the `tasks` table if it does not exist.

If MySQL isn't reachable after ~30 seconds of retries, the API fails to start
with a clear error.

### Local-only override: SQLite

If you just want to poke at the API without MySQL, set `DATABASE_URL` and
skip the MySQL settings entirely:

```bash
DATABASE_URL=sqlite:///./dev.db uvicorn app.main:app --reload
```

---

## API reference

Base URL: `http://localhost:8000`

| Method | Path | Description | Status codes |
|---|---|---|---|
| `GET` | `/` | Redirects to `/docs` | 307 |
| `GET` | `/health` | Lightweight liveness probe | 200 |
| `POST` | `/tasks` | Create a task | 201, 422 |
| `GET` | `/tasks` | List tasks (newest first, paginated) | 200, 422 |
| `GET` | `/tasks/{id}` | Retrieve a single task | 200, 404 |
| `DELETE` | `/tasks/{id}` | Delete a task | 204, 404 |

### Schemas

`Task` (response):

```json
{
  "id": 1,
  "title": "Write tests",
  "description": "Cover the happy paths.",
  "completed": false,
  "created_at": "2026-05-13T10:00:00"
}
```

`TaskCreate` (request body for `POST /tasks`):

| Field | Type | Required | Constraints |
|---|---|---|---|
| `title` | string | ✓ | 1–255 characters |
| `description` | string | — | up to 2000 characters; default `""` |
| `completed` | boolean | — | default `false` |

### Pagination

`GET /tasks` accepts:

- `skip` — non-negative integer offset (default `0`)
- `limit` — between 1 and 500 (default `100`)

Tasks are returned in **descending order by id**.

### Curl examples

```bash
# Create
curl -s -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -d '{"title":"Write README","description":"Make it readable","completed":false}'

# List
curl -s http://localhost:8000/tasks | jq

# Get one
curl -s http://localhost:8000/tasks/1 | jq

# Delete
curl -i -X DELETE http://localhost:8000/tasks/1
```

---

## Configuration reference

Every variable below has a sensible default in `app/config.py`, and can be
overridden either via the process environment or a `.env` file in the working
directory.

| Variable | Default | Description |
|---|---|---|
| `API_HOST` | `0.0.0.0` | Uvicorn bind host (used by the Docker `CMD`). |
| `API_PORT` | `8000` | Uvicorn bind port (used by the Docker `CMD`). |
| `LOG_LEVEL` | `info` | Uvicorn log level. |
| `MYSQL_HOST` | `localhost` | DB hostname. Compose sets this to `db`. |
| `MYSQL_PORT` | `3306` | DB port. |
| `MYSQL_USER` | `tasks_user` | DB user. |
| `MYSQL_PASSWORD` | `change_me` | DB password. **Override in production.** |
| `MYSQL_DATABASE` | `tasks` | DB name. |
| `DATABASE_URL` | _(unset)_ | If set, overrides the MySQL vars entirely (e.g. `sqlite:///./dev.db`). |

Compose-only:

| Variable | Default | Description |
|---|---|---|
| `MYSQL_ROOT_PASSWORD` | `change_me_root` | Root password for the MySQL container. |
| `API_PUBLIC_PORT` | `8000` | Host-side port the API is published on. |
| `MYSQL_PUBLIC_PORT` | `3306` | Host-side port MySQL is published on. |

There are no hard-coded credentials anywhere in the code.

---

## Tests

The test suite swaps the SQLAlchemy `get_db` dependency for an **in-memory
SQLite** session, so it doesn't need a running MySQL instance.

```bash
pip install -e ".[dev]"
pytest
```

What's covered:

- `tests/test_health.py` — `/health` and the `/ → /docs` redirect.
- `tests/test_tasks.py` — create / list / get / delete, validation errors,
  pagination, ordering, and 404s.
- `tests/test_config.py` — DSN construction and `DATABASE_URL` override.

Run with coverage:

```bash
pytest --cov=app --cov-report=term-missing
```

---

## Production notes

This is a portfolio-shaped sample, not a hardened deployment. If you adapt it:

- Replace the in-process schema creation (`Base.metadata.create_all`) with
  **Alembic** migrations once the schema is non-trivial.
- Run the container behind a real ASGI server / process manager (Gunicorn
  + Uvicorn workers, or a Kubernetes deployment) rather than a single
  `uvicorn` process.
- Move secrets out of `.env` and into a secret manager.
- Add auth (FastAPI's `Depends` makes this clean — JWT, OAuth2 bearer, or
  an API-key header).
- Add structured logging (e.g. `structlog`) and a request-id middleware.

## License

MIT.
