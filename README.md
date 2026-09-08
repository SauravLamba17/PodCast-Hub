# 🎙️ Podcast Hub (v2.0.0)

> A modern, high-performance, asynchronous full-stack Podcast Aggregator and Streaming Platform with a dynamic 3D scrollable interactive experience.

Built with **FastAPI**, **SQLModel**, **aiosqlite**, **Three.js WebGL**, and a custom **Non-Blocking RSS Ingestion Engine**.

---

## 🌟 Key Highlights & Features

- **⚡ Enterprise Async Architecture:** Fully asynchronous API endpoints and database operations using `SQLModel` + `aiosqlite` with zero thread-blocking.
- **✨ 3D Scrollable Interactive Story (`/landing`):** A WebGL-powered 3D particle soundwave tunnel rendered via Three.js that dynamically propels forward, transforms, and accelerates as the user scrolls.
- **🔍 Apple iTunes Global Discovery:** Instant concurrent searching across millions of global podcasts with automatic feed URL resolution (`asyncio.gather`).
- **🔄 Smart RSS Ingestion with ETag Caching:** Background XML feed parsing (`asyncio.to_thread`) with HTTP `304 Not Modified` conditional caching and GUID duplicate prevention.
- **🎵 Global Persistent Audio Player:** Fixed bottom audio bar with play/pause, seek (±15s), variable playback rates (0.75x–2.0x), volume memory, and continuous playback across page navigations.
- **🔎 Database-Level Search:** Fast full search (`ILIKE` filtering) over episode titles and descriptions without in-memory Python iteration.
- **📦 Production Ready:** Multi-stage `Dockerfile`, `docker-compose.yml`, automated `pytest` test suite, and GitHub Actions CI workflow.

---

## 🏗️ Architecture & Directory Structure

```text
PodCast-Hub/
├── app/
│   ├── main.py                  # FastAPI app factory, lifespan & middleware
│   ├── core/
│   │   ├── config.py            # Pydantic Settings & environment variables
│   │   ├── database.py          # Async engine, session dependency & DB init
│   │   └── logging.py           # Structured logging setup
│   ├── models/
│   │   ├── podcast.py           # SQLModel: Podcast & Episode with cascade relations
│   │   └── schemas.py           # Pydantic Request/Response DTOs
│   ├── services/
│   │   ├── itunes_service.py    # Async Apple iTunes Search API client
│   │   ├── rss_ingestion.py     # ETag feed parser & episode deduplication
│   │   └── podcast_service.py   # Database search, feeds & random selectors
│   ├── tasks/
│   │   └── background.py        # Background feed refresh tasks
│   └── api/
│       ├── v1/                  # Clean REST API endpoints (/api/v1/...)
│       └── web/                 # SSR Jinja2 view routes (/feed, /discover, etc.)
├── static/
│   ├── css/                     # Modern dark-mode stylesheets (app.css, landing.css)
│   └── js/                      # Persistent audio player (player.js) & 3D engine (landing-3d.js)
├── templates/                   # Jinja2 HTML templates
├── tests/                       # Pytest test suite with async fixtures & mock RSS XML
├── Dockerfile                   # Multi-stage production container
├── docker-compose.yml           # One-command orchestration
├── pyproject.toml               # Modern Python package configuration
└── requirements.txt             # Pinned dependency definitions
```

---

## 🚀 Quickstart & Installation

### Option 1: Local Development

1. **Clone the repository:**
   ```bash
   git clone https://github.com/SauravLamba17/PodCast-Hub.git
   cd PodCast-Hub
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Launch the server:**
   ```bash
   python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
   ```

5. Open your browser:
   - **App Library:** [http://127.0.0.1:8000](http://127.0.0.1:8000)
   - **3D Interactive Story:** [http://127.0.0.1:8000/landing](http://127.0.0.1:8000/landing)
   - **Interactive API Swagger Docs:** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

### Option 2: Docker / Docker Compose

Run the entire platform in a container with persistent storage:

```bash
docker compose up --build -d
```

Access the application at [http://localhost:8000](http://localhost:8000).

---

## 🧪 Running Automated Tests

Run the test suite with `pytest`:

```bash
pytest -v
```

---

## 📡 REST API Overview

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | System health check and DB status |
| `GET` | `/api/v1/podcasts` | List all subscribed podcasts |
| `POST` | `/api/v1/podcasts` | Subscribe to a podcast via RSS URL |
| `GET` | `/api/v1/podcasts/{id}` | Get podcast details and all episodes |
| `DELETE`| `/api/v1/podcasts/{id}` | Unsubscribe and cascade delete episodes |
| `POST` | `/api/v1/podcasts/refresh-all` | Trigger background refresh of all feeds |
| `GET` | `/api/v1/episodes/feed` | Paginated chronological episode timeline |
| `GET` | `/api/v1/episodes/search?q=` | Full database search for episodes |
| `GET` | `/api/v1/episodes/random` | Get a random episode recommendation |
| `GET` | `/api/v1/discover?q=` | Search Apple iTunes directory globally |

---

## 👤 Author

**Saurav Lamba** ([@SauravLamba17](https://github.com/SauravLamba17))
