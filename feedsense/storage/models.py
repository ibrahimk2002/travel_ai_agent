from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    LargeBinary,
    String,
    Text,
    UniqueConstraint,
    Index,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.engine import Engine


Base = declarative_base()


class Post(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, autoincrement=True)
    urn = Column(String(128), nullable=True)
    author = Column(String(256), nullable=True)
    role = Column(String(256), nullable=True)
    text = Column(Text, nullable=True)
    link = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=True)
    captured_at = Column(DateTime, nullable=False)
    raw_html = Column(Text, nullable=True)
    hash_norm = Column(String(64), nullable=False, unique=True)
    __table_args__ = (
        UniqueConstraint("urn", name="uq_posts_urn"),
        Index("ix_posts_captured_at", "captured_at"),
    )


class Analysis(Base):
    __tablename__ = "analyses"
    id = Column(Integer, primary_key=True, autoincrement=True)
    post_id = Column(Integer, index=True, nullable=False)
    category = Column(String(32), nullable=False)
    confidence = Column(Integer, nullable=True)
    score = Column(Integer, nullable=True)
    features_json = Column(Text, nullable=True)
    evidence = Column(Text, nullable=True)


class Summary(Base):
    __tablename__ = "summaries"
    id = Column(Integer, primary_key=True, autoincrement=True)
    post_id = Column(Integer, index=True, nullable=False)
    title = Column(String(256), nullable=True)
    bullets_json = Column(Text, nullable=True)
    action_json = Column(Text, nullable=True)
    link = Column(Text, nullable=True)
    delivered_at = Column(DateTime, nullable=True)


def ensure_indexes(engine: Engine) -> None:
    # SQLAlchemy will create indexes defined in models on create_all in SQLite
    pass

