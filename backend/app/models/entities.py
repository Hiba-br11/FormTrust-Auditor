from datetime import datetime, timezone
from sqlalchemy import String, Integer, DateTime, Float, Text, ForeignKey, JSON, Boolean
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="Lecteur")  # Admin, Analyste, Lecteur
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)  # external id from CSV
    batch_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)

    nom: Mapped[str | None] = mapped_column(String(255))
    email_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    telephone_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    email_masked: Mapped[str | None] = mapped_column(String(255))
    telephone_masked: Mapped[str | None] = mapped_column(String(64))
    adresse: Mapped[str | None] = mapped_column(String(500))
    date: Mapped[str | None] = mapped_column(String(64))
    ip: Mapped[str | None] = mapped_column(String(64), index=True)
    user_agent: Mapped[str | None] = mapped_column(Text)
    duree_saisie_s: Mapped[float | None] = mapped_column(Float)
    message: Mapped[str | None] = mapped_column(Text)

    # normalized fields for rules
    nom_norm: Mapped[str | None] = mapped_column(String(255))
    email_canon: Mapped[str | None] = mapped_column(String(255), index=True)
    phone_e164: Mapped[str | None] = mapped_column(String(32), index=True)

    score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rule_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    model_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    score_source: Mapped[str] = mapped_column(String(20), nullable=False, default="rules")
    raisons: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    statut: Mapped[str] = mapped_column(String(20), nullable=False, default="a_revoir")  # a_revoir|doublon|suspect|legitime

    rule_version: Mapped[str] = mapped_column(String(32), nullable=False, default="rules-v1")
    model_version: Mapped[str | None] = mapped_column(String(32), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

    reviews: Mapped[list["Review"]] = relationship(back_populates="submission", cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    submission_id: Mapped[int] = mapped_column(ForeignKey("submissions.id", ondelete="CASCADE"), index=True, nullable=False)
    reviewer_email: Mapped[str] = mapped_column(String(255), nullable=False)
    reviewer_role: Mapped[str] = mapped_column(String(20), nullable=False)
    previous_statut: Mapped[str] = mapped_column(String(20), nullable=False)
    new_statut: Mapped[str] = mapped_column(String(20), nullable=False)
    rule_version: Mapped[str | None] = mapped_column(String(32))
    model_version: Mapped[str | None] = mapped_column(String(32))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))

    submission: Mapped["Submission"] = relationship(back_populates="reviews")


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor_email: Mapped[str | None] = mapped_column(String(255), index=True)
    actor_role: Mapped[str | None] = mapped_column(String(20))
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str | None] = mapped_column(String(64))
    details: Mapped[dict | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)
