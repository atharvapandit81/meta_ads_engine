"""Programmatic Static Ad Factory: Gemini Copy + Jinja2 + Playwright PNG Renderer."""

import json
import os
from pathlib import Path
from google import genai
from google.genai import types
from jinja2 import Environment, FileSystemLoader
from playwright.async_api import async_playwright

from .brief_gen import load_brand_kit
from .gemini_retry import call_with_retry
from .models import (
    AdDeconstruction,
    GeneratedStaticAd,
    StaticAdBatchResponse,
    StaticAdCopyBatch,
    StaticAdCopyVariant,
)
from .qa_gate import run_qa_gate

BACKEND_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BACKEND_DIR / "templates"
GENERATED_DIR = BACKEND_DIR / "data" / "generated_ads"
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"

ASPECT_RATIOS = {
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
}


def generate_static_copy_variants(deconstruction: AdDeconstruction) -> list[StaticAdCopyVariant]:
    """Use Gemini to generate 3 distinct static ad copy concepts from a winning/fatiguing ad."""
    brand_kit = load_brand_kit()
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return _demo_copy_variants(deconstruction, brand_kit)

    model_name = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL).strip()
    client = genai.Client(api_key=api_key)

    prohibited = brand_kit.get("prohibited_claims", [])
    prompt = (
        "You are a senior performance copywriter at a $22M/mo Meta ads agency.\n"
        f"Based on the deconstructed winning ad for **{deconstruction.brand_name}** below, generate EXACTLY 3 static ad copy variants "
        "— one for each template_style: 'stat_callout', 'us_vs_them', and 'timeline_proof'.\n\n"
        f"Deconstructed Ad:\n{deconstruction.model_dump_json(indent=2)}\n\n"
        "Rules:\n"
        "- Tailor ALL copy strictly to this ad's brand_name, core_pain_point, and offer_mechanism.\n"
        "- 'stat_callout': ultra-short punchy headline and 1-sentence subhead.\n"
        "- 'us_vs_them': 3 bullets formatted strictly as 'Old Way vs New Way'.\n"
        "- 'timeline_proof': 3 concise numbered proof steps (<= 7 words each).\n"
        f"- Never include prohibited policy claims: {json.dumps(prohibited)}."
    )

    response = call_with_retry(
        lambda: client.models.generate_content(
            model=model_name,
            contents=[prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=StaticAdCopyBatch,
                temperature=0.5,
            ),
        )
    )
    batch = StaticAdCopyBatch.model_validate_json(response.text)
    return batch.variants[:3]


async def render_and_qa_static_ads(
    deconstruction: AdDeconstruction,
) -> StaticAdBatchResponse:
    """Generate 3 copy concepts x 3 Meta aspect ratios = 9 PNGs, then run Automated QA Gate."""
    brand_kit = load_brand_kit()
    variants_copy = generate_static_copy_variants(deconstruction)

    out_dir = GENERATED_DIR / deconstruction.ad_id
    out_dir.mkdir(parents=True, exist_ok=True)

    jinja_env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)), autoescape=True)
    results: list[GeneratedStaticAd] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        try:
            for idx, copy_item in enumerate(variants_copy, start=1):
                style = copy_item.template_style
                if style not in {"stat_callout", "us_vs_them", "timeline_proof"}:
                    style = "stat_callout"
                template = jinja_env.get_template(f"{style}.html")

                for ratio_idx, (ratio_label, (w, h)) in enumerate(ASPECT_RATIOS.items()):
                    html_str = template.render(
                        width=w,
                        height=h,
                        brand_name=deconstruction.brand_name,
                        accent_color=brand_kit.get("accent_color", "#EF4444"),
                        badge_text=copy_item.badge_text,
                        headline=copy_item.headline,
                        subhead=copy_item.subhead,
                        bullets=copy_item.bullets[:3],
                        cta_text=copy_item.cta_text,
                    )

                    safe_ratio = ratio_label.replace(":", "x")
                    variant_id = f"{deconstruction.ad_id}_v{idx}_{style}_{safe_ratio}"
                    png_path = out_dir / f"{variant_id}.png"

                    page = await browser.new_page(viewport={"width": w, "height": h})
                    await page.set_content(html_str, wait_until="load")
                    await page.screenshot(path=str(png_path))
                    await page.close()

                    # Run Vision QA on 1:1 per concept (fast + free-tier friendly), deterministic QA on all 9
                    qa = run_qa_gate(
                        image_path=png_path,
                        copy_variant=copy_item,
                        expected_width=w,
                        expected_height=h,
                        prohibited_claims=brand_kit.get("prohibited_claims", []),
                        run_vision_check=(ratio_idx == 0),
                    )

                    results.append(
                        GeneratedStaticAd(
                            variant_id=variant_id,
                            source_ad_id=deconstruction.ad_id,
                            template_style=style,
                            aspect_ratio=ratio_label,
                            image_url=f"/static/generated_ads/{deconstruction.ad_id}/{png_path.name}",
                            copy_used=copy_item,
                            qa_result=qa,
                        )
                    )
        finally:
            await browser.close()

    passed_count = sum(1 for r in results if r.qa_result.passed)
    return StaticAdBatchResponse(
        source_ad_id=deconstruction.ad_id,
        total_generated=len(results),
        passed_count=passed_count,
        variants=results,
    )


def _demo_copy_variants(deconstruction: AdDeconstruction, brand_kit: dict) -> list[StaticAdCopyVariant]:
    brand = brand_kit.get("brand_name", "BlandFlow AI")
    return [
        StaticAdCopyVariant(
            template_style="stat_callout",
            badge_text=f"{brand} · Benchmark",
            headline="+27% More Calls",
            subhead="Verified first-call resolution outperforming three stitched voice models combined.",
            bullets=["Sub-400ms response", "Zero third-party wrappers", "Enterprise SOC2"],
            cta_text="See Benchmark",
        ),
        StaticAdCopyVariant(
            template_style="us_vs_them",
            badge_text="Architecture Comparison",
            headline="One Vendor, Not 48.",
            subhead="Stop risking call drops across stitched STT, LLM, and TTS APIs.",
            bullets=[
                "3 separate vendor APIs vs 1 unified voice stack",
                "48 sub-vendor security risks vs <2 week enterprise review",
                "$28/hr call center seats vs $0.09/min AI scale",
            ],
            cta_text="Book Demo",
        ),
        StaticAdCopyVariant(
            template_style="timeline_proof",
            badge_text="Enterprise Rollout",
            headline="Live in 30 Days.",
            subhead="Our engineers build, deploy, and scale your AI phone agents end-to-end.",
            bullets=[
                "Hand us your existing call flow",
                "We deploy sub-400ms voice agents",
                "Scale 10 to 800,000 calls live",
            ],
            cta_text="Book a Demo",
        ),
    ]
