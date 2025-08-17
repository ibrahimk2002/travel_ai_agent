from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List

from transformers import pipeline


def extract_evidence(text: str) -> str:
    if not text:
        return "Not specified"
    text = re.sub(r"\s+", " ", text).strip()
    # crude heuristic: take 240 chars around keywords
    m = re.search(r"hiring|apply|new grad|entry|remote|Toronto|NYC|Bay Area|California|San Francisco", text, re.I)
    if not m:
        return text[:240]
    i = max(0, m.start() - 120)
    j = min(len(text), m.end() + 120)
    return text[i:j]


_summarizer = None


def _get_summarizer():
    global _summarizer
    if _summarizer is None:
        try:
            _summarizer = pipeline("summarization", model="sshleifer/distilbart-cnn-12-6")
        except Exception:
            _summarizer = None
    return _summarizer


def generate_title(text: str) -> str:
    model = _get_summarizer()
    if model is None or not text:
        return (text or "").strip()[:120]
    out = model(text[:1024], max_length=32, min_length=8, do_sample=False)
    title = out[0]["summary_text"].strip()[:120]
    return title


def build_actions(category: str, post) -> Dict:
    if category == "JOB" and post.link:
        return {"action": "APPLY", "payload": {"url": post.link}}
    if category == "CONNECTION":
        note = f"Hi {post.author} — new-grad SWE in Toronto; liked your post. May I connect?"
        return {"action": "CONNECT", "payload": {"note": note[:200]}}
    if category == "SKILL":
        return {"action": "LEARN", "payload": {"url": post.link or "Not specified"}}
    if category == "EVENT":
        return {"action": "REMIND", "payload": {"when": "Not specified"}}
    return {"action": "LEARN", "payload": {"url": post.link or "Not specified"}}


def summarizer(payload: Dict) -> Dict:
    post = payload["post"]
    analysis = payload["analysis"]
    text = post.text or ""
    evidence = extract_evidence(text)
    title = generate_title(text)
    bullets: List[str] = []
    if analysis["category"] == "JOB":
        bullets.append("Apply if aligned with your skills and geo focus.")
    if analysis["category"] == "CONNECTION":
        bullets.append("Message the author with a concise note.")
    if not bullets:
        bullets.append("Bookmark and review in detail.")

    action = build_actions(analysis["category"], post)

    payload["summary"] = {
        "post_id": post.id,
        "title": title,
        "bullets": bullets,
        "action": action,
        "evidence": evidence,
        "link": post.link,
    }
    return payload

