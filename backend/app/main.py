"""FastAPI server for MetaAdEngine (Visual Control Room + Enhanced Swagger Docs)."""

from pathlib import Path
from typing import List
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .brief_gen import generate_ugc_briefs, send_brief_to_slack
from .deconstructor import deconstruct_ad
from .meta_client import MetaAdsClient
from .meta_payload import build_meta_push_payload
from .models import (
    AdDeconstruction,
    DeconstructAndBriefsResponse,
    MetaDailyInsight,
    MetaPushRequest,
    MotionVideoRequest,
    MotionVideoResponse,
    ScoredAdSummary,
    SlackSendRequest,
    StaticAdBatchResponse,
)
from .motion_factory import create_faceless_motion_video
from .scorer import score_ads
from .static_factory import render_and_qa_static_ads

load_dotenv()

TAGS_METADATA = [
    {
        "name": "1. Meta Insights & Scoring",
        "description": "Ingest 21-day Meta Marketing API `/insights` telemetry and classify ads into `WINNER`, `FATIGUING`, `TESTING`, or `KILL`.",
    },
    {
        "name": "2. Gemini Multimodal & UGC",
        "description": "Deconstruct winning/fatiguing images & MP4 videos via Gemini Vision/Audio and generate 30s UGC creator briefs.",
    },
    {
        "name": "3. Static Ad Factory & QA",
        "description": "Render 9 programmatic PNG variations (`1:1`, `4:5`, `9:16`) via Playwright and validate via Automated Policy & Visual QA Gate.",
    },
    {
        "name": "4. Meta Ads Queue & System",
        "description": "Build ready-to-push Meta Graph API `AdImage` -> `AdCreative` -> `Ad` (`PAUSED`) payloads and health checks.",
    },
]

app = FastAPI(
    title="MetaAdEngine API",
    description=(
        "Closed-Loop Meta Ads & Creative Automation Engine.\n\n"
        "> **API Tier Notice:** Currently running on a **Gemini Free Tier API key**. "
        "You may occasionally see brief delays or transient `503` capacity spikes during debrief/static generation; "
        "moving to a Paid Tier API key eliminates these delays.\n\n"
        "**Tip:** Open the **[Visual Control Room](/)** at `/` for an interactive UI "
        "that renders images, videos, UGC briefs, and QA badges without raw JSON."
    ),
    version="0.2.0",
    openapi_tags=TAGS_METADATA,
    swagger_ui_parameters={
        "docExpansion": "list",
        "defaultModelsExpandDepth": -1,
        "filter": True,
        "tryItOutEnabled": True,
        "syntaxHighlight.theme": "monokai",
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

APP_DIR = Path(__file__).resolve().parent
DATA_DIR = APP_DIR.parent / "data"
if DATA_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(DATA_DIR)), name="static")

meta_client = MetaAdsClient()


@app.get("/", response_class=HTMLResponse, include_in_schema=False)
def control_room() -> HTMLResponse:
    """Serve the interactive MetaAdEngine Visual Control Room."""
    html_path = APP_DIR / "dashboard.html"
    return HTMLResponse(content=html_path.read_text(encoding="utf-8"))


@app.get("/health", tags=["4. Meta Ads Queue & System"], summary="Health & Data Source Check")
def health() -> dict:
    return {"status": "ok", "data_source": meta_client.source_name}


@app.get(
    "/api/ads",
    response_model=List[ScoredAdSummary],
    tags=["1. Meta Insights & Scoring"],
    summary="List Scored Ads (Winners, Fatiguing, Testing, Kill)",
)
def list_scored_ads() -> List[ScoredAdSummary]:
    creatives, insights = meta_client.fetch_creatives_and_insights()
    return score_ads(creatives, insights)


@app.get(
    "/api/ads/{ad_id}/daily",
    response_model=List[MetaDailyInsight],
    tags=["1. Meta Insights & Scoring"],
    summary="Get 21-Day Daily Telemetry for an Ad",
)
def get_ad_daily_insights(ad_id: str) -> List[MetaDailyInsight]:
    _, insights = meta_client.fetch_creatives_and_insights()
    rows = [r for r in insights if r.ad_id == ad_id]
    if not rows:
        raise HTTPException(status_code=404, detail=f"Ad {ad_id} not found")
    return sorted(rows, key=lambda r: r.date_start)


def _get_scored_ad_or_404(ad_id: str) -> ScoredAdSummary:
    creatives, insights = meta_client.fetch_creatives_and_insights()
    for ad in score_ads(creatives, insights):
        if ad.ad_id == ad_id:
            return ad
    raise HTTPException(status_code=404, detail=f"Ad {ad_id} not found")


@app.post(
    "/api/ads/{ad_id}/deconstruct",
    response_model=AdDeconstruction,
    tags=["2. Gemini Multimodal & UGC"],
    summary="Deconstruct Ad Creative (Image / MP4 Video / SVG) via Gemini",
)
def deconstruct_ad_endpoint(ad_id: str) -> AdDeconstruction:
    ad = _get_scored_ad_or_404(ad_id)
    try:
        return deconstruct_ad(ad)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}") from exc


@app.post(
    "/api/ads/{ad_id}/ugc-briefs",
    response_model=DeconstructAndBriefsResponse,
    tags=["2. Gemini Multimodal & UGC"],
    summary="Deconstruct Ad with Gemini & Generate 3 Tailored UGC Creator Briefs",
)
def generate_ugc_briefs_endpoint(ad_id: str) -> DeconstructAndBriefsResponse:
    ad = _get_scored_ad_or_404(ad_id)
    try:
        deconstruction = deconstruct_ad(ad)
        ugc_briefs = generate_ugc_briefs(deconstruction)
        return DeconstructAndBriefsResponse(deconstruction=deconstruction, ugc_briefs=ugc_briefs)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}") from exc


@app.post(
    "/api/briefs/send-slack",
    tags=["2. Gemini Multimodal & UGC"],
    summary="Dispatch UGC Brief to Slack Webhook",
)
def send_brief_to_slack_endpoint(req: SlackSendRequest) -> dict:
    try:
        return send_brief_to_slack(req.brief, req.source_ad_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}") from exc


@app.post(
    "/api/ads/{ad_id}/generate-statics",
    response_model=StaticAdBatchResponse,
    tags=["3. Static Ad Factory & QA"],
    summary="Render 9 Static PNGs (1:1, 4:5, 9:16) + Automated QA Gate",
)
async def generate_statics_endpoint(ad_id: str) -> StaticAdBatchResponse:
    ad = _get_scored_ad_or_404(ad_id)
    try:
        deconstruction = deconstruct_ad(ad)
        return await render_and_qa_static_ads(deconstruction)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"{type(exc).__name__}: {exc}") from exc


@app.post(
    "/api/meta/queue",
    tags=["4. Meta Ads Queue & System"],
    summary="Build Meta Graph API AdImage -> AdCreative -> Ad Payload",
)
def queue_meta_ad_endpoint(req: MetaPushRequest) -> dict:
    try:
        return build_meta_push_payload(req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post(
    "/api/ads/motion-video",
    response_model=MotionVideoResponse,
    tags=["3. Static Ad Factory & QA"],
    summary="Convert Static Ad PNG into Faceless Motion MP4 (FFmpeg + edge-tts)",
)
async def create_motion_video_endpoint(req: MotionVideoRequest) -> MotionVideoResponse:
    try:
        return await create_faceless_motion_video(req)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"{type(exc).__name__}: {exc}") from exc
