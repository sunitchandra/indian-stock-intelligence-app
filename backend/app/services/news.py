"""Minimal source-specific SEBI RSS ingestion. No arbitrary feed URLs."""
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from html.parser import HTMLParser
from urllib.parse import urlparse
import xml.etree.ElementTree as ET

import requests
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models.news import NewsItem

SEBI_FEED = "https://www.sebi.gov.in/sebirss.xml"
SOURCE = "SEBI"
MAX_FEED_BYTES = 2_000_000


class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str):
        self.parts.append(data)


def text_only(value: str) -> str:
    parser = TextOnly()
    parser.feed(value)
    return " ".join(" ".join(parser.parts).split())


def parse_published(value: str) -> datetime | None:
    if not value:
        return None
    try:
        result = parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        try:
            result = datetime.strptime(value.strip(), "%d %b, %Y %z")
        except ValueError:
            return None
    return result if result.tzinfo else None


def parse_sebi_feed(data: bytes) -> tuple[list[dict], int]:
    if len(data) > MAX_FEED_BYTES or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("Invalid or oversized RSS feed")
    root = ET.fromstring(data)
    channel = root.find("channel") if root.tag == "rss" else None
    if channel is None:
        raise ValueError("Unexpected SEBI RSS format")
    items, skipped, seen = [], 0, set()
    for element in channel.findall("item"):
        title = text_only(element.findtext("title") or "")[:500]
        url = (element.findtext("link") or "").strip()
        parsed = urlparse(url)
        if not title or len(url) > 2048 or parsed.scheme != "https" or parsed.hostname not in {"www.sebi.gov.in", "sebi.gov.in"} or url in seen:
            skipped += 1
            continue
        seen.add(url)
        summary = text_only(element.findtext("description") or "")[:2000] or None
        items.append({"source": SOURCE, "title": title, "url": url, "summary": summary,
                      "published_at": parse_published(element.findtext("pubDate") or "")})
    return items, skipped


def fetch_sebi_feed() -> bytes:
    with requests.get(SEBI_FEED, headers={"User-Agent": "IndianStockIntelligence/0.1"},
                      timeout=(5, 20), allow_redirects=False, stream=True) as response:
        response.raise_for_status()
        if response.is_redirect:
            raise ValueError("Unexpected feed redirect")
        chunks, length = [], 0
        for chunk in response.iter_content(16384):
            length += len(chunk)
            if length > MAX_FEED_BYTES:
                raise ValueError("RSS feed exceeds size limit")
            chunks.append(chunk)
        return b"".join(chunks)


def store_news(db: Session, items: list[dict]) -> tuple[int, int]:
    if not items:
        return 0, 0
    existing = {row.url: row for row in db.scalars(select(NewsItem).where(
        NewsItem.source == SOURCE, NewsItem.url.in_([item["url"] for item in items])))}
    created = updated = 0
    for item in items:
        row = existing.get(item["url"])
        if row is None:
            db.add(NewsItem(**item))
            created += 1
        else:
            row.title, row.summary, row.published_at = item["title"], item["summary"], item["published_at"]
            row.fetched_at = datetime.now(timezone.utc)
            updated += 1
    db.commit()
    return created, updated
