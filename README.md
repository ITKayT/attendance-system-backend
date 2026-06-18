# Face Recognition Attendance System Backend

Backend for a face-recognition attendance system.

Main stack:
- FastAPI
- PostgreSQL
- Qdrant
- InsightFace `buffalo_l`
- SQLAlchemy + Alembic
- JWT auth

## Quick Start With Docker

After cloning the project, Docker and Docker Compose are enough to run the app. However, please note that the backend relies on an external AI Server for face detection and embedding. You **must** configure the connection details in the `.env` file before running the services.

1. Clone the repository and navigate to the directory:
```powershell
git clone <repo-url>
cd attendance-system
```

2. Copy the configuration template:
```powershell
Copy-Item .env.example .env
```

3. Open the newly created `.env` file and configure your external AI server host and ports:
```env
AI_SERVER_HOST=172.16.75.66
AI_SERVER_EMBED_PORT=8002
```

4. Start the services using Docker Compose:
```powershell
docker compose up -d --build
```

Docker Compose starts:
- `api`: FastAPI backend at `http://127.0.0.1:8000`
- `postgres`: PostgreSQL database `face_recognition`
- `qdrant`: vector database

When the `api` container starts, `docker-entrypoint.sh` automatically runs database migrations:
```powershell
python -m alembic upgrade head
```

With Docker, you do not need to create the database, run migrations manually, or start Qdrant manually.

## Seed Test Data

Seed data does not run with the server by default to avoid inserting test data unintentionally. Run it only when sample data is needed:

### Using Docker Compose:
```powershell
docker compose --profile seed run --rm seed
```

### Using Local Environment (Python):
Make sure your virtual environment is activated, then run:
```powershell
python scripts/seed_test_data.py
```

Then sign in with:

```text
username: admin
password: admin123
```

The seed currently creates or updates:
- admin user: `admin` / `admin123`
- employee users: `an`, `binh`, `chau` with password `employee123`
- sample employees, camera, and recognition logs
- `system_settings` from `.env` values
- `face_vectors` in PostgreSQL and corresponding 512-d points in Qdrant

`scripts/seed_test_data.py` is only a small entrypoint. The seed logic is split under `scripts/seed_data/`:
- `constants.py`: sample data and deterministic seed vectors
- `upserts.py`: idempotent PostgreSQL/Qdrant upsert helpers
- `runner.py`: seed execution order

See the detailed guide at [docs/SEED_DATA.md](docs/SEED_DATA.md).

## Check The Server

Health check:

```text
http://127.0.0.1:8000/health
```

Expected result:

```json
{"status":"ok"}
```

View backend logs:

```powershell
docker compose logs -f api
```

Stop containers:

```powershell
docker compose down
```

Rebuild after code or `.env` changes:

```powershell
docker compose up -d --build
```

## `.env` Configuration

Copy the example file before running:

```powershell
Copy-Item .env.example .env
```

In Docker Compose, key variables are overridden so containers can connect to internal services:
- `DATABASE_URL=postgresql+asyncpg://postgres:1@postgres:5432/face_recognition`
- `QDRANT_URL=http://qdrant:6333`
- `IMAGE_STORAGE_PATH=/app/storage/images`

Common variables to adjust in `.env`:
- `SECRET_KEY`
- `BACKEND_CORS_ORIGINS`
- `BACKEND_CORS_ORIGIN_REGEX`
- recognition thresholds such as `SURE_THRESHOLD`, `REVIEW_LOW`, and `GAP_MIN`

### CORS With ngrok

By default, Docker Compose allows local origins and ngrok origins matching this regex:

```env
BACKEND_CORS_ORIGIN_REGEX=https://.*\.ngrok-free\.app|https://.*\.ngrok\.app
```

To lock CORS to a specific ngrok URL, edit `.env`:

```env
BACKEND_CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173,https://your-subdomain.ngrok-free.app
BACKEND_CORS_ORIGIN_REGEX=
```

After changing `.env`, restart:

```powershell
docker compose up -d --build
```

## First Model Startup

InsightFace downloads the `buffalo_l` model on first startup. This means:
- the machine needs internet access
- the first startup can be slower than usual
- the model is cached in the Docker volume `insightface_cache`, so later startups are faster

## Runtime Storage

Runtime images are stored in the Docker volume `app_images`, mounted inside the container at:

```text
/app/storage/images
```

Image groups:
- `recognition_logs`
- `vector_sources`
- `unknown_queue`
- `avatars`

Runtime image directories must not be committed to git.

## Required Files In Git

When someone pulls the repo, these files must already exist:
- `requirements.txt`
- `alembic.ini`
- `db/migrations/env.py`
- all files under `db/migrations/versions/`
- `main.py`
- `.env.example`
- `Dockerfile`
- `docker-compose.yml`
- `docker-entrypoint.sh`
- `scripts/bootstrap_admin.py`
- `scripts/seed_test_data.py`
- all files under `scripts/seed_data/`

These ignored files and directories are intentionally ignored:
- `.env`
- `.venv/`
- `storage/images/`
- `__pycache__/`

## Local Run Without Docker

Docker is the recommended path. Run locally only when you need to debug Python directly on the host machine.

Local requirements:
- Python `3.11+`
- PostgreSQL running (configure access credentials in `.env`)
- Qdrant running (see run command below)
- Access to an external AI server (configure `AI_SERVER_HOST` in `.env`)

Basic commands:

1. Create and activate a virtual environment:
```powershell
python -m venv .venv
.\.venv\Scripts\activate
```

2. Install dependencies:
```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

3. Copy configuration and update environment variables:
```powershell
Copy-Item .env.example .env
# Open the .env file and update DATABASE_URL, QDRANT_URL, and AI_SERVER_HOST/PORT
```

4. Run database migrations:
```powershell
python -m alembic upgrade head
```

5. Bootstrap a new admin user (if not running the seed script):
```powershell
python scripts/bootstrap_admin.py --username admin --password admin123 --email admin@gmail.com
```

6. Start the development server:
```powershell
$env:PYTHONIOENCODING='utf-8'
uvicorn main:app --reload
```

To run local Qdrant with Docker:

```powershell
docker run -d --name qdrant -p 6333:6333 qdrant/qdrant
```

## Verify Setup

After starting the server (either via Docker or Local), you can test if the backend API is working and successfully communicating with the external AI Server.

Ensure you have a test face image (e.g., `face.jpg`), then run the recognition test script:

```powershell
python scripts/test_recognition_api.py --image path/to/your/face.jpg
```

If successful, the API will return a JSON response containing the detected face metadata, confidence levels, or matching labels.

## Repository Documentation

- [docs/STRUCTURE.md](docs/STRUCTURE.md): project structure
- [docs/SEED_DATA.md](docs/SEED_DATA.md): test data seed guide
- [docs/DB_SCHEMA.md](docs/DB_SCHEMA.md): current database schema
- [docs/API_DOC.md](docs/API_DOC.md): API contract for the frontend
- [docs/FE_guide.md](docs/FE_guide.md): frontend implementation guide

## Before Pushing

Before pushing for others to pull:
- do not commit `.env`
- do not commit `.venv/`
- do not commit `storage/images/`
- commit new migration files under `db/migrations/versions/`
- commit Docker config changes when startup or seed behavior changes
