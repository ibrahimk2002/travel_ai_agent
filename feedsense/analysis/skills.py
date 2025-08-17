from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import List

import numpy as np
from pypdf import PdfReader

from feedsense.core.constants import SEED_SKILLS


@dataclass
class ResumeProfile:
    skills: List[str]
    vector: np.ndarray | None


async def extract_text_from_pdf(pdf_path: Path) -> str:
    if not pdf_path.exists():
        return ""
    reader = PdfReader(str(pdf_path))
    text = []
    for page in reader.pages:
        try:
            text.append(page.extract_text() or "")
        except Exception:
            continue
    return "\n".join(text)


def simple_skill_extract(text: str) -> List[str]:
    tokens = re.findall(r"[A-Za-z0-9\.\+#\-]+", text.lower())
    uniq = set(tokens)
    skills = set([s.lower() for s in SEED_SKILLS])
    for s in uniq:
        if len(s) < 2:
            continue
        if s in skills:
            continue
        # naive inclusion for demo
        if s in {"python", "react", "gcp", "aws", "postgres", "git", "go", "node.js"}:
            skills.add(s)
    return sorted(skills)


async def build_resume_profile() -> ResumeProfile:
    pdf_path = Path(__file__).resolve().parents[2] / "assets" / "resume.pdf"
    text = await extract_text_from_pdf(pdf_path)
    skills = simple_skill_extract(text)
    # Vector will be computed by EmbeddingService on demand
    return ResumeProfile(skills=skills, vector=None)

