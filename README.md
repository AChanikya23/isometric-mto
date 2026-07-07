# IsoMTO — Isometric Drawing to Automated MTO Generator

> **Full-Stack AI Engineering Assessment** · Next.js · FastAPI · Google Gemini Vision

---

## Project Overview

**IsoMTO** converts a piping isometric drawing (PNG, JPEG, WebP, or PDF) into a structured **Material Take-Off (MTO)** — a complete bill of materials listing every pipe, fitting, flange, valve, gasket, and bolt set — using a Google Gemini Vision AI pipeline on the backend.

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│              Next.js Frontend  (Port 3000)                   │
│  ┌──────────────┐   ┌──────────────────┐   ┌─────────────┐  │
│  │ Upload Page  │──▶│  Results Page    │──▶│  CSV Export │  │
│  │ Drag & Drop  │   │  Drawing Preview │   │  (download) │  │
│  │ Validation   │   │  MTO Table       │   └─────────────┘  │
│  └──────────────┘   │  Summary Cards   │                    │
│                     │  Metadata Panel  │                    │
│                     └──────────────────┘                    │
└──────────────────────────┬──────────────────────────────────┘
                           │ REST / HTTP (CORS)
┌──────────────────────────▼──────────────────────────────────┐
│              FastAPI Backend  (Port 8000)                     │
│                                                              │
│  POST /api/upload                                            │
│  GET  /api/mto/{job_id}         ← poll for result            │
│  GET  /api/mto/{job_id}/file    ← serve original drawing     │
│  GET  /api/mto/{job_id}/csv     ← CSV download               │
│  GET  /api/health               ← liveness probe             │
│                                                              │
│  ┌────────────┐   ┌──────────────┐   ┌───────────────────┐  │
│  │  Routes    │──▶│ Job Store    │──▶│  AI Pipeline      │  │
│  │  (FastAPI) │   │ (in-memory)  │   │                   │  │
│  └────────────┘   └──────────────┘   │ 1. Preprocessor   │  │
│                                      │    PDF→PNG, resize │  │
│                                      │ 2. Extractor       │  │
│                                      │    Gemini Vision   │  │
│                                      │    (or mock)       │  │
│                                      │ 3. Post-processor  │  │
│                                      │    Pydantic valid. │  │
│                                      │    Derive gaskets/ │  │
│                                      │    bolts, summary  │  │
│                                      └───────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

---

## Prerequisites

| Tool | Version |
|------|---------|
| **Python** | 3.11 or 3.12 |
| **Node.js** | 18 or 20 |
| **npm** | 9+ |
| **poppler** | (optional, for PDF support) |

### Installing poppler (for PDF uploads)

- **Windows**: Download from https://github.com/oschwartz10612/poppler-windows/releases and add `bin/` to PATH
- **macOS**: `brew install poppler`
- **Ubuntu/Debian**: `sudo apt-get install poppler-utils`
- **Docker**: Handled automatically in the Dockerfile

> ℹ️ If poppler is not installed, PNG/JPEG uploads work fine. PDF uploads fall back to a blank placeholder image.

---

## Setup & Running

### 1. Clone / Unzip

```bash
cd isometric-mto
```

### 2. Backend Setup

```bash
cd backend

# Create and activate a virtual environment
python -m venv venv

# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Configure environment (copy and edit)
copy .env.example .env    # Windows
# cp .env.example .env    # macOS/Linux

# Edit .env and set GEMINI_API_KEY (optional — see below)
```

**.env file:**
```
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-2.5-flash
MAX_FILE_SIZE_MB=20
ALLOWED_ORIGINS=http://localhost:3000
```

