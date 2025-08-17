from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict

import numpy as np

from feedsense.core.constants import GEO_PATTERNS, SENIORITY_ENTRY, SENIORITY_SENIOR
from feedsense.analysis.skills import ResumeProfile
from feedsense.analysis.embed import EmbeddingService


def _cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    if a is None or b is None:
        return 0.0
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def _keyword_overlap(text: str, skills: list[str]) -> float:
    if not text:
        return 0.0
    text_l = text.lower()
    hits = sum(1 for s in skills if s.lower() in text_l)
    if not skills:
        return 0.0
    return min(1.0, hits / max(5, len(skills)))


def _geo_bonus(text: str) -> float:
    if not text:
        return 0.0
    for pat in GEO_PATTERNS:
        if re.search(pat, text, re.I):
            return 1.0  # +15 later
    if re.search(r"remote", text, re.I):
        return 0.0
    return 0.0


def _seniority_adjust(text: str) -> float:
    if not text:
        return 0.0
    entry = re.search(SENIORITY_ENTRY, text, re.I) is not None
    senior = re.search(SENIORITY_SENIOR, text, re.I) is not None
    if entry:
        return 1.0  # +10 later
    if senior and not entry:
        return -1.0  # -25 later
    return 0.0


def _recency_factor(captured_at: datetime) -> float:
    if not captured_at:
        return 0.5
    now = datetime.now(timezone.utc)
    age_days = max(0.0, (now - captured_at).total_seconds() / 86400.0)
    half_life = 3.0
    return 0.5 ** (age_days / half_life)


def score_post(payload: Dict, resume: ResumeProfile, embedder: EmbeddingService) -> Dict:
    post = payload["post"]
    category = payload["analysis"]["category"]
    text = post.text or ""

    # Resume similarity
    # If resume vector is missing, compute from skills string
    resume_text = " ".join(resume.skills)
    resume_vec = embedder.embed([resume_text])[0]
    post_vec = embedder.embed([text])[0]
    resume_sim = _cosine_similarity(resume_vec, post_vec)
    kw_overlap = _keyword_overlap(text, resume.skills)
    resume_component = max(resume_sim, kw_overlap)

    geo_component = _geo_bonus(text)
    seniority_component = _seniority_adjust(text)
    recency_component = _recency_factor(post.captured_at)
    trust_component = 0.0  # Heuristic placeholder

    score = 100.0 * (
        0.40 * resume_component +
        0.15 * geo_component +
        0.15 * (0.1 if seniority_component == 1.0 else ( -0.25 if seniority_component == -1.0 else 0.0)) +
        0.15 * recency_component +
        0.15 * trust_component
    )
    score = max(0.0, min(100.0, score))

    payload["analysis"] = {
        **payload["analysis"],
        "score": score,
        "features": {
            "resume_component": resume_component,
            "geo_component": geo_component,
            "seniority_component": seniority_component,
            "recency_component": recency_component,
            "trust_component": trust_component,
        },
    }
    return payload

