from __future__ import annotations

import os
from datetime import datetime
from pathlib import Path

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text, create_engine
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

Base = declarative_base()


class Essay(Base):
    __tablename__ = "essays"

    id = Column(Integer, primary_key=True)
    essay_text = Column(Text, nullable=False)
    word_count = Column(Integer)
    structure = Column(Float)
    clarity = Column(Float)
    argument = Column(Float)
    grammar = Column(Float)
    # New criteria (v2.0)
    cohesion = Column(Float)
    originality = Column(Float)
    conciseness = Column(Float)
    overall = Column(Float)
    grade = Column(String(3))
    essay_type = Column(String(20))
    graded_at = Column(DateTime, default=datetime.utcnow)

    suggestions = relationship(
        "Suggestion",
        back_populates="essay",
        cascade="all, delete-orphan",
        order_by="Suggestion.id",
    )


class Suggestion(Base):
    __tablename__ = "suggestions"

    id = Column(Integer, primary_key=True)
    essay_id = Column(Integer, ForeignKey("essays.id", ondelete="CASCADE"), nullable=False)
    suggestion = Column(Text, nullable=False)

    essay = relationship("Essay", back_populates="suggestions")


class WritingProfile(Base):
    __tablename__ = "writing_profile"

    id = Column(Integer, primary_key=True)
    total_submissions = Column(Integer, default=0)
    avg_structure = Column(Float, default=0.0)
    avg_clarity = Column(Float, default=0.0)
    avg_argument = Column(Float, default=0.0)
    avg_grammar = Column(Float, default=0.0)
    avg_cohesion = Column(Float, default=0.0)
    avg_originality = Column(Float, default=0.0)
    avg_conciseness = Column(Float, default=0.0)
    weakest_criterion = Column(String(20), default="")
    strongest_criterion = Column(String(20), default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


def get_db_path() -> Path:
    default_path = Path(__file__).resolve().parents[1] / "essays.db"
    configured = Path(os.getenv("ESSAY_GRADER_DB_PATH", default_path)).resolve()
    configured.parent.mkdir(parents=True, exist_ok=True)
    return configured


engine = create_engine(
    f"sqlite:///{get_db_path()}",
    future=True,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False, future=True)


def init_db() -> None:
    """Create tables if missing, or migrate if schema has changed."""
    import sqlite3

    db_path = get_db_path()

    if db_path.exists():
        # Check if existing DB has the new columns
        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.execute("PRAGMA table_info(essays)")
            existing_columns = {row[1] for row in cursor.fetchall()}
            conn.close()

            required_columns = {"cohesion", "originality", "conciseness", "essay_type"}
            missing = required_columns - existing_columns

            if missing and existing_columns:
                # Schema is outdated — drop and recreate
                print(f"[DB] Schema migration: adding missing columns {missing}")
                db_path.unlink()
                # Recreate engine with fresh DB
                global engine, SessionLocal
                engine = create_engine(
                    f"sqlite:///{db_path}",
                    future=True,
                    connect_args={"check_same_thread": False},
                )
                SessionLocal = sessionmaker(
                    bind=engine, autoflush=False, expire_on_commit=False, future=True
                )
                print("[DB] Old database removed, creating fresh schema")
        except Exception as e:
            print(f"[DB] Migration check error: {e}")

    Base.metadata.create_all(engine)


def _serialize_essay(essay: Essay) -> dict[str, object]:
    return {
        "id": essay.id,
        "essay_text": essay.essay_text,
        "word_count": essay.word_count,
        "structure": essay.structure,
        "clarity": essay.clarity,
        "argument": essay.argument,
        "grammar": essay.grammar,
        "cohesion": essay.cohesion,
        "originality": essay.originality,
        "conciseness": essay.conciseness,
        "overall": essay.overall,
        "grade": essay.grade,
        "essay_type": essay.essay_type,
        "graded_at": essay.graded_at.isoformat() if essay.graded_at else None,
        "suggestions": [suggestion.suggestion for suggestion in essay.suggestions],
    }


def save_essay_result(essay_text: str, result: dict[str, object]) -> dict[str, object]:
    with SessionLocal() as session:
        essay = Essay(
            essay_text=essay_text,
            word_count=int(result["word_count"]),
            structure=float(result["structure"]["score"]),
            clarity=float(result["clarity"]["score"]),
            argument=float(result["argument"]["score"]),
            grammar=float(result["grammar"]["score"]),
            cohesion=float(result.get("cohesion", {}).get("score", 0)) if isinstance(result.get("cohesion"), dict) else float(result.get("cohesion", 0) or 0),
            originality=float(result.get("originality", {}).get("score", 0)) if isinstance(result.get("originality"), dict) else float(result.get("originality", 0) or 0),
            conciseness=float(result.get("conciseness", {}).get("score", 0)) if isinstance(result.get("conciseness"), dict) else float(result.get("conciseness", 0) or 0),
            overall=float(result["overall"]),
            grade=str(result["grade"]),
            essay_type=str(result.get("essay_type", "")),
        )
        session.add(essay)
        session.flush()

        for suggestion in result.get("suggestions", []):
            session.add(Suggestion(essay_id=essay.id, suggestion=suggestion))

        session.commit()
        session.refresh(essay)
        _ = list(essay.suggestions)

        # Update writing profile
        try:
            from profile_engine import update_writing_profile
            update_writing_profile(session, result)
            session.commit()
        except Exception:
            pass

        return _serialize_essay(essay)


def list_essay_history() -> list[dict[str, object]]:
    with SessionLocal() as session:
        essays = session.query(Essay).order_by(Essay.graded_at.desc()).all()
        for essay in essays:
            _ = list(essay.suggestions)
        return [_serialize_essay(essay) for essay in essays]


def delete_essay_record(essay_id: int) -> bool:
    with SessionLocal() as session:
        essay = session.get(Essay, essay_id)
        if essay is None:
            return False

        session.delete(essay)
        session.commit()
        return True
