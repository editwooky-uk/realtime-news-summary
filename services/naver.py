"""Naver News Search API client and date filtering."""

from __future__ import annotations

import html
import os
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Literal

import httpx

NAVER_NEWS_URL = "https://openapi.naver.com/v1/search/news.json"
KST = timezone(timedelta(hours=9))
Preset = Literal["none", "today", "week"]


def _clean_text(text: str) -> str:
    """Unescape HTML entities from API titles/descriptions."""
    return html.unescape(text.replace("<b>", "").replace("</b>", "").strip())


def _parse_pub_date(pub_date: str) -> datetime | None:
    """pubDate from Naver is RFC 1123, e.g. 'Wed, 09 Apr 2025 14:00:00 +0900'."""
    if not pub_date:
        return None
    try:
        dt = parsedate_to_datetime(pub_date)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=KST)
        return dt.astimezone(KST)
    except (TypeError, ValueError):
        return None


def _in_preset_range(dt: datetime | None, preset: Preset) -> bool:
    if preset == "none" or dt is None:
        return True
    now = datetime.now(KST)
    if preset == "today":
        start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        return dt >= start
    if preset == "week":
        start = now - timedelta(days=7)
        return dt >= start
    return True


async def search_news(
    query: str,
    *,
    client_id: str | None = None,
    client_secret: str | None = None,
    display: int = 100,
    preset: Preset = "none",
) -> list[dict[str, Any]]:
    """
    Search Naver News. When preset is today/week, results are filtered by pubDate in KST.
    Empty query uses a broad default for 'latest' style browsing.
    """
    cid = client_id or os.environ.get("NAVER_CLIENT_ID", "")
    secret = client_secret or os.environ.get("NAVER_CLIENT_SECRET", "")
    if not cid or not secret:
        raise ValueError("NAVER_CLIENT_ID and NAVER_CLIENT_SECRET must be set")

    q = (query or "").strip()
    if not q:
        q = "뉴스"  # broad default when no keyword

    params = {
        "query": q,
        "display": min(max(display, 1), 100),
        "start": 1,
        "sort": "date",
    }
    headers = {
        "X-Naver-Client-Id": cid,
        "X-Naver-Client-Secret": secret,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.get(NAVER_NEWS_URL, params=params, headers=headers)
        resp.raise_for_status()
        data = resp.json()

    items: list[dict[str, Any]] = []
    for item in data.get("items", []):
        title = _clean_text(item.get("title", ""))
        description = _clean_text(item.get("description", ""))
        link = item.get("link", "")
        pub_raw = item.get("pubDate", "")
        pub_dt = _parse_pub_date(pub_raw)
        if not _in_preset_range(pub_dt, preset):
            continue
        items.append(
            {
                "title": title,
                "description": description,
                "link": link,
                "pubDate": pub_raw,
            }
        )

    return items


def format_articles_for_llm(articles: list[dict[str, Any]], max_chars: int = 24000) -> str:
    """Concatenate articles into one prompt chunk with length cap."""
    parts: list[str] = []
    total = 0
    for i, a in enumerate(articles, start=1):
        block = (
            f"[{i}] 제목: {a['title']}\n"
            f"    요약: {a['description']}\n"
            f"    날짜: {a.get('pubDate', '')}\n"
        )
        if total + len(block) > max_chars:
            break
        parts.append(block)
        total += len(block)
    return "\n".join(parts)
