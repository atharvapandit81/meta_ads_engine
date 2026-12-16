"""Creative performance & fatigue scoring engine."""

from collections import defaultdict
from typing import Dict, List
from .models import AdStatus, MetaAdCreative, MetaDailyInsight, ScoredAdSummary


def score_ads(
    creatives: List[MetaAdCreative], insights: List[MetaDailyInsight]
) -> List[ScoredAdSummary]:
    """Aggregate daily Meta insights per ad and classify into WINNER / FATIGUING / TESTING / KILL."""
    by_ad: Dict[str, List[MetaDailyInsight]] = defaultdict(list)
    for row in insights:
        by_ad[row.ad_id].append(row)

    results: List[ScoredAdSummary] = []
    for ad in creatives:
        rows = sorted(by_ad.get(ad.ad_id, []), key=lambda r: r.date_start)
        if not rows:
            continue

        total_spend = sum(r.spend for r in rows)
        total_impressions = sum(r.impressions for r in rows)
        total_clicks = sum(r.clicks for r in rows)
        total_v3s = sum(r.video_3_sec_views for r in rows)
        total_thru = sum(r.thruplays for r in rows)
        total_conversions = sum(r.conversions for r in rows)
        total_revenue = sum(r.revenue for r in rows)

        avg_ctr = (total_clicks / total_impressions * 100.0) if total_impressions else 0.0
        avg_cpc = (total_spend / total_clicks) if total_clicks else 0.0
        avg_frequency = sum(r.frequency for r in rows) / len(rows)
        latest_frequency = rows[-1].frequency
        thumbstop_rate = (total_v3s / total_impressions * 100.0) if total_impressions else 0.0
        hold_rate = (total_thru / total_v3s * 100.0) if total_v3s else 0.0
        cpa = (total_spend / total_conversions) if total_conversions else total_spend
        roas = (total_revenue / total_spend) if total_spend else 0.0

        first_3_ctr = sum(r.ctr for r in rows[:3]) / min(3, len(rows))
        last_3_ctr = sum(r.ctr for r in rows[-3:]) / min(3, len(rows))
        ctr_delta_pct = (
            ((last_3_ctr - first_3_ctr) / first_3_ctr) * 100.0 if first_3_ctr > 0 else 0.0
        )

        status, recommendation = _classify_ad(
            roas=roas,
            avg_ctr=avg_ctr,
            latest_frequency=latest_frequency,
            ctr_delta_pct=ctr_delta_pct,
            total_spend=total_spend,
        )

        results.append(
            ScoredAdSummary(
                ad_id=ad.ad_id,
                ad_name=ad.ad_name,
                campaign_name=ad.campaign_name,
                adset_name=ad.adset_name,
                creative_format=ad.creative_format,
                primary_text=ad.primary_text,
                headline=ad.headline,
                cta_type=ad.cta_type,
                image_path=ad.image_path,
                hook_angle=ad.hook_angle,
                total_spend=round(total_spend, 2),
                total_impressions=total_impressions,
                total_clicks=total_clicks,
                avg_ctr=round(avg_ctr, 2),
                avg_cpc=round(avg_cpc, 2),
                avg_frequency=round(avg_frequency, 2),
                latest_frequency=round(latest_frequency, 2),
                thumbstop_rate=round(thumbstop_rate, 2),
                hold_rate=round(hold_rate, 2),
                total_conversions=total_conversions,
                cpa=round(cpa, 2),
                roas=round(roas, 2),
                ctr_delta_pct=round(ctr_delta_pct, 1),
                status=status,
                recommendation=recommendation,
            )
        )

    return sorted(results, key=lambda x: x.roas, reverse=True)


def _classify_ad(
    roas: float,
    avg_ctr: float,
    latest_frequency: float,
    ctr_delta_pct: float,
    total_spend: float,
) -> tuple[AdStatus, str]:
    if latest_frequency >= 2.8 and ctr_delta_pct <= -20.0:
        return (
            AdStatus.FATIGUING,
            "Frequency > 2.8 & CTR decayed >20%. Deconstruct angle & generate 6 fresh static/UGC variants.",
        )
    if roas >= 2.8 and avg_ctr >= 1.8:
        return (
            AdStatus.WINNER,
            "High ROAS & CTR. Scale budget 20% and clone winning hook into new static formats.",
        )
    if total_spend >= 1500 and roas < 1.2:
        return (
            AdStatus.KILL,
            "Below break-even ROAS after significant spend. Pause ad & reallocate budget.",
        )
    return (
        AdStatus.TESTING,
        "Gathering statistical significance. Hold spend steady for 48h.",
    )
