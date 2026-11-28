from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class IngestionRun(Base):
    __tablename__ = "ingestion_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    job_type: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    instrument_id: Mapped[int | None] = mapped_column(ForeignKey("instruments.id", ondelete="SET NULL"), nullable=True, index=True)
    interval: Mapped[str | None] = mapped_column(String(20), nullable=True)
    requested_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    requested_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    candles_received: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    candles_created: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    candles_updated: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    candles_rejected: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
