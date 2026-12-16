"""Meta Marketing API v21.0 client with automatic local SQLite demo fallback."""

import os
import sqlite3
from pathlib import Path
from typing import List, Tuple
import httpx
from .models import CreativeFormat, MetaAdCreative, MetaDailyInsight

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "meta_insights.db"


class MetaAdsClient:
    """Fetches ad creatives & daily insights from Meta Graph API or local demo DB."""

    def __init__(self, db_path: Path | None = None):
        self.access_token = os.getenv("META_ACCESS_TOKEN", "").strip()
        self.ad_account_id = os.getenv("META_AD_ACCOUNT_ID", "").strip()
        self.api_version = os.getenv("META_API_VERSION", "v21.0").strip()
        self.demo_mode = os.getenv("DEMO_MODE", "true").lower() == "true" or not self.access_token
        self.db_path = db_path or Path(os.getenv("DATABASE_PATH", str(DEFAULT_DB_PATH)))

    @property
    def source_name(self) -> str:
        return "demo_sqlite" if self.demo_mode else "live_meta_api"

    def fetch_creatives_and_insights(self) -> Tuple[List[MetaAdCreative], List[MetaDailyInsight]]:
        """Return (creatives, daily_insights) from live Meta API or local SQLite."""
        if not self.demo_mode:
            return self._fetch_from_meta_api()
        return self._fetch_from_sqlite()

    def _fetch_from_sqlite(self) -> Tuple[List[MetaAdCreative], List[MetaDailyInsight]]:
        if not self.db_path.exists():
            raise FileNotFoundError(
                f"Demo database not found at {self.db_path}. Run `python3 seed_meta_data.py` first."
            )
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            creative_rows = conn.execute("SELECT * FROM ad_creatives ORDER BY ad_id").fetchall()
            insight_rows = conn.execute(
                "SELECT * FROM daily_insights ORDER BY ad_id, date_start"
            ).fetchall()
        finally:
            conn.close()

        creatives = [
            MetaAdCreative(
                ad_id=r["ad_id"],
                ad_name=r["ad_name"],
                campaign_id=r["campaign_id"],
                campaign_name=r["campaign_name"],
                adset_id=r["adset_id"],
                adset_name=r["adset_name"],
                creative_format=CreativeFormat(r["creative_format"]),
                primary_text=r["primary_text"],
                headline=r["headline"],
                cta_type=r["cta_type"],
                image_path=r["image_path"],
                hook_angle=r["hook_angle"],
            )
            for r in creative_rows
        ]
        insights = [MetaDailyInsight(**dict(r)) for r in insight_rows]
        return creatives, insights

    def _fetch_from_meta_api(self) -> Tuple[List[MetaAdCreative], List[MetaDailyInsight]]:
        """Live Meta Marketing API v21.0 /insights + /ads call (requires ads_read token)."""
        base_url = f"https://graph.facebook.com/{self.api_version}/{self.ad_account_id}"
        fields = (
            "ad_id,ad_name,campaign_id,campaign_name,adset_id,adset_name,"
            "spend,impressions,clicks,ctr,cpc,cpm,frequency,"
            "actions,action_values,video_3_sec_watched_actions,video_thruplay_watched_actions"
        )
        params = {
            "access_token": self.access_token,
            "level": "ad",
            "date_preset": "last_21d",
            "time_increment": 1,
            "fields": fields,
            "limit": 200,
        }
        with httpx.Client(timeout=30.0) as client:
            resp = client.get(f"{base_url}/insights", params=params)
            resp.raise_for_status()
            rows = resp.json().get("data", [])

        insights: List[MetaDailyInsight] = []
        seen_ads: dict[str, MetaAdCreative] = {}
        for row in rows:
            ad_id = row["ad_id"]
            if ad_id not in seen_ads:
                seen_ads[ad_id] = MetaAdCreative(
                    ad_id=ad_id,
                    ad_name=row.get("ad_name", ad_id),
                    campaign_id=row.get("campaign_id", ""),
                    campaign_name=row.get("campaign_name", ""),
                    adset_id=row.get("adset_id", ""),
                    adset_name=row.get("adset_name", ""),
                    creative_format=CreativeFormat.STATIC_IMAGE,
                    primary_text="",
                    headline="",
                    image_path="",
                )
            conversions = self._extract_action_value(row.get("actions", []), "purchase")
            revenue = self._extract_action_value(row.get("action_values", []), "purchase")
            v3s = int(self._extract_action_value(row.get("video_3_sec_watched_actions", []), "video_view"))
            thru = int(self._extract_action_value(row.get("video_thruplay_watched_actions", []), "video_view"))
            insights.append(
                MetaDailyInsight(
                    ad_id=ad_id,
                    date_start=row["date_start"],
                    date_stop=row["date_stop"],
                    spend=float(row.get("spend", 0.0)),
                    impressions=int(row.get("impressions", 0)),
                    clicks=int(row.get("clicks", 0)),
                    ctr=float(row.get("ctr", 0.0)),
                    cpc=float(row.get("cpc", 0.0)),
                    cpm=float(row.get("cpm", 0.0)),
                    frequency=float(row.get("frequency", 1.0)),
                    video_3_sec_views=v3s,
                    thruplays=thru,
                    conversions=int(conversions),
                    revenue=float(revenue),
                )
            )
        return list(seen_ads.values()), insights

    @staticmethod
    def _extract_action_value(actions: list, action_type: str) -> float:
        for item in actions:
            if item.get("action_type") == action_type:
                return float(item.get("value", 0.0))
        return 0.0
