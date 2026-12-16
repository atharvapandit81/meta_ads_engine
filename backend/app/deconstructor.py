"""Multimodal Ad Deconstructor powered by Gemini (images, videos, and SVG creatives)."""

import mimetypes
import os
import time
from pathlib import Path
from google import genai
from google.genai import types

from .gemini_retry import call_with_retry
from .models import AdDeconstruction, ScoredAdSummary

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def deconstruct_ad(ad: ScoredAdSummary) -> AdDeconstruction:
    """Analyze an ad creative (image, MP4 video, or SVG) + Meta metrics via Gemini."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _demo_fallback(ad)

    model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    client = genai.Client(api_key=api_key)

    asset_path = BACKEND_DIR / ad.image_path
    prompt = _build_prompt(ad)
    contents: list = []

    if asset_path.exists():
        suffix = asset_path.suffix.lower()
        if suffix in {".jpg", ".jpeg", ".png", ".webp"}:
            mime_type = mimetypes.guess_type(str(asset_path))[0] or "image/jpeg"
            contents.append(
                types.Part.from_bytes(data=asset_path.read_bytes(), mime_type=mime_type)
            )
        elif suffix in {".mp4", ".mov", ".webm"}:
            uploaded = _upload_and_wait(client, asset_path)
            contents.append(uploaded)
        elif suffix == ".svg":
            svg_text = asset_path.read_text(encoding="utf-8", errors="ignore")
            prompt += f"\n\nCreative SVG Markup:\n{svg_text[:6000]}"

    contents.append(prompt)

    response = call_with_retry(
        lambda: client.models.generate_content(
            model=model_name,
            contents=contents,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=AdDeconstruction,
                temperature=0.3,
            ),
        )
    )
    return AdDeconstruction.model_validate_json(response.text)


def _upload_and_wait(client: genai.Client, video_path: Path, timeout_s: int = 90):
    """Upload video to Gemini Files API and poll until processing completes."""
    uploaded = client.files.upload(file=str(video_path))
    deadline = time.time() + timeout_s
    while getattr(uploaded.state, "name", str(uploaded.state)) == "PROCESSING":
        if time.time() > deadline:
            raise TimeoutError(f"Timed out waiting for Gemini to process {video_path.name}")
        time.sleep(2)
        uploaded = client.files.get(name=uploaded.name)
    if getattr(uploaded.state, "name", str(uploaded.state)) == "FAILED":
        raise RuntimeError(f"Gemini video processing failed for {video_path.name}")
    return uploaded


def _build_prompt(ad: ScoredAdSummary) -> str:
    return (
        "You are a senior performance creative strategist at a $22M/mo Meta ads agency.\n"
        "Deconstruct this ad creative and its Meta performance telemetry into structured JSON.\n\n"
        f"Ad ID: {ad.ad_id}\n"
        f"Ad Name: {ad.ad_name}\n"
        f"Format: {ad.creative_format.value}\n"
        f"Status: {ad.status.value} (ROAS: {ad.roas}x, CTR: {ad.avg_ctr}%, "
        f"CTR Delta: {ad.ctr_delta_pct}%, Frequency: {ad.latest_frequency}, "
        f"Thumbstop: {ad.thumbstop_rate}%, Hold Rate: {ad.hold_rate}%)\n"
        f"Primary Text: {ad.primary_text}\n"
        f"Headline: {ad.headline}\n"
        f"CTA: {ad.cta_type}\n\n"
        "Extract the exact brand_name featured in the ad, hook_pattern, visual_hierarchy, core_pain_point, "
        "offer_mechanism, why it is winning or fatiguing/failing, and 3 concrete next angles to test."
    )


def _demo_fallback(ad: ScoredAdSummary) -> AdDeconstruction:
    """Deterministic fallback when GEMINI_API_KEY is not set."""
    brand = "Kinetic Growth" if "kinetic" in ad.ad_id.lower() or "kinetic" in ad.ad_name.lower() else "Bland AI"
    return AdDeconstruction(
        ad_id=ad.ad_id,
        brand_name=brand,
        hook_pattern=ad.hook_angle or "Direct Value Proposition",
        opening_hook_text=ad.headline,
        visual_hierarchy="High-contrast focal headline paired with clear brand CTA pill (Demo Mode — set GEMINI_API_KEY for live multimodal vision).",
        core_pain_point="Manual call handling latency, high call-center labor costs, and vendor fragmentation.",
        offer_mechanism=ad.primary_text[:140],
        cta_style=ad.cta_type,
        target_persona="VP of Operations / Head of Growth at high-volume B2B/B2C companies",
        winning_elements=[
            f"Strong {ad.roas}x ROAS and {ad.avg_ctr}% CTR",
            "Specific, falsifiable claim in primary visual",
        ],
        weaknesses_or_fatigue_risks=[
            f"Frequency at {ad.latest_frequency} ({ad.ctr_delta_pct}% CTR trend)"
        ],
        recommended_next_angles=[
            "Us-vs-Them cost breakdown static",
            "Founder 15-second live call latency stress test UGC",
            "Customer ROI stat card with vertical-specific social proof",
        ],
    )
