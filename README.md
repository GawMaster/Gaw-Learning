# Gaw Learning Hub

A web-based digital library with a local Retrieval-Augmented Generation (RAG) chatbot. Students browse and read course books; administrators manage books and accounts; the assistant answers questions from indexed PDF passages using a locally hosted LLM.

## Features

- Flask web application with session login, role-based access (student / admin) and responsive Jinja + Tailwind pages.
- MySQL catalogue with students, books, downloads, categories, chat sessions/messages and vector-chunk metadata.
- Admin CRUD for books and students, comma-separated category assignment, server-side category filtering and mobile search.
- RAG pipeline: PDF upload → chunking (1,000 characters, 200 overlap) → `nomic-embed-text` embeddings → ChromaDB → `llama3.2:1b` answers with title/page citations.
- PDF-only uploads, with a full-screen upload/indexing progress overlay and a "Read PDF" button on book detail pages.
- Dual-mode file storage: Amazon S3 when credentials are present, otherwise a local `uploads/` directory.
- Docker Compose stack with health checks: MySQL 8.0, ChromaDB, Ollama, a one-shot model download and the Flask/Gunicorn web app.

## Technology stack

| Layer | Technology |
| --- | --- |
| Web | Flask 3.1, Jinja, Tailwind CSS, JavaScript, Gunicorn |
| Relational data | MySQL 8.0, SQLAlchemy, Flask-Migrate |
| Vector data | ChromaDB, LangChain |
| AI | Ollama (`llama3.2:1b`, `nomic-embed-text`) |
| Storage | S3 or local filesystem |
| Deployment | Docker Engine / Docker Desktop with Compose v2 (Podman Compose also supported) |

The web process runs as a single Gunicorn worker with four threads and a 300-second timeout so that CPU-based model inference does not terminate the worker.

## Quick start (Docker)

```bash
# 1. Open a terminal in the project root (the folder containing docker-compose.yml)
cp .env.example .env
# 2. Start everything
docker compose up --build -d
```

Open <http://localhost:5000>. Sign in with the seeded administrator account:

- Email: `admin@library.com`
- Password: `admin123`

Change this password before allowing anyone else to use the service. Student accounts can be created from the admin panel; there is no public registration.

## Documentation

- **[SETUP_GUIDE.md](SETUP_GUIDE.md)** — hardware and software checks, platform preparation (Windows/WSL2, macOS, Linux, Podman), environment file, first-run verification, troubleshooting, maintenance and reset.

## Important setup notes

1. A `.env` file **must** exist in the project root; Compose refuses to start without it. Copy the supplied `.env.example` and review the values — the database name must remain `gaw_learning_db`.
2. The application reads `OLLAMA_BASE_URL`, `CHROMA_HOST` and `CHROMA_PORT` from the environment, so the Docker service names supplied by Compose work without editing the source. A ChromaDB service **must** be reachable; the old embedded-disk fallback has been removed.
3. The first start pulls `llama3.2:1b` and `nomic-embed-text`. The small 1B model is chosen for CPU-friendly response times. Health checks make the web service wait until the models are downloaded.
4. Ports 5000, 3306, 8000 and 11434 are published on the host. Check for conflicts before starting.
5. Only PDF files are accepted; EPUB and TXT uploads were removed because they could not be indexed.
6. This configuration is intended for a local academic demo. It uses development settings, a known seed password, no CSRF protection and no token quota; it is not production-hardened.

## Project structure

```
app.py                 Application factory, routes, auth, storage helpers
config.py              Environment-driven configuration
models.py              SQLAlchemy models
rag_indexer.py         PDF indexing, vector search and RAG chat
gawlearning.sql        MySQL schema and seed data (auto-imported on first start)
templates/ static/     Jinja templates, CSS and images
migrations/            Alembic migration environment and revisions
Dockerfile             Web application image
docker-compose.yml     Five-service stack definition with health checks
requirements.txt       Pinned Python dependencies
```
