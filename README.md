# MetaAdEngine — Closed-Loop Meta Ads & Creative Automation Engine

**MetaAdEngine** is an end-to-end AI creative automation system that turns **live Meta Ads performance data** directly into **ready-to-shoot UGC creator briefs**, **QA-verified multi-format static ads**, and **faceless motion design videos (`.mp4`)**—ready to push back into Meta Ads Manager.

---

## Why This Project Exists (The Problem)

High-velocity performance marketing teams spend millions on Meta Ads, yet their creative workflow is still fragmented and manual:
1. Media buyers spot winning or fatiguing ads in Ads Manager.
2. Strategists manually watch/read those ads to guess *why* they worked.
3. Copywriters & designers manually turn those insights into UGC scripts, `1:1` / `4:5` / `9:16` static variations, and motion-design video edits.
4. Compliance reviews and Meta ad uploads happen by hand—slowing testing velocity from **hours to weeks**.

## What We Are Trying to Achieve

MetaAdEngine automates that entire creative feedback loop into a single, brand-agnostic pipeline:
* **Catch winners & fatigue early:** Score ads automatically using ROAS, CPA, CTR, Thumbstop Rate, Hold Rate, and 3-day CTR decay vs. frequency.
* **Deconstruct any creative (Image, Video, or SVG):** Use **Gemini Multimodal** (`gemini-3.5-flash-lite`) to watch videos, inspect images, and extract structured JSON (`brand_name`, hook pattern, visual hierarchy, pain point, offer mechanism).
* **Automate UGC, Static & Faceless Motion Video production:**
  * Generate **3 tailored 30s UGC creator briefs** (with 3 hooks, scripts, and shot lists + Slack dispatch).
  * Render **9 static ad PNGs** (`1080×1080`, `1080×1350`, `1080×1920`) via Jinja2 + headless Chromium (Playwright).
  * Convert any QA-passed static ad into a **faceless motion design `.mp4` video** with neural/system voiceover (`edge-tts` / macOS `say`) + `FFmpeg` zoom/fade animation.
* **Enforce quality before spend:** Run every generated ad through an **Automated Visual & Policy QA Gate** (Pillow dimension/size checks, prohibited-claims scan, and Gemini Vision layout/policy inspection) before building Meta Graph API payloads.

---

## End-to-End Architecture

```mermaid
flowchart LR
    A[Meta Marketing API /insights] --> B[Performance & Fatigue Scorer]
    B -->|WINNER / FATIGUING| C[Gemini Multimodal Deconstructor]
    C --> D[3 Tailored UGC Briefs + Slack]
    C --> E[Static Ad Factory: Jinja2 + Playwright]
    E -->|9 PNGs: 1:1, 4:5, 9:16| F[Automated Visual & Policy QA Gate]
    F -->|QA PASSED| G[Faceless Motion Video: FFmpeg + TTS]
    F -->|QA PASSED| H[Meta AdImage -> AdCreative -> Ad PAUSED]
    G --> H
    H -.->|Closed-Loop Feedback| A
```

---

## The End Result

Running MetaAdEngine gives you two interfaces out of the box:
1. **Visual Control Room (`/`):** A dark-mode interactive dashboard displaying all tracked ads with live image/video previews, `WINNER` / `FATIGUING` / `TESTING` / `KILL` badges, and 3 one-click pipeline actions:
   * **`1. Deconstruct & Generate 3 UGC Briefs`** (with Slack dispatch)
   * **`2. Generate 9 Static Ads + QA`** (multi-format gallery with QA badges & Meta Queue payloads)
   * **`3. Generate Faceless Motion Video (.mp4)`** (renders and plays `.mp4` ads directly in-browser)
2. **Interactive API Docs (`/docs`):** Clean, stage-grouped Swagger UI for testing or integrating every endpoint programmatically.

> **Demo Mode & API Tier Note:** Runs out of the box with a seeded 21-day Meta `/insights` SQLite database (`DEMO_MODE=true`) and real sample ad creatives—or connects to a live Meta Business Manager account when `META_ACCESS_TOKEN` & `META_AD_ACCOUNT_ID` are set. Automatic retry with backoff is built in for transient Gemini Free Tier `503`/`429` capacity spikes.

---

## Project Structure

```text
meta_ads_engine/
├── backend/
│   ├── app/
│   │   ├── main.py            # FastAPI server, Control Room (/), & Swagger (/docs)
│   │   ├── dashboard.html     # Interactive dark-mode Control Room UI
│   │   ├── models.py          # Pydantic schemas mirroring Meta Graph API v21.0
│   │   ├── meta_client.py     # Live Meta Marketing API client + SQLite demo fallback
│   │   ├── scorer.py          # ROAS, CTR decay, frequency fatigue & status classifier
│   │   ├── deconstructor.py   # Gemini Multimodal analyzer (images, MP4 videos, SVGs)
│   │   ├── brief_gen.py       # Brand-agnostic 30s UGC brief generator + Slack webhook
│   │   ├── static_factory.py  # Gemini copy + Jinja2 + Playwright 9-PNG renderer
│   │   ├── motion_factory.py  # Faceless motion MP4 renderer (FFmpeg + edge-tts / say)
│   │   ├── qa_gate.py         # Pillow + prohibited-claims + Gemini Vision QA Gate
│   │   ├── meta_payload.py    # Meta Graph API AdImage -> AdCreative -> Ad builder
│   │   └── gemini_retry.py    # Exponential backoff retry for transient 503/429 errors
│   ├── templates/             # 3 responsive HTML/CSS ad templates
│   ├── data/
│   │   ├── ads/               # Sample ad creatives (.jpg, .mp4, .svg)
│   │   └── brand_kit.json     # Accent color & prohibited-claims guardrails
│   ├── seed_meta_data.py      # Seeds 21 days of Meta /insights telemetry
│   ├── Dockerfile             # Production container with Playwright Chromium & FFmpeg
│   └── requirements.txt
├── .env.example
└── .gitignore
```

---

## Quickstart

### Local Setup
```bash
# Install FFmpeg (macOS)
brew install ffmpeg

cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium

cp ../.env.example ../.env
# Add your GEMINI_API_KEY (and optional SLACK_WEBHOOK_URL) to .env

python3 seed_meta_data.py
uvicorn app.main:app --reload --port 8000
```
Open **`http://localhost:8000/`** for the Visual Control Room, or **`http://localhost:8000/docs`** for Swagger UI.

### Docker (24/7 Cloud Deployment)
```bash
cd backend
docker build -t meta-ad-engine .
docker run -p 8000:8000 -e GEMINI_API_KEY=your_key_here meta-ad-engine
```
