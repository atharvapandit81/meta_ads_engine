"""Seeds 21 days of Meta Marketing API /insights telemetry + real Bland AI & sample ad creatives."""

import html
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
ADS_DIR = DATA_DIR / "ads"
DB_PATH = DATA_DIR / "meta_insights.db"

SEED_ADS = [
    # --- TOP WINNER: ETHAN CLOUSER (KINETIC GROWTH) RECRUITING / FOUNDER SELFIE VIDEO ---
    {
        "ad_id": "kinetic_founder_01",
        "asset_file": "ig_video.mp4",
        "ad_name": "Kinetic_UGC_FounderSelfie_AIPilled_500Creatives_v1",
        "campaign_id": "238591000001",
        "campaign_name": "Kinetic_Founder_Scale_Q4",
        "adset_id": "238591000010",
        "adset_name": "US_AIEngineers_GTM_Builders",
        "creative_format": "VIDEO_UGC",
        "primary_text": "Looking for AI-pilled GTM & AI engineers ($200K+ OTE) to build recursive creative systems: brief -> statics -> motion videos -> UGC scripts -> Meta Ads -> 7-day feedback loop. 500+ creatives/week.",
        "headline": "Build Autonomous Ad Systems ($200K+ OTE)",
        "cta_type": "APPLY_NOW",
        "hook_angle": "Founder Selfie Hook (AI-Pilled Systems Builder)",
        "profile": "top_winner",
        "bg": "#09090B",
        "accent": "#EF4444",
    },
    # --- REAL BLAND AI ADS (from Meta Ad Library) ---
    {
        "ad_id": "bland_real_01",
        "asset_file": "911690548_2360897484707697_3320228380926979276_n.jpg",
        "ad_name": "Bland_Static_Superunit_Plus27Pct_v1",
        "campaign_id": "238591000001",
        "campaign_name": "BlandAI_Scale_Broad_Q4",
        "adset_id": "238591000011",
        "adset_name": "US_Enterprise_Ops_25-54",
        "creative_format": "STATIC_IMAGE",
        "primary_text": "Superunit ran Bland's voice agent head-to-head on employment verification and saw +27% more first-call verifications than three other voice models combined.",
        "headline": "+27% More First-Call Verifications",
        "cta_type": "LEARN_MORE",
        "hook_angle": "Quantitative Case Study (+27%)",
        "profile": "winner",
        "bg": "#FFFFFF",
        "accent": "#F59E0B",
    },
    {
        "ad_id": "bland_real_02",
        "asset_file": "913481899_1445569527147947_2475085471283949296_n.jpg",
        "ad_name": "Bland_Static_YourCallsStayYours_Phone_v1",
        "campaign_id": "238591000001",
        "campaign_name": "BlandAI_Scale_Broad_Q4",
        "adset_id": "238591000011",
        "adset_name": "US_Enterprise_Ops_25-54",
        "creative_format": "STATIC_IMAGE",
        "primary_text": "Every layer built by Bland: Listens -> Understands -> Speaks -> Manages. No third-party AI in the call path.",
        "headline": "Your calls stay yours. Start to finish.",
        "cta_type": "LEARN_MORE",
        "hook_angle": "Full-Stack Ownership & Security",
        "profile": "winner",
        "bg": "#09090B",
        "accent": "#F59E0B",
    },
    {
        "ad_id": "bland_real_04",
        "asset_file": "AQOj5fWLtqYUp8VGwPz-qMEKMr-K2BPl55NH0Gfss491FSZyE447T9wRp6K7RcrjMCAJI_pB0QKk7fNXth3aiBo1SqWZRYKvhm6n0mNewQ.mp4",
        "ad_name": "Bland_Video_CEO_OneVendorNot48_v1",
        "campaign_id": "238591000001",
        "campaign_name": "BlandAI_Scale_Broad_Q4",
        "adset_id": "238591000012",
        "adset_name": "Lookalike_1Pct_Enterprise_ClosedWon",
        "creative_format": "VIDEO_UGC",
        "primary_text": "Most voice AI is three vendors stitched together: speech-to-text, an LLM, text-to-speech. One provider changes its API and your calls break. Bland's CEO on why we build the whole stack.",
        "headline": "One vendor, not 48",
        "cta_type": "LEARN_MORE",
        "hook_angle": "Founder Authority (1 Vendor vs 48)",
        "profile": "winner",
        "bg": "#09090B",
        "accent": "#EF4444",
    },
    {
        "ad_id": "bland_real_03",
        "asset_file": "915554322_1922975788684250_4179526206193139246_n.jpg",
        "ad_name": "Bland_Static_LiveIn30Days_Timeline_v1",
        "campaign_id": "238591000002",
        "campaign_name": "BlandAI_Retargeting_TOF",
        "adset_id": "238591000021",
        "adset_name": "SiteVisitors_30D_Retargeting",
        "creative_format": "STATIC_IMAGE",
        "primary_text": "Hand us your call flow. Our engineers build, deploy, and run your AI phone agents. You go live in 30 days.",
        "headline": "Hand us your call flow. Live in 30 days.",
        "cta_type": "BOOK_DEMO",
        "hook_angle": "Done-For-You 30-Day Launch",
        "profile": "fatiguing",
        "bg": "#09090B",
        "accent": "#EA580C",
    },
    # --- COMPLEMENTARY BENCHMARK ADS (Fatiguing, Testing, Losers) ---
    {
        "ad_id": "238591000102",
        "ad_name": "Static_UsVsThem_CallCenterCost_v2",
        "campaign_id": "238591000001",
        "campaign_name": "BlandAI_Scale_Broad_Q4",
        "adset_id": "238591000011",
        "adset_name": "US_Enterprise_Ops_25-54",
        "creative_format": "STATIC_IMAGE",
        "primary_text": "Legacy call centers charge $28/hr and miss 30% of leads after 5 PM. Bland handles 800k concurrent calls at $0.09/min.",
        "headline": "$28/hr Call Center vs. $0.09/min AI Agent",
        "cta_type": "LEARN_MORE",
        "hook_angle": "Us vs Them Cost Anchor",
        "archetype": "us_vs_them",
        "profile": "winner",
        "bg": "#0B1120",
        "accent": "#10B981",
    },
    {
        "ad_id": "238591000104",
        "ad_name": "Static_SocialProof_400kCalls_v1",
        "campaign_id": "238591000002",
        "campaign_name": "BlandAI_Retargeting_TOF",
        "adset_id": "238591000021",
        "adset_name": "SiteVisitors_30D_Retargeting",
        "creative_format": "STATIC_IMAGE",
        "primary_text": "How a Series B fintech automated 400,000 qualification calls in 30 days without adding a single SDR.",
        "headline": "400K Calls Automated. 0 Extra SDRs.",
        "cta_type": "GET_QUOTE",
        "hook_angle": "Case Study Metric",
        "archetype": "founder_tweet",
        "profile": "fatiguing",
        "bg": "#0F172A",
        "accent": "#F59E0B",
    },
    {
        "ad_id": "238591000106",
        "ad_name": "Static_Checklist_70PctSavings_v2",
        "campaign_id": "238591000002",
        "campaign_name": "BlandAI_Retargeting_TOF",
        "adset_id": "238591000022",
        "adset_name": "Engaged_IG_FB_90D",
        "creative_format": "STATIC_IMAGE",
        "primary_text": "Cut support overhead 70% in 14 days: 24/7 coverage, instant Salesforce sync, and SOC2 compliance.",
        "headline": "Cut Support Overhead by 70% in 14 Days",
        "cta_type": "LEARN_MORE",
        "hook_angle": "ROI Checklist",
        "archetype": "checklist",
        "profile": "fatiguing",
        "bg": "#064E3B",
        "accent": "#34D399",
    },
    {
        "ad_id": "238591000109",
        "ad_name": "Static_DarkUI_ProductTour_v1",
        "campaign_id": "238591000003",
        "campaign_name": "BlandAI_Testing_Sandbox",
        "adset_id": "238591000032",
        "adset_name": "VP_Sales_Lookalike_2Pct",
        "creative_format": "STATIC_IMAGE",
        "primary_text": "See real-time call transcripts, packet-by-packet traces, and automated follow-ups in one command center.",
        "headline": "Your AI Voice Command Center",
        "cta_type": "BOOK_DEMO",
        "hook_angle": "Product UI",
        "archetype": "dashboard_ui",
        "profile": "testing",
        "bg": "#09090B",
        "accent": "#3B82F6",
    },
    {
        "ad_id": "238591000107",
        "ad_name": "Static_GenericFeature_API_v1",
        "campaign_id": "238591000003",
        "campaign_name": "BlandAI_Testing_Sandbox",
        "adset_id": "238591000031",
        "adset_name": "Dev_Tech_Leads_Broad",
        "creative_format": "STATIC_IMAGE",
        "primary_text": "Integrate our enterprise voice API with webhooks and custom JSON schemas in minutes.",
        "headline": "Enterprise Voice Infrastructure API",
        "cta_type": "LEARN_MORE",
        "hook_angle": "Generic Feature (No Hook)",
        "archetype": "feature_card",
        "profile": "loser",
        "bg": "#1F2937",
        "accent": "#9CA3AF",
    },
    {
        "ad_id": "238591000108",
        "ad_name": "UGC_TalkingHead_NoHook_v1",
        "campaign_id": "238591000003",
        "campaign_name": "BlandAI_Testing_Sandbox",
        "adset_id": "238591000031",
        "adset_name": "Dev_Tech_Leads_Broad",
        "creative_format": "VIDEO_UGC",
        "primary_text": "Hi everyone, today I want to talk about how AI is changing phone calls for businesses.",
        "headline": "Modernize Your Phone System",
        "cta_type": "LEARN_MORE",
        "hook_angle": "Weak Intro (Low Thumbstop)",
        "archetype": "feature_card",
        "profile": "loser",
        "bg": "#312E81",
        "accent": "#818CF8",
    },
]


