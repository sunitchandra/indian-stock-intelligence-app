from dataclasses import dataclass
from datetime import date, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.candle import Candle
from app.models.data_quality_issue import DataQualityIssue
from app.services.kite import IST

DAILY_CANDLE_DATASET = "daily_candles"


@dataclass(frozen=True)
class DetectedIssue:
    issue_type: str
    severity: str
    reference_timestamp: datetime | None
    details: str


def _ist_datetime(value: datetime) -> datetime:
    return value.replace(tzinfo=IST) if value.tzinfo is None else value.astimezone(IST)


def _weekdays_between(start: date, end: date) -> int:
    """Count weekdays in [start, end); exchange holidays remain warnings until Step 2.6."""
    return sum(1 for offset in range((end - start).days) if (start + timedelta(days=offset)).weekday() < 5)


def detect_daily_candle_issues(candles: list[Candle], holidays: set[date] | None = None, verified_years: set[int] | None = None) -> list[DetectedIssue]:
    if not candles:
        return [DetectedIssue("no_candles", "error", None, "No daily candles are stored for this instrument.")]
    issues: list[DetectedIssue] = []
    holidays = holidays or set()
    verified_years = verified_years or set()
    previous: Candle | None = None
    for candle in candles:
        timestamp = _ist_datetime(candle.timestamp)
        if timestamp.time() != datetime.min.time():
            issues.append(DetectedIssue("unexpected_daily_timestamp", "warning", timestamp, "Daily candle timestamp is not midnight IST."))
        if min(candle.open, candle.high, candle.low, candle.close) < 0 or candle.volume < 0:
            issues.append(DetectedIssue("negative_candle_value", "error", timestamp, "Candle contains a negative price or volume."))
        if candle.high < max(candle.open, candle.close) or candle.low > min(candle.open, candle.close) or candle.high < candle.low:
            issues.append(DetectedIssue("invalid_ohlc", "error", timestamp, "OHLC values violate high/low bounds."))
        if previous:
            previous_date = _ist_datetime(previous.timestamp).date()
            current_date = timestamp.date()
            if current_date <= previous_date:
                issues.append(DetectedIssue("non_increasing_timestamp", "error", timestamp, "Daily candle timestamps are not strictly increasing."))
            elif _weekdays_between(previous_date + timedelta(days=1), current_date) > 0:
                missing = [previous_date + timedelta(days=n) for n in range(1, (current_date - previous_date).days)
                           if (previous_date + timedelta(days=n)).weekday() < 5 and previous_date + timedelta(days=n) not in holidays]
                if missing:
                    unverified = sorted({day.year for day in missing if day.year not in verified_years})
                    note = f" Calendar not verified for {', '.join(map(str, unverified))}." if unverified else ""
                    issues.append(DetectedIssue("missing_weekday_candles", "warning", timestamp, f"Possible missing candles on {len(missing)} weekday(s) between {previous_date.isoformat()} and {current_date.isoformat()}.{note} An instrument may also not have traded."))
        previous = candle
    return issues


def persist_validation_issues(db: Session, instrument_id: int, issues: list[DetectedIssue]) -> list[DataQualityIssue]:
    now = datetime.now(IST)
    open_issues = db.scalars(
        select(DataQualityIssue).where(
            DataQualityIssue.dataset == DAILY_CANDLE_DATASET,
            DataQualityIssue.instrument_id == instrument_id,
            DataQualityIssue.status == "open",
        )
    ).all()
    def key(issue):
        return (issue.issue_type, _ist_datetime(issue.reference_timestamp) if issue.reference_timestamp else None)

    current_keys = {key(issue) for issue in issues}
    for existing in open_issues:
        if key(existing) not in current_keys:
            existing.status = "resolved"
            existing.resolved_at = now

    existing_by_key = {key(issue): issue for issue in open_issues if issue.status == "open"}
    result: list[DataQualityIssue] = []
    for detected in issues:
        issue = existing_by_key.get(key(detected))
        if issue is None:
            issue = DataQualityIssue(
                dataset=DAILY_CANDLE_DATASET,
                instrument_id=instrument_id,
                issue_type=detected.issue_type,
                severity=detected.severity,
                reference_timestamp=detected.reference_timestamp,
                details=detected.details,
                status="open",
                last_detected_at=now,
            )
            db.add(issue)
        else:
            issue.severity = detected.severity
            issue.details = detected.details
            issue.last_detected_at = now
        result.append(issue)
    db.commit()
    for issue in result:
        db.refresh(issue)
    return result
