"""Pydantic schemas mirroring Meta Marketing API v21.0 (/insights & /adcreatives)."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field


class AdStatus(str, Enum):
    WINNER = "WINNER"
    FATIGUING = "FATIGUING"
    TESTING = "TESTING"
    KILL = "KILL"


class CreativeFormat(str, Enum):
    STATIC_IMAGE = "STATIC_IMAGE"
    VIDEO_UGC = "VIDEO_UGC"
    CAROUSEL = "CAROUSEL"


class MetaAdCreative(BaseModel):
    ad_id: str
    ad_name: str
    campaign_id: str
    campaign_name: str
    adset_id: str
    adset_name: str
    creative_format: CreativeFormat
    primary_text: str
    headline: str
    cta_type: str = "LEARN_MORE"
    image_path: str
    hook_angle: Optional[str] = None


class MetaDailyInsight(BaseModel):
    ad_id: str
    date_start: str
    date_stop: str
    spend: float
    impressions: int
    clicks: int
    ctr: float
    cpc: float
    cpm: float
    frequency: float
    video_3_sec_views: int = 0
    thruplays: int = 0
    conversions: int = 0
    revenue: float = 0.0


class ScoredAdSummary(BaseModel):
    ad_id: str
    ad_name: str
    campaign_name: str
    adset_name: str
    creative_format: CreativeFormat
    primary_text: str
    headline: str
    cta_type: str
    image_path: str
    hook_angle: Optional[str] = None
    total_spend: float
    total_impressions: int
    total_clicks: int
    avg_ctr: float
    avg_cpc: float
    avg_frequency: float
    latest_frequency: float
    thumbstop_rate: float = Field(description="3-sec video views / impressions (%)")
    hold_rate: float = Field(description="ThruPlays / 3-sec video views (%)")
    total_conversions: int
    cpa: float
    roas: float
    ctr_delta_pct: float = Field(description="% change in CTR: last 3 days vs first 3 days")
    status: AdStatus
    recommendation: str


class AdDeconstruction(BaseModel):
    ad_id: str
    brand_name: str = Field(description="Brand or company featured in the ad (e.g., Kinetic Growth, Bland AI)")
    hook_pattern: str = Field(description="e.g., Contrarian Stat, Founder Authority, Us vs Them")
    opening_hook_text: str = Field(description="Exact opening hook in image headline or first 3s of video")
    visual_hierarchy: str = Field(description="Layout, contrast, focal points, and pacing")
    core_pain_point: str
    offer_mechanism: str
    cta_style: str
    target_persona: str
    winning_elements: list[str]
    weaknesses_or_fatigue_risks: list[str]
    recommended_next_angles: list[str]


class UGCBrief(BaseModel):
    brief_title: str
    creator_persona: str
    hook_variations: list[str] = Field(description="3 scroll-stopping first-3-second hooks")
    script_30s: str
    shot_list: list[str]
    visual_notes: str
    cta: str


class UGCBriefBatch(BaseModel):
    source_ad_id: str
    angle_summary: str
    briefs: list[UGCBrief]


class DeconstructAndBriefsResponse(BaseModel):
    deconstruction: AdDeconstruction
    ugc_briefs: UGCBriefBatch


class SlackSendRequest(BaseModel):
    brief: UGCBrief
    source_ad_id: str


class StaticAdCopyVariant(BaseModel):
    template_style: str = Field(description="One of: stat_callout, us_vs_them, timeline_proof")
    badge_text: str
    headline: str
    subhead: str
    bullets: list[str] = Field(description="3 short punchy bullet points or comparison rows")
    cta_text: str


class StaticAdCopyBatch(BaseModel):
    variants: list[StaticAdCopyVariant]


class QACheckResult(BaseModel):
    passed: bool
    dimensions: str
    file_size_kb: float
    policy_flags: list[str] = []
    visual_notes: str


class GeneratedStaticAd(BaseModel):
    variant_id: str
    source_ad_id: str
    template_style: str
    aspect_ratio: str
    image_url: str
    copy_used: StaticAdCopyVariant
    qa_result: QACheckResult


class StaticAdBatchResponse(BaseModel):
    source_ad_id: str
    total_generated: int
    passed_count: int
    variants: list[GeneratedStaticAd]


class MetaPushRequest(BaseModel):
    variant: GeneratedStaticAd
    adset_id: str = "238591000011"
    campaign_name: str = "MetaAdEngine_AutoTest_Q4"


class MotionVideoRequest(BaseModel):
    variant: GeneratedStaticAd
    voice: str = "en-US-AndrewNeural"


class MotionVideoResponse(BaseModel):
    variant_id: str
    video_url: str
    voiceover_script: str
    duration_seconds: float
    file_size_kb: float