def resolve_or_create_creative_asset(ad: dict) -> str:
    """Use explicit asset_file or {ad_id}.* if present; otherwise render a rich SVG archetype."""
    ADS_DIR.mkdir(parents=True, exist_ok=True)
    if ad.get("asset_file"):
        explicit = ADS_DIR / ad["asset_file"]
        if explicit.exists():
            return f"data/ads/{explicit.name}"

    for ext in ("mp4", "mov", "webm", "png", "jpg", "jpeg", "webp"):
        candidate = ADS_DIR / f"{ad['ad_id']}.{ext}"
        if candidate.exists():
            return f"data/ads/{candidate.name}"

    filename = f"{ad['ad_id']}.svg"
    out_path = ADS_DIR / filename
    archetype = ad.get("archetype", "feature_card")
    headline = html.escape(ad["headline"])
    cta = html.escape(ad["cta_type"].replace("_", " "))
    accent = ad["accent"]
    bg = ad["bg"]

    if archetype == "us_vs_them":
        body = f"""
        <rect width="1080" height="1080" fill="#F8FAFC"/>
        <text x="540" y="120" font-family="Arial, sans-serif" font-size="48" font-weight="900" fill="#0F172A" text-anchor="middle">Why Teams Switch to Bland</text>
        <rect x="64" y="180" width="452" height="720" rx="24" fill="#FEE2E2" stroke="#FCA5A5" stroke-width="3"/>
        <text x="290" y="255" font-family="Arial, sans-serif" font-size="34" font-weight="800" fill="#991B1B" text-anchor="middle">LEGACY CALL CENTER</text>
        <text x="104" y="345" font-family="Arial, sans-serif" font-size="28" fill="#7F1D1D">✗ $28/hr per agent</text>
        <text x="104" y="425" font-family="Arial, sans-serif" font-size="28" fill="#7F1D1D">✗ 6-week onboarding</text>
        <text x="104" y="505" font-family="Arial, sans-serif" font-size="28" fill="#7F1D1D">✗ 30% missed after 5 PM</text>
        <text x="104" y="585" font-family="Arial, sans-serif" font-size="28" fill="#7F1D1D">✗ Manual CRM logging</text>
        <rect x="564" y="180" width="452" height="720" rx="24" fill="#0F172A" stroke="{accent}" stroke-width="4"/>
        <text x="790" y="255" font-family="Arial, sans-serif" font-size="34" font-weight="800" fill="{accent}" text-anchor="middle">BLAND AI</text>
        <text x="604" y="345" font-family="Arial, sans-serif" font-size="28" fill="#F8FAFC">✓ $0.09/min all-in</text>
        <text x="604" y="425" font-family="Arial, sans-serif" font-size="28" fill="#F8FAFC">✓ Live in 30 days</text>
        <text x="604" y="505" font-family="Arial, sans-serif" font-size="28" fill="#F8FAFC">✓ 800K concurrent calls</text>
        <text x="604" y="585" font-family="Arial, sans-serif" font-size="28" fill="#F8FAFC">✓ One vendor, zero wrappers</text>
        <rect x="340" y="940" width="400" height="84" rx="16" fill="{accent}"/>
        <text x="540" y="993" font-family="Arial, sans-serif" font-size="28" font-weight="bold" fill="#FFFFFF" text-anchor="middle">{cta}</text>
        """
    elif archetype == "founder_tweet":
        body = f"""
        <rect width="1080" height="1080" fill="#0F172A"/>
        <rect x="88" y="180" width="904" height="620" rx="28" fill="#FFFFFF"/>
        <circle cx="176" cy="272" r="44" fill="{accent}"/>
        <text x="176" y="286" font-family="Arial, sans-serif" font-size="34" font-weight="bold" fill="#FFFFFF" text-anchor="middle">BA</text>
        <text x="244" y="264" font-family="Arial, sans-serif" font-size="30" font-weight="800" fill="#0F172A">Alex Rivera · VP Growth</text>
        <text x="244" y="302" font-family="Arial, sans-serif" font-size="24" fill="#64748B">@alexrivera_ops</text>
        <foreignObject x="136" y="350" width="808" height="300">
          <div xmlns="http://www.w3.org/1999/xhtml" style="font-family: Arial, sans-serif; font-size: 40px; font-weight: 600; color: #0F172A; line-height: 1.32;">
            We replaced 14 outbound SDR queues with Bland AI.<br/><br/>400,000 qualification calls in 30 days. 0 extra headcount.
          </div>
        </foreignObject>
        <text x="136" y="745" font-family="Arial, sans-serif" font-size="24" fill="#64748B">9:42 AM · 4.2M Views · 18.4K Reposts</text>
        <rect x="88" y="856" width="904" height="96" rx="18" fill="{accent}"/>
        <text x="540" y="916" font-family="Arial, sans-serif" font-size="32" font-weight="bold" fill="#0F172A" text-anchor="middle">{cta} — SEE THE CASE STUDY</text>
        """
    elif archetype == "checklist":
        body = f"""
        <rect width="1080" height="1080" fill="{bg}"/>
        <rect x="72" y="72" width="936" height="936" rx="32" fill="#022C22" stroke="{accent}" stroke-width="3"/>
        <text x="128" y="190" font-family="Arial, sans-serif" font-size="54" font-weight="900" fill="#FFFFFF">Cut Support Overhead 70%</text>
        <text x="128" y="254" font-family="Arial, sans-serif" font-size="32" fill="{accent}">In 14 Days — Without Sacrificing CSAT</text>
        <rect x="128" y="320" width="824" height="96" rx="16" fill="#064E3B"/>
        <text x="164" y="380" font-family="Arial, sans-serif" font-size="30" font-weight="bold" fill="#FFFFFF">✓ 24/7 Sub-400ms Voice Resolution</text>
        <rect x="128" y="444" width="824" height="96" rx="16" fill="#064E3B"/>
        <text x="164" y="504" font-family="Arial, sans-serif" font-size="30" font-weight="bold" fill="#FFFFFF">✓ Instant HubSpot &amp; Salesforce Sync</text>
        <rect x="128" y="568" width="824" height="96" rx="16" fill="#064E3B"/>
        <text x="164" y="628" font-family="Arial, sans-serif" font-size="30" font-weight="bold" fill="#FFFFFF">✓ SOC2 Type II &amp; HIPAA Guardrails</text>
        <rect x="128" y="692" width="824" height="96" rx="16" fill="#064E3B"/>
        <text x="164" y="752" font-family="Arial, sans-serif" font-size="30" font-weight="bold" fill="#FFFFFF">✓ Zero Missed Inbound Leads</text>
        <rect x="128" y="844" width="420" height="88" rx="16" fill="{accent}"/>
        <text x="338" y="899" font-family="Arial, sans-serif" font-size="30" font-weight="bold" fill="#022C22" text-anchor="middle">{cta}</text>
        """
    elif archetype == "dashboard_ui":
        body = f"""
        <rect width="1080" height="1080" fill="#09090B"/>
        <text x="96" y="136" font-family="Arial, sans-serif" font-size="52" font-weight="900" fill="#FFFFFF">{headline}</text>
        <rect x="96" y="190" width="888" height="600" rx="24" fill="#18181B" stroke="#27272A" stroke-width="3"/>
        <rect x="136" y="236" width="248" height="140" rx="16" fill="#09090B"/>
        <text x="160" y="286" font-family="Arial, sans-serif" font-size="22" fill="#A1A1AA">ACTIVE CALLS</text>
        <text x="160" y="346" font-family="Arial, sans-serif" font-size="48" font-weight="bold" fill="#3B82F6">14,820</text>
        <rect x="416" y="236" width="248" height="140" rx="16" fill="#09090B"/>
        <text x="440" y="286" font-family="Arial, sans-serif" font-size="22" fill="#A1A1AA">AVG LATENCY</text>
        <text x="440" y="346" font-family="Arial, sans-serif" font-size="48" font-weight="bold" fill="#10B981">340ms</text>
        <rect x="696" y="236" width="248" height="140" rx="16" fill="#09090B"/>
        <text x="720" y="286" font-family="Arial, sans-serif" font-size="22" fill="#A1A1AA">BOOKED RATE</text>
        <text x="720" y="346" font-family="Arial, sans-serif" font-size="48" font-weight="bold" fill="#F59E0B">38.4%</text>
        <rect x="136" y="416" width="808" height="330" rx="16" fill="#09090B"/>
        <text x="168" y="476" font-family="Arial, sans-serif" font-size="26" font-weight="bold" fill="#E4E4E7">LIVE TRANSCRIPT · CALL #88412</text>
        <text x="168" y="536" font-family="Arial, sans-serif" font-size="24" fill="#93C5FD">AI Agent: "I see you requested pricing—want Tuesday at 2 PM?"</text>
        <text x="168" y="592" font-family="Arial, sans-serif" font-size="24" fill="#D4D4D8">Lead: "Yes, Tuesday works great."</text>
        <text x="168" y="656" font-family="Arial, sans-serif" font-size="24" font-weight="bold" fill="#34D399">✓ Calendar Invite Sent &amp; HubSpot Deal Created</text>
        <rect x="96" y="850" width="360" height="86" rx="16" fill="{accent}"/>
        <text x="276" y="904" font-family="Arial, sans-serif" font-size="28" font-weight="bold" fill="#FFFFFF" text-anchor="middle">{cta}</text>
        """
    else:
        body = f"""
        <rect width="1080" height="1080" fill="{bg}"/>
        <rect x="72" y="72" width="936" height="936" rx="28" fill="none" stroke="{accent}" stroke-width="3" opacity="0.5"/>
        <foreignObject x="104" y="260" width="872" height="420">
          <div xmlns="http://www.w3.org/1999/xhtml" style="font-family: Arial, sans-serif; font-size: 58px; font-weight: 800; color: #FFFFFF; line-height: 1.2;">
            {headline}
          </div>
        </foreignObject>
        <rect x="104" y="840" width="320" height="84" rx="16" fill="{accent}"/>
        <text x="264" y="892" font-family="Arial, sans-serif" font-size="28" font-weight="bold" fill="#FFFFFF" text-anchor="middle">{cta}</text>
        """

    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="1080" viewBox="0 0 1080 1080">{body}</svg>\n'
    out_path.write_text(svg, encoding="utf-8")
    return f"data/ads/{filename}"


