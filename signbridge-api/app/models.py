"""Database tables."""

from datetime import datetime, timezone

from sqlalchemy import DateTime, Float, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Meta(Base):
    """Small key/value table. Holds the global vocabulary version number."""

    __tablename__ = "meta"

    key: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[int] = mapped_column(Integer, default=0)


class Concept(Base):
    """One language-neutral sign concept, e.g. 'water'."""

    __tablename__ = "concepts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    category: Mapped[str] = mapped_column(String(64))
    hint: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # draft -> approved (validated by a practitioner) -> retired
    status: Mapped[str] = mapped_column(String(16), default="draft")
    # The global vocabulary version at which this concept last changed.
    updated_version: Mapped[int] = mapped_column(Integer, default=0)

    labels: Mapped[list["Label"]] = relationship(
        back_populates="concept", cascade="all, delete-orphan"
    )
    assets: Mapped[list["Asset"]] = relationship(
        back_populates="concept", cascade="all, delete-orphan"
    )


class Label(Base):
    """The word for a concept in one language ('si', 'ta' or 'en')."""

    __tablename__ = "labels"

    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"), primary_key=True)
    lang: Mapped[str] = mapped_column(String(2), primary_key=True)
    text: Mapped[str] = mapped_column(String(200))

    concept: Mapped[Concept] = relationship(back_populates="labels")


class Asset(Base):
    """A sign video / GIF stored on this server for a concept."""

    __tablename__ = "assets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    concept_id: Mapped[str] = mapped_column(ForeignKey("concepts.id"))
    kind: Mapped[str] = mapped_column(String(16))  # 'video' or 'gif' or 'image'
    filename: Mapped[str] = mapped_column(String(200))
    sha256: Mapped[str] = mapped_column(String(64))
    bytes: Mapped[int] = mapped_column(Integer)

    concept: Mapped[Concept] = relationship(back_populates="assets")


class Release(Base):
    """A published TFLite model. The highest version is the current one."""

    __tablename__ = "releases"

    version: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_filename: Mapped[str] = mapped_column(String(200))
    model_sha256: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Feedback(Base):
    """An opt-in correction sent from the app. No video, no device identifiers."""

    __tablename__ = "feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    predicted_id: Mapped[str] = mapped_column(String(64))
    corrected_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
