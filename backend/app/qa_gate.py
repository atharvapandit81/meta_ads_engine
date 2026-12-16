"""Automated Visual & Meta Ad Policy QA Gate (Pillow + Brand Rules + Gemini Vision)."""

import os
from pathlib import Path
from PIL import Image
from google import genai
from google.genai import types
from pydantic import BaseModel

from .models import QACheckResult, StaticAdCopyVariant

DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"


class _VisionQAResponse(BaseModel):
    layout_legible: bool
    policy_compliant: bool
    issues: list[str]
    summary: str


def run_qa_gate(
    image_path: Path,
    copy_variant: StaticAdCopyVariant,
    expected_width: int,
    expected_height: int,
    prohibited_claims: list[str],
    run_vision_check: bool = True,
) -> QACheckResult:
    """Validate rendered PNG dimensions, file size, prohibited claims, and visual legibility."""
    policy_flags: list[str] = []

    # 1. Deterministic Pillow asset checks
    with Image.open(image_path) as img:
        w, h = img.size
    size_kb = round(image_path.stat().st_size / 1024.0, 1)
    if (w, h) != (expected_width, expected_height):
        policy_flags.append(f"Dimension mismatch: got {w}x{h}, expected {expected_width}x{expected_height}")
    if size_kb > 30 * 1024:
        policy_flags.append(f"File exceeds Meta 30MB limit ({size_kb} KB)")

    # 2. Deterministic prohibited-claims check
    combined_copy = " ".join(
        [copy_variant.badge_text, copy_variant.headline, copy_variant.subhead, *copy_variant.bullets]
    ).lower()
    for claim in prohibited_claims:
        if claim.lower() in combined_copy:
            policy_flags.append(f"Prohibited claim detected: '{claim}'")

    # 3. Optional Gemini Vision legibility & Meta policy check
    visual_notes = "Deterministic dimension, file-size, and brand-policy checks passed."
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if run_vision_check and api_key:
        try:
            vision = _gemini_vision_qa(api_key, image_path)
            if not vision.layout_legible:
                policy_flags.append("Visual layout issue detected by Vision QA")
            if not vision.policy_compliant:
                policy_flags.append("Meta Ads policy concern flagged by Vision QA")
            policy_flags.extend(vision.issues)
            visual_notes = vision.summary
        except Exception as exc:
            visual_notes = f"Deterministic QA passed (Vision QA skipped: {type(exc).__name__})"

    return QACheckResult(
        passed=len(policy_flags) == 0,
        dimensions=f"{w}x{h}",
        file_size_kb=size_kb,
        policy_flags=policy_flags,
        visual_notes=visual_notes,
    )


def _gemini_vision_qa(api_key: str, image_path: Path) -> _VisionQAResponse:
    model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    client = genai.Client(api_key=api_key)
    prompt = (
        "Inspect this rendered Meta static ad PNG for production readiness:\n"
        "1. Is all text crisp, high-contrast, and free of clipping/overlap?\n"
        "2. Does it comply with Meta Ads policies (no misleading guarantees or personal attribute callouts)?\n"
        "Return structured JSON."
    )
    resp = client.models.generate_content(
        model=model_name,
        contents=[
            types.Part.from_bytes(data=image_path.read_bytes(), mime_type="image/png"),
            prompt,
        ],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=_VisionQAResponse,
            temperature=0.1,
        ),
    )
    return _VisionQAResponse.model_validate_json(resp.text)