> **Getting a Gemini API key**: Visit [aistudio.google.com](https://aistudio.google.com) → Sign in → Create API Key. The free tier is sufficient. No credit card required.

```bash
# Start the backend
uvicorn app.main:app --reload --port 8000
```

Backend is available at: http://localhost:8000  
Swagger docs: http://localhost:8000/docs

### 3. Frontend Setup

```bash
cd frontend

# Copy env file
copy .env.example .env.local    # Windows
# cp .env.example .env.local    # macOS/Linux

# Install dependencies
npm install

# Start dev server
npm run dev
```

Frontend is available at: http://localhost:3000

---

## Running with Docker Compose (Bonus)

```bash
# In the root directory (where docker-compose.yml is)

# Set your API key in environment
$env:GEMINI_API_KEY = "your_key_here"      # PowerShell
# export GEMINI_API_KEY=your_key_here      # bash

docker-compose up --build
```

Frontend → http://localhost:3000  
Backend → http://localhost:8000

---

## Running Tests

```bash
cd backend

# Activate venv first
venv\Scripts\activate   # Windows

# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ -v --tb=short
```

Tests use the mock pipeline — no API key required.

---

## Environment Variables

### Backend (`backend/.env`)

| Variable | Default | Description |
|---|---|---|
| `GEMINI_API_KEY` | _(empty)_ | Google Gemini API key from aistudio.google.com. If empty, mock pipeline is used. |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model to use. |
| `MAX_FILE_SIZE_MB` | `20` | Maximum upload file size in megabytes. |
| `ALLOWED_ORIGINS` | `http://localhost:3000` | Comma-separated CORS origins. |

### Frontend (`frontend/.env.local`)

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Base URL of the FastAPI backend. |

---

## AI Pipeline Architecture

### Overview

```
Upload → Preprocessor → Extractor (Gemini) → Post-processor → MTO Response
                              ↓ (no API key)
                         Mock MTO Generator
```

### 1. Pre-processing (`backend/app/pipeline/preprocessor.py`)

- **PDF → PNG**: Uses `pdf2image` (wrapping `pdftoppm` from poppler) to render the first page at 200 DPI.
- **Resize**: Images are clamped to 2048px maximum and 768px minimum on the longest axis, preserving aspect ratio, using Lanczos resampling.
- **Enhance**: Sharpness ×1.5, contrast ×1.2 — helps OCR-like LLM text reading.
- **Output**: Base64-encoded PNG + MIME type string, ready for Gemini inline data.

### 2. Extraction (`backend/app/pipeline/extractor.py`)

**Provider**: Google Gemini `gemini-2.5-flash` via the `google-generativeai` SDK.

**Prompt strategy** (see `EXTRACTION_PROMPT` in `extractor.py`):

The prompt is structured in five sections:
1. **Domain context**: Explains what a piping isometric is and what the model should look for (title block, pipe route, component symbols, weld points).
2. **Component glossary**: Precise ASME/piping vocabulary for each component type (elbows, tees, reducers, flanges, valves with their symbol descriptions).
3. **Material conventions**: Default ASTM grades to use when the drawing doesn't specify them explicitly.
4. **Output schema**: Strict JSON schema describing every field in the MTO response.
5. **Rules**: Aggregation rules (pipe by total length, gaskets/bolts derived from flanged joints), confidence scoring guidance, and the instruction to return only JSON.

**Structured output**: `response_mime_type="application/json"` + `temperature=0.1` — forces Gemini to return clean JSON without prose, and keeps extraction deterministic.

### 3. Post-processing (`backend/app/pipeline/postprocessor.py`)

1. **Pydantic validation**: Every field is parsed and validated through typed Pydantic v2 models.
2. **Gasket/bolt derivation**: If the LLM missed gaskets or bolts, the post-processor counts flanged joints (flanges + flanged valve connections ÷ 2) and adds derived rows.
3. **Summary recomputation**: Aggregates are recomputed from the validated items list (not trusted from the LLM), ensuring correctness.
4. **Item renumbering**: Sequential `item_no` is reapplied after any derived rows are added.

### Mock fallback

If `GEMINI_API_KEY` is not set or is the placeholder string, the extractor immediately returns a realistic pre-baked MTO with 11 items covering all category types (PIPE, FITTING×3, FLANGE, VALVE×2, GASKET, BOLT, SUPPORT). The response is labeled `"is_mock": true` in `drawing_meta` and shown with an amber banner in the UI.

### Accuracy discussion

**What the pipeline gets right:**
- Clear, professionally-drawn digital isometrics with standard symbols and readable title blocks.
- Component counting for distinct symbols (valves, flanges).
- Title block metadata extraction (line number, revision, drawing number).
- Gasket/bolt derivation (deterministic post-processing, not LLM-dependent).

**Where it will struggle:**
- **Hand-drawn or low-resolution drawings**: OCR quality drops, dimension annotations become unreliable.
- **Dense drawings**: Overlapping symbols may be merged or miscounted.
- **Rotated text**: Dimension annotations at non-standard angles may be missed.
- **Non-standard symbol sets**: Company-specific symbols not in standard libraries.
- **Pipe length accuracy**: Summing dimension callouts requires the LLM to correctly read every number on the drawing — high error risk on complex drawings.
- **Multi-spool drawings**: Only the first page of PDF is processed.

**What we would do with more time:**
- OCR pre-pass (Tesseract / PaddleOCR) dedicated to dimension extraction to decouple pipe length calculation from the vision model.
- Symbol detection model (YOLOv8 fine-tuned on isometric symbols) to count fittings/valves/flanges with bounding boxes, overlaid on the drawing preview.
- BOM table parsing: detect and OCR the BOM table already present on most real isometrics; reconcile against symbol detection.
- Multi-page PDF handling with per-sheet MTO aggregation.
- Redis + Celery job queue for production-scale async processing.
- Persistent database (PostgreSQL) for MTO history.

---

## API Design Choices

### Synchronous vs Async Processing

**Choice**: `POST /api/upload` returns immediately with a `job_id`, processing happens in a FastAPI `BackgroundTask`. The client polls `GET /api/mto/{job_id}`.

**Trade-offs**:
- ✅ Avoids HTTP request timeouts (Gemini API can take 15–60 seconds)
- ✅ Simple to implement without a message queue
- ✅ Client can show real-time status updates
- ⚠️ In-memory job store resets on server restart
- ⚠️ No horizontal scaling without a shared store (Redis would fix this)

A synchronous `POST /api/extract` would be simpler but would timeout on slow LLM calls in production.

### Storage

**Choice**: In-memory Python dict keyed by UUID.

**Trade-off**: Zero setup, zero dependencies, resets on restart. For production: Redis or PostgreSQL with a job queue (Celery/ARQ).

---

## Frontend Architecture Choices

### App Router vs Pages Router

**Choice**: App Router (Next.js 13+).

**Reason**: Consistent with the latest Next.js best practices. RSC support allows server-side data fetching if needed in future. Better layout composition with `layout.tsx`.

### Styling

**Choice**: Tailwind CSS (included by `create-next-app`).

**Reason**: Rapid development for assessment timeline. Utility-first approach keeps component files self-contained without separate CSS files.

---

## Assumptions & Known Limitations

1. **Single-page processing**: Only the first page of a multi-page PDF is processed.
2. **English drawings**: The prompt and parsing assume English text and standard ASCII symbols.
3. **Standard symbols**: The pipeline targets ASME/ISO standard symbol sets. Proprietary company symbols may not be recognized.
4. **In-memory storage**: All data is lost on server restart. Not suitable for production without a persistent store.
5. **No authentication**: The API has no auth layer — add API key auth or OAuth for production.
6. **Pipe length accuracy**: Depends on dimension callouts being legible in the image. The LLM estimates totals from visible annotation numbers.
7. **NPS units**: Always reported in inches (e.g., `"6\""`), lengths in metres per the MTO convention.
8. **Poppler dependency**: PDF uploads require poppler to be installed on the server. Without it, PDF uploads return a blank image which will produce a mock-like extraction.

---

## What Would Be Improved With More Time

| Area | Improvement |
|---|---|
| **Accuracy** | Add YOLOv8 symbol detector for reliable component counting |
| **OCR** | Dedicated OCR pass for dimension extraction (Tesseract/PaddleOCR) |
| **BOM table** | Parse the BOM table on the drawing and cross-reference with symbol detection |
| **Multi-page** | Handle multi-sheet PDF isometrics with per-sheet aggregation |
| **Persistence** | Replace in-memory store with Redis + PostgreSQL |
| **Queue** | Celery/ARQ task queue for horizontal scaling |
| **Auth** | API key / JWT authentication |
| **Tests** | Higher coverage, integration tests against real Gemini API (mocked with `vcr`) |
| **UI** | Bounding-box overlay on drawing showing detected symbols |
| **Export** | Excel (.xlsx) export with formatted tables |

---

## Sample Drawings

See the `samples/` directory for a sample isometric drawing (`sample_iso_drawing_ISO-1501-01.png`) that can be used to test the pipeline.

Additional public-domain isometric drawings can be found by searching "piping isometric drawing example filetype:pdf" or on engineering education sites.

---

## Project Structure

```
isometric-mto/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app + CORS
│   │   ├── config.py            # Settings (pydantic-settings)
│   │   ├── models/mto.py        # Pydantic models (MTO schema)
│   │   ├── routes/mto.py        # All API endpoints
│   │   ├── services/
│   │   │   ├── job_store.py     # In-memory job management
│   │   │   └── pipeline.py      # Pipeline orchestrator
│   │   └── pipeline/
│   │       ├── preprocessor.py  # Image/PDF normalization
│   │       ├── extractor.py     # Gemini API + prompt + mock
│   │       └── postprocessor.py # Validation, derivation, summary
│   ├── tests/
│   │   ├── test_endpoints.py    # API endpoint tests
│   │   └── test_models.py       # Pydantic model tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── .env.example
│
├── frontend/
│   ├── app/
│   │   ├── layout.tsx           # Root layout (nav, fonts, glows)
│   │   ├── page.tsx             # Upload home page
│   │   ├── globals.css          # Global styles + Tailwind
│   │   └── results/[jobId]/
│   │       └── page.tsx         # Results page (polling + display)
│   ├── components/
│   │   ├── UploadZone.tsx       # Drag-and-drop upload with progress
│   │   ├── DrawingPreview.tsx   # Zoomable drawing preview
│   │   ├── SummaryCards.tsx     # Aggregate count cards
│   │   ├── MetadataPanel.tsx    # Title block metadata display
│   │   └── MTOTable.tsx         # Sortable, filterable MTO table
│   ├── lib/api.ts               # API client functions
│   ├── types/mto.ts             # TypeScript type definitions
│   ├── Dockerfile
│   └── .env.example
│
├── samples/
│   └── sample_iso_drawing_ISO-1501-01.png
│
├── docker-compose.yml
└── README.md
```
