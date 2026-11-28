from datetime import datetime, timezone
import requests
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.news import NewsItem, NewsSyncRun
from app.services.news import SOURCE, fetch_sebi_feed, parse_sebi_feed, store_news

router = APIRouter(prefix="/news", tags=["market-intelligence"])


@router.post("/sync/sebi")
def sync_sebi(db: Session = Depends(get_db)):
    run = NewsSyncRun(source=SOURCE, status="running", received=0, created=0, updated=0, skipped=0)
    db.add(run)
    db.commit()
    db.refresh(run)
    run_id = run.id
    try:
        items, skipped = parse_sebi_feed(fetch_sebi_feed())
        created, updated = store_news(db, items)
        run.received, run.created, run.updated, run.skipped = len(items) + skipped, created, updated, skipped
        run.status = "completed"
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        db.rollback()
        run = db.get(NewsSyncRun, run_id)
        run.status, run.error_summary, run.completed_at = "failed", type(exc).__name__, datetime.now(timezone.utc)
        db.commit()
        message = "Could not reach SEBI; check the backend's network and DNS." if isinstance(exc, requests.RequestException) else "SEBI feed could not be processed."
        raise HTTPException(status_code=502, detail=f"{message} (run {run_id})") from exc


@router.get("")
def list_news(limit: int = Query(default=50, ge=1, le=200), offset: int = Query(default=0, ge=0), db: Session = Depends(get_db)):
    items = db.scalars(select(NewsItem).order_by(NewsItem.published_at.desc().nullslast(), NewsItem.id.desc()).offset(offset).limit(limit)).all()
    return {"items": items, "limit": limit, "offset": offset}


@router.get("/sync-runs")
def news_sync_runs(limit: int = Query(default=10, ge=1, le=100), db: Session = Depends(get_db)):
    return {"items": db.scalars(select(NewsSyncRun).order_by(NewsSyncRun.id.desc()).limit(limit)).all()}


@router.post("/{news_id}/explain")
def explain_news(news_id: int, force: bool = False, db: Session = Depends(get_db)):
    from app.core.config import get_settings
    from app.services.news_explanation import SourceError, fetch_article, explain_article

    item = db.get(NewsItem, news_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Update not found.")
    if item.explanation and not force:
        return {"explanation": item.explanation, "source_url": item.url, "model": item.explanation_model, "created_at": item.explanation_created_at, "cached": True}
    settings = get_settings()
    if not settings.openai_api_key:
        raise HTTPException(status_code=503, detail="Set OPENAI_API_KEY in backend/.env and restart the backend.")
    try:
        source_text = fetch_article(item.url)
        explanation = explain_article(settings.openai_api_key, settings.openai_model, item.title, source_text)
    except SourceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    from hashlib import sha256
    item.explanation = explanation
    item.explanation_model = settings.openai_model
    item.explanation_source_hash = sha256(source_text.encode("utf-8")).hexdigest()
    item.explanation_created_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(item)
    return {"explanation": explanation, "source_url": item.url, "model": item.explanation_model, "created_at": item.explanation_created_at, "cached": False}
