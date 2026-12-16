"""UGC Creator Brief Generator & Slack Webhook dispatcher powered by Gemini."""

import json
import os
from pathlib import Path
import httpx
from google import genai
from google.genai import types

from .gemini_retry import call_with_retry
from .models import AdDeconstruction, UGCBrief, UGCBriefBatch

BACKEND_DIR = Path(__file__).resolve().parent.parent
BRAND_KIT_PATH = BACKEND_DIR / "data" / "brand_kit.json"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


def load_brand_kit() -> dict:
    if BRAND_KIT_PATH.exists():
        return json.loads(BRAND_KIT_PATH.read_text(encoding="utf-8"))
    return {"brand_name": "BlandFlow AI", "target_icp": "Enterprise Ops Leaders", "value_props": []}


def generate_ugc_briefs(deconstruction: AdDeconstruction) -> UGCBriefBatch:
    """Generate 3 ready-to-shoot UGC creator briefs tailored strictly to the deconstructed ad's brand & offer."""
    brand_kit = load_brand_kit()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _demo_briefs(deconstruction)

    model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    client = genai.Client(api_key=api_key)

    prohibited = brand_kit.get("prohibited_claims", [])
    prompt = (
        "You are a Creative Director at a $22M/mo Meta ads agency.\n"
        f"You are creating 3 net-new 30-second UGC creator briefs specifically for **{deconstruction.brand_name}** "
        "based ONLY on the deconstructed ad context below (do NOT substitute another brand or product).\n\n"
        f"Source Ad Deconstruction:\n{deconstruction.model_dump_json(indent=2)}\n\n"
        "Each brief MUST include:\n"
        "- A distinct creator_persona tailored to this exact offer & target_persona\n"
        "- 3 distinct scroll-stopping hook_variations (first 3 seconds)\n"
        "- A punchy 30-second spoken script promoting this exact brand/offer\n"
        "- A concrete shot_list (4-5 shots)\n"
        "- Visual/editing notes & CTA.\n"
        f"Avoid prohibited Meta policy claims such as: {json.dumps(prohibited)}."
    )

    response = call_with_retry(
        lambda: client.models.generate_content(
            model=model_name,
            contents=[prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=UGCBriefBatch,
                temperature=0.6,
            ),
        )
    )
    return UGCBriefBatch.model_validate_json(response.text)


def send_brief_to_slack(brief: UGCBrief, source_ad_id: str) -> dict:
    """Post a formatted UGC creator brief to Slack via Incoming Webhook."""
    webhook_url = os.getenv("SLACK_WEBHOOK_URL", "").strip()
    hooks_text = "\n".join(f"• {h}" for h in brief.hook_variations)
    shots_text = "\n".join(f"{i+1}. {s}" for i, s in enumerate(brief.shot_list))

    payload = {
        "text": f"New UGC Brief Generated from Ad `{source_ad_id}`: *{brief.brief_title}*",
        "blocks": [
            {
                "type": "header",
                "text": {"type": "plain_text", "text": f"UGC Brief: {brief.brief_title}"},
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Source Ad:* `{source_ad_id}`\n*Creator Persona:* {brief.creator_persona}\n*CTA:* `{brief.cta}`",
                },
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*3 Hook Variations (0-3s):*\n{hooks_text}"},
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*30s Script:*\n```{brief.script_30s}```"},
            },
            {
                "type": "section",
                "text": {"type": "mrkdwn", "text": f"*Shot List:*\n{shots_text}\n\n*Editing Notes:* {brief.visual_notes}"},
            },
        ],
    }

    if not webhook_url:
        return {"sent": False, "mode": "dry_run", "reason": "SLACK_WEBHOOK_URL not set", "payload": payload}

    with httpx.Client(timeout=15.0) as client:
        resp = client.post(webhook_url, json=payload)
        resp.raise_for_status()
    return {"sent": True, "mode": "live_slack", "status_code": resp.status_code}


def _demo_briefs(deconstruction: AdDeconstruction) -> UGCBriefBatch:
    brand = deconstruction.brand_name
    return UGCBriefBatch(
        source_ad_id=deconstruction.ad_id,
        angle_summary=f"Cloned from '{deconstruction.hook_pattern}' for {brand} targeting {deconstruction.target_persona}",
        briefs=[
            UGCBrief(
                brief_title=f"{brand}: Contrarian Hook (Selfie + Screen Share)",
                creator_persona=deconstruction.target_persona,
                hook_variations=[
                    f"If you're still doing this manually, {brand} is about to change your workflow.",
                    f"Here's why top teams are switching to {brand} right now.",
                    deconstruction.opening_hook_text,
                ],
                script_30s=(
                    f"{deconstruction.core_pain_point} That's exactly why {brand} built this: "
                    f"{deconstruction.offer_mechanism}. Click below to learn more."
                ),
                shot_list=[
                    "0-3s: Tight selfie shot with urgent eye contact",
                    "3-14s: Screen recording / visual proof of the core offer",
                    "14-24s: Key metric or differentiator overlay",
                    "24-30s: Direct-to-camera CTA",
                ],
                visual_notes="Fast jump cuts every 2.5s, bold white captions with black stroke.",
                cta=deconstruction.cta_style.replace("_", " ").title(),
            ),
            UGCBrief(
                brief_title=f"{brand}: Problem -> Proof Breakdown",
                creator_persona="Industry Operator / Practitioner",
                hook_variations=[
                    "Most people miss this bottleneck until it costs them.",
                    f"We tested {brand} head-to-head—here's the real result.",
                    "Stop stitching together broken tools.",
                ],
                script_30s=(
                    f"We kept running into the same wall: {deconstruction.core_pain_point}. "
                    f"With {brand}, {deconstruction.offer_mechanism}."
                ),
                shot_list=[
                    "0-3s: Over-the-shoulder desk shot",
                    "3-15s: Side-by-side before/after comparison",
                    "15-25s: Proof stat callout",
                    "25-30s: Clean end-card with CTA",
                ],
                visual_notes="Keep captions centered in 9:16 safe zone.",
                cta=deconstruction.cta_style.replace("_", " ").title(),
            ),
            UGCBrief(
                brief_title=f"{brand}: Direct-to-Camera Authority",
                creator_persona="Founder / Team Lead",
                hook_variations=[
                    f"Why we built {brand} this way from day one.",
                    "Here's the exact system behind our results.",
                    "If you want 10x leverage, watch this.",
                ],
                script_30s=(
                    f"Everyone talks about {deconstruction.hook_pattern}, but few execute. "
                    f"At {brand}: {deconstruction.offer_mechanism}."
                ),
                shot_list=[
                    "0-3s: Walk-and-talk or studio mic opener",
                    "3-18s: B-roll of workflow/product in action",
                    "18-30s: Direct CTA",
                ],
                visual_notes="Natural lighting, crisp audio, high-contrast hook text.",
                cta=deconstruction.cta_style.replace("_", " ").title(),
            ),
        ],
    )