def generate_daily_rows(ad: dict, rng: random.Random, days: int = 21) -> list[tuple]:
    rows = []
    start_day = date.today() - timedelta(days=days)
    profile = ad["profile"]
    is_video = ad["creative_format"] == "VIDEO_UGC"

    for d in range(days):
        curr = start_day + timedelta(days=d)
        day_str = curr.isoformat()

        if profile == "top_winner":
            spend = rng.uniform(680, 950)
            ctr = rng.uniform(3.45, 4.15)
            freq = 1.10 + (d * 0.03)
            cpm = rng.uniform(19.0, 24.5)
            roas = rng.uniform(4.8, 6.2)
            thumb_r = rng.uniform(0.45, 0.56) if is_video else 0.0
            hold_r = rng.uniform(0.38, 0.49) if is_video else 0.0
        elif profile == "winner":
            spend = rng.uniform(450, 720)
            ctr = rng.uniform(2.35, 3.15)
            freq = 1.15 + (d * 0.04)
            cpm = rng.uniform(22.0, 28.5)
            roas = rng.uniform(3.3, 4.7)
            thumb_r = rng.uniform(0.32, 0.44) if is_video else 0.0
            hold_r = rng.uniform(0.30, 0.42) if is_video else 0.0
        elif profile == "fatiguing":
            spend = rng.uniform(350, 520)
            decay = max(0.45, 1.0 - (d / days) * 0.55)
            ctr = rng.uniform(2.1, 2.6) * decay
            freq = 1.4 + (d * 0.13)
            cpm = rng.uniform(25.0, 36.0)
            roas = rng.uniform(2.4, 3.1) * decay
            thumb_r = rng.uniform(0.25, 0.34) * decay if is_video else 0.0
            hold_r = rng.uniform(0.18, 0.26) * decay if is_video else 0.0
        elif profile == "loser":
            spend = rng.uniform(90, 180)
            ctr = rng.uniform(0.55, 0.95)
            freq = 1.1 + (d * 0.02)
            cpm = rng.uniform(30.0, 42.0)
            roas = rng.uniform(0.4, 0.9)
            thumb_r = rng.uniform(0.11, 0.17) if is_video else 0.0
            hold_r = rng.uniform(0.07, 0.13) if is_video else 0.0
        else:
            spend = rng.uniform(110, 160)
            ctr = rng.uniform(1.4, 1.9)
            freq = 1.05 + (d * 0.015)
            cpm = rng.uniform(24.0, 31.0)
            roas = rng.uniform(1.5, 2.2)
            thumb_r = 0.0
            hold_r = 0.0

        impressions = max(1, int((spend / cpm) * 1000))
        clicks = max(1, int(impressions * (ctr / 100.0)))
        cpc = round(spend / clicks, 2)
        v3s = int(impressions * thumb_r) if is_video else 0
        thru = int(v3s * hold_r) if is_video else 0
        revenue = round(spend * roas, 2)
        conversions = max(0, int(round(revenue / 250.0)))

        rows.append((
            ad["ad_id"],
            day_str,
            day_str,
            round(spend, 2),
            impressions,
            clicks,
            round(ctr, 3),
            cpc,
            round(cpm, 2),
            round(freq, 2),
            v3s,
            thru,
            conversions,
            revenue,
        ))
    return rows


