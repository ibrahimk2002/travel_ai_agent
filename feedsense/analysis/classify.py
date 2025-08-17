from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Tuple

from feedsense.core.constants import EXCLUDE_KEYWORDS


CATEGORY_PATTERNS = {
    "JOB": re.compile(r"we['’]re hiring|apply|open role|new grad|entry|hiring|role\s+open", re.I),
    "CONNECTION": re.compile(r"DM me|referral|reach out|connect", re.I),
    "SKILL": re.compile(r"how to|tutorial|guide|repo|conference slides|slides|cheatsheet", re.I),
    "EVENT": re.compile(r"meetup|webinar|CFP|hackathon|conference|talk", re.I),
}

INSIGHT_HINTS = re.compile(r"funding|launch|released|announc|policy|infra|architecture|scaling", re.I)
EXCLUDE_RE = re.compile(r"(" + "|".join([re.escape(k) for k in EXCLUDE_KEYWORDS]) + r")", re.I)


@dataclass
class Classification:
    category: str
    confidence: float
    reasons: str


def classify_post(input_payload: Dict) -> Dict:
    post = input_payload["post"]
    text = (post.text or "") + " " + (post.link or "")

    if EXCLUDE_RE.search(text or ""):
        return {"post": post, "analysis": {"category": "OTHER", "confidence": 0.1, "reasons": "Excluded keyword"}}

    for cat, pat in CATEGORY_PATTERNS.items():
        if pat.search(text):
            return {"post": post, "analysis": {"category": cat, "confidence": 0.8, "reasons": f"Matched {cat}"}}

    if INSIGHT_HINTS.search(text):
        return {"post": post, "analysis": {"category": "INSIGHT", "confidence": 0.6, "reasons": "Insight hints"}}

    return {"post": post, "analysis": {"category": "OTHER", "confidence": 0.4, "reasons": "Fallback"}}

