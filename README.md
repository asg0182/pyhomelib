# 📚 PyHomeLib

[![Build and Push Docker Image](https://github.com/asg0182/pyhomelib/actions/workflows/docker.yml/badge.svg)](https://github.com/asg0182/pyhomelib/actions/workflows/docker.yml)


**PyHomeLib** is a fast, lightweight, self-hosted web catalog, built-in browser reader, and OPDS 1.2 server for large e-book collections indexed with `.inpx` files (a modern web alternative to MyHomeLib).

---

## 💡 Why PyHomeLib?

Many large e-book collections are distributed as hundreds of `.zip` archives accompanied by an `.inpx` index file. Traditional desktop managers like **MyHomeLib** or **freeLib** are tied to a single PC, struggle with slow database imports, or are no longer actively maintained. Heavyweight servers like **Calibre** require importing and duplicating entire libraries, consuming gigabytes of RAM and CPU.

**PyHomeLib solves this differently:**

- **Built to Fly on Low-Power NAS Hardware:** Powered by Python, FastAPI, and SQLite's `FTS5` full-text search engine, the entire application uses only **~30–50 MB of RAM** and near-zero CPU when idle. Searches across 500,000+ books execute in **5–20 milliseconds** even on entry-level Intel Celeron or ARM NAS devices.
- **Keep Your HDDs Asleep:** Your multi-gigabyte `.zip` archives stay untouched in read-only storage. Only the compact SQLite index (`library.db`) is queried during browsing and searching — your mechanical hard drives spin up only when you actually read or download a book.
- **Zero-Unpack Architecture:** Books are extracted on the fly directly from `.zip` archives into memory with clean, human-readable filenames (`Author - Title.ext`).
- **Read Anywhere, Any Device:** Includes a responsive mobile-friendly web UI (powered by `htmx` with zero custom JavaScript), a built-in browser reader for `FB2` and `TXT` files to preview books before downloading, and a full **OPDS 1.2** catalog for direct integration with e-readers (KOReader, Moon+ Reader, FBReader, etc.).

---

## ✨ Features

- **Multi-Field Full-Text Search:** Search simultaneously by **Author**, **Title**, **Series**, **Genre**, and **File Format** (`FB2`, `EPUB`, `PDF`, `TXT`) using SQLite `FTS5` with BM25 relevance ranking.
- **Built-In Browser Reader:** Preview `FB2` and `TXT` books right in your browser (including annotations and paginated chapters via `htmx`) before deciding to download.
- **OPDS 1.2 Catalog:** Connect e-readers directly over Wi-Fi with support for *New Arrivals*, *Alphabetical Authors Index*, *Alphabetical Series Index*, and native *OpenSearch*.
- **Fast CLI Importer:** Standalone importer builds the SQLite `FTS5` database and navigation indexes in seconds using atomic file replacement (`os.replace`).
- **Safe Read-Only Mode:** Connects to SQLite in `immutable` read-only mode (`?mode=ro&immutable=1`), eliminating file-locking issues and permission headaches on NAS systems like Synology DSM.

---
## 📸 Screenshots

| Multi-Field Search | Built-In Browser Reader |
| :---: | :---: |
| ![Search UI](docs/images/search.png) | ![Online Reader](docs/images/results.png) |

---

## 📁 Project Structure

```text
pyhomelib/
├── app.py                     # FastAPI web server, search, reader & download routes
├── import_inpx.py             # CLI script to import .inpx catalogs into SQLite
├── pyproject.toml             # Project metadata & dependencies
├── Dockerfile                 # Container image definition
├── docker-compose.yml         # Ready-to-use Docker Compose manifest
├── setup.sh                   # Linux/macOS environment setup script
├── setup.ps1                  # Windows PowerShell environment setup script
├── lib/
│   ├── __init__.py
│   ├── db.py                  # SQLite FTS5 repository & schema management
│   ├── genres.py              # FB2 genre codes to human-readable labels
│   ├── opds.py                # OPDS 1.2 Atom XML catalog endpoints
│   └── reader.py              # On-the-fly FB2/TXT parser & paginator
├── static/
│   └── htmx.min.js            # Local htmx library (100% offline-capable)
└── templates/
    ├── index.html             # Responsive multi-field search UI
    ├── reader.html            # Online book reader view
    ├── partials/
    │   ├── results.html       # Book cards partial
    │   └── reader_page.html   # Paginated reader content partial
    └── opds/
        ├── root.xml           # OPDS root navigation feed
        ├── nav.xml            # OPDS alphabetical navigation feed
        ├── opensearch.xml     # OpenSearch descriptor
        └── feed.xml           # OPDS book acquisition feed
```

---

## 🚀 Quick Start (Local)

### 1. Set up the environment

**Linux / macOS:**
```bash
source ./setup_env.sh
```

**Windows (PowerShell):**
```powershell
. .\setup_env.ps1
```

### 2. Import your `.inpx` catalog

```bash
python import_inpx.py /path/to/collection.inpx -o ./data/db/library.db
```

### 3. Run the web server

**Linux / macOS:**
```bash
LIB_DB_PATH=./data/db/library.db LIB_BOOKS_DIR=/path/to/archives uvicorn app:app --host 0.0.0.0 --port 8000
```

**Windows (PowerShell):**
```powershell
$env:LIB_DB_PATH=".\data\db\library.db"
$env:LIB_BOOKS_DIR="D:\Books\Archives"
uvicorn app:app --host 0.0.0.0 --port 8000
```

Open **`http://localhost:8000`** in your browser.

---

## 🐳 Docker & NAS Deployment (Synology / Unraid / TrueNAS)

Pre-built multi-architecture Docker images (`linux/amd64` and `linux/arm64`) are automatically published to **GitHub Container Registry** (`ghcr.io`). No local build is required.

### 1. Import the database using the container

Run the importer once to generate `library.db` from your `.inpx` index:

```bash
docker run --rm \
  -v \$(pwd)/data:/data \
  -v /path/to/collection.inpx:/import.inpx:ro \
  ghcr.io/<username>/pyhomelib:latest \
  python import_inpx.py /import.inpx -o /data/db/library.db
```

### 2. Start with Docker Compose

Create a `docker-compose.yml` file (or paste it into Synology **Container Manager -> Project**):

```yaml
services:
  pyhomelib:
    image: ghcr.io/<username>/pyhomelib:latest
    container_name: pyhomelib
    # Uncomment and adjust UID:GID for NAS systems (e.g., "1026:100" on Synology DSM)
    # user: "1000:1000"
    ports:
      - "8000:8000"
    volumes:
      # Mount your data directory as read-only (:ro) for maximum safety
      - ./data:/data:ro
    environment:
      - LIB_DB_PATH=/data/db/library.db
      - LIB_BOOKS_DIR=/data/books
    restart: unless-stopped
```

Start the service:

```bash
docker compose up -d
```

To update to the latest version later:

```bash
docker compose pull && docker compose up -d
```

---

## 📱 Connecting E-Readers (OPDS & Browser)

- **Via OPDS 1.2 (KOReader, Moon+ Reader, FBReader):**
  Add a new network catalog pointing to:
  ```text
  http://<YOUR-NAS-IP>:8000/opds
  ```
- **Via Built-In E-Ink Browser (PocketBook, Kindle):**
  Open `http://<YOUR-NAS-IP>:8000` directly in the device's browser. The lightweight HTML/CSS layout and built-in reader work smoothly even on E-Ink screens.

---

## 🌐 Genre Localization (`lib/genres.py`)

Because `.inpx` indexes and FictionBook 2 (`FB2`) genre codes (`sf_history`, `det_classic`, etc.) originate from Russian e-book communities, `lib/genres.py` maps standard FB2 genre codes to **Russian** labels by default.

- Any unknown genre codes are automatically displayed as-is.
- If you want English or another language for genre tags and dropdown filters, simply customize `GENRE_MAP` and `GROUPED_GENRES` in `lib/genres.py`.

---

## ⚙️ Environment Variables

| Variable | Default | Description |
| :--- | :--- | :--- |
| `LIB_DB_PATH` | `./library.db` | Path to the SQLite database file (`library.db`) |
| `LIB_BOOKS_DIR` | `./archives` | Directory containing the `.zip` book archives referenced in `.inpx` |

---

## 🛠 Tech Stack

- **Backend:** Python 3.10+, FastAPI, Uvicorn
- **Database:** SQLite3 (`FTS5` full-text search + BM25 ranking)
- **Frontend:** Jinja2 + [htmx](https://htmx.org) (zero custom JS)

---

## 📄 License

MIT License.