def seed() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    rng = random.Random(42)
    conn = sqlite3.connect(DB_PATH)
    try:
        conn.execute(
            """
            CREATE TABLE ad_creatives (
                ad_id TEXT PRIMARY KEY,
                ad_name TEXT NOT NULL,
                campaign_id TEXT NOT NULL,
                campaign_name TEXT NOT NULL,
                adset_id TEXT NOT NULL,
                adset_name TEXT NOT NULL,
                creative_format TEXT NOT NULL,
                primary_text TEXT NOT NULL,
                headline TEXT NOT NULL,
                cta_type TEXT NOT NULL,
                image_path TEXT NOT NULL,
                hook_angle TEXT
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE daily_insights (
                ad_id TEXT NOT NULL,
                date_start TEXT NOT NULL,
                date_stop TEXT NOT NULL,
                spend REAL NOT NULL,
                impressions INTEGER NOT NULL,
                clicks INTEGER NOT NULL,
                ctr REAL NOT NULL,
                cpc REAL NOT NULL,
                cpm REAL NOT NULL,
                frequency REAL NOT NULL,
                video_3_sec_views INTEGER NOT NULL,
                thruplays INTEGER NOT NULL,
                conversions INTEGER NOT NULL,
                revenue REAL NOT NULL,
                PRIMARY KEY (ad_id, date_start)
            )
            """
        )

        for ad in SEED_ADS:
            img_rel_path = resolve_or_create_creative_asset(ad)
            conn.execute(
                "INSERT INTO ad_creatives VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    ad["ad_id"],
                    ad["ad_name"],
                    ad["campaign_id"],
                    ad["campaign_name"],
                    ad["adset_id"],
                    ad["adset_name"],
                    ad["creative_format"],
                    ad["primary_text"],
                    ad["headline"],
                    ad["cta_type"],
                    img_rel_path,
                    ad["hook_angle"],
                ),
            )
            daily_rows = generate_daily_rows(ad, rng, days=21)
            conn.executemany(
                "INSERT INTO daily_insights VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                daily_rows,
            )
        conn.commit()
    finally:
        conn.close()

    print(f"Seeded {len(SEED_ADS)} ad creatives and 21 days of Meta /insights telemetry -> {DB_PATH}")


if __name__ == "__main__":
    seed()
