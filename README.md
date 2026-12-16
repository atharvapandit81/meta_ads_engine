# MetaAdEngine — Meta Ad Recreation, 3 UGC Briefs & 9 Static Ads

An end-to-end GTM & Creative Automation pipeline that connects **Meta Marketing API performance telemetry** directly to **multimodal creative deconstruction, UGC brief generation, programmatic static ad rendering, and automated policy/layout QA**.

## Architecture

```mermaid
flowchart LR
    A[Meta Marketing API /insights] --> B[Performance & Fatigue Scorer]
    B -->|WINNER / FATIGUING| C[Multimodal Ad Deconstructor]
    C --> D[UGC Creator Briefs + Slack]
    C --> E[Static Ad Factory: Jinja2 + Playwright]
    E --> F[Automated Policy & Layout QA Gate]
    F -->|QA PASSED| G[Meta AdCreative / Ad Payload Queue]
    G -.->|Closed-Loop Feedback| A
```

## Project Structure

```text
meta-ad-engine/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI application & REST endpoints
│   │   ├── models.py          # Pydantic schemas mirroring Meta Graph API v21.0
│   │   ├── meta_client.py     # Live Meta Marketing API client + Demo SQLite fallback
│   │   └── scorer.py          # Rolling CTR decay, frequency fatigue & ROAS scorer
│   ├── data/
│   │   ├── ads/               # Ad creative assets (.png/.jpg/.svg)
│   │   ├── brand_kit.json     # Client brand colors, ICP, value props & banned claims
│   │   └── meta_insights.db   # Seeded 21-day Meta /insights telemetry (gitignored)
│   ├── seed_meta_data.py      # Generates Meta-schema-accurate insights + sample creatives
│   └── requirements.txt
├── frontend/                  # Next.js + Tailwind dashboard (Step 4)
├── .env.example
└── .gitignore
```

## Quickstart (Step 1: Data Ingestion & Fatigue Scorer)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Seed 21 days of Meta /insights telemetry + sample creatives
python3 seed_meta_data.py

# Start the API server
uvicorn app.main:app --reload --port 8000
```

### API Endpoints (Step 1)
- `GET /health` — Service & data source status (`demo` vs `live_meta_api`)
- `GET /api/ads` — All ads with 21-day aggregated KPIs (`spend`, `ROAS`, `CPA`, `CTR`, `thumbstop_rate`, `hold_rate`, `frequency`) and status (`WINNER`, `FATIGUING`, `TESTING`, `KILL`)
- `GET /api/ads/{ad_id}/daily` — Daily time-series telemetry for fatigue & CTR decay charts
