"""Meta Marketing API v21.0 Payload Builder (AdImage -> AdCreative -> Ad in PAUSED status)."""

import hashlib
import os
from .models import MetaPushRequest


def build_meta_push_payload(req: MetaPushRequest) -> dict:
    """Build ready-to-execute Meta Graph API payloads for a QA-passed creative."""
    if not req.variant.qa_result.passed:
        raise ValueError(
            f"Variant {req.variant.variant_id} failed QA Gate: {req.variant.qa_result.policy_flags}"
        )

    ad_account = os.getenv("META_AD_ACCOUNT_ID", "act_1234567890").strip() or "act_1234567890"
    api_ver = os.getenv("META_API_VERSION", "v21.0").strip() or "v21.0"
    image_hash = hashlib.sha256(req.variant.variant_id.encode()).hexdigest()[:16]

    return {
        "mode": "dry_run_ready",
        "target_account": ad_account,
        "api_version": api_ver,
        "steps": [
            {
                "step": "1_upload_ad_image",
                "endpoint": f"POST https://graph.facebook.com/{api_ver}/{ad_account}/adimages",
                "payload": {
                    "filename": req.variant.image_url.split("/")[-1],
                    "simulated_hash": image_hash,
                },
            },
            {
                "step": "2_create_ad_creative",
                "endpoint": f"POST https://graph.facebook.com/{api_ver}/{ad_account}/adcreatives",
                "payload": {
                    "name": f"MAE_{req.variant.variant_id}",
                    "object_story_spec": {
                        "page_id": "109876543210",
                        "link_data": {
                            "image_hash": image_hash,
                            "link": "https://bland.ai/demo",
                            "message": req.variant.copy_used.subhead,
                            "name": req.variant.copy_used.headline,
                            "call_to_action": {
                                "type": "BOOK_TRAVEL"
                                if "book" in req.variant.copy_used.cta_text.lower()
                                else "LEARN_MORE"
                            },
                        },
                    },
                },
            },
            {
                "step": "3_create_paused_test_ad",
                "endpoint": f"POST https://graph.facebook.com/{api_ver}/{ad_account}/ads",
                "payload": {
                    "name": f"{req.campaign_name}_{req.variant.variant_id}",
                    "adset_id": req.adset_id,
                    "creative": {"creative_id": "<CREATIVE_ID_FROM_STEP_2>"},
                    "status": "PAUSED",
                },
            },
        ],
    }
