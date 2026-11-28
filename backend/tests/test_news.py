from datetime import timedelta
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session
from app.db.base import Base
from app.models.news import NewsItem
from app.services.news import parse_published, parse_sebi_feed, store_news

FEED = b'''<rss><channel>
<item><title>First update</title><link>https://www.sebi.gov.in/news/one.html</link><description>&lt;b&gt;Details&lt;/b&gt;</description><pubDate>27 Nov, 2026 +0530</pubDate></item>
<item><title>Duplicate</title><link>https://www.sebi.gov.in/news/one.html</link></item>
<item><title>External link</title><link>https://not-sebi.example/story</link></item>
</channel></rss>'''


def test_parse_official_feed_date_sanitization_and_duplicates():
    items, skipped = parse_sebi_feed(FEED)
    assert len(items) == 1 and skipped == 2
    assert items[0]["summary"] == "Details"
    assert items[0]["published_at"].utcoffset() == timedelta(hours=5, minutes=30)
    assert parse_published("invalid date") is None
    with pytest.raises(ValueError):
        parse_sebi_feed(b'<!DOCTYPE rss [<!ENTITY x "x">]><rss><channel/></rss>')


def test_repeated_feed_sync_updates_without_duplicates():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        items, _ = parse_sebi_feed(FEED)
        assert store_news(db, items) == (1, 0)
        items[0]["title"] = "Revised headline"
        assert store_news(db, items) == (0, 1)
        assert db.scalar(select(func.count()).select_from(NewsItem)) == 1
        assert db.scalar(select(NewsItem)).title == "Revised headline"
