from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import List, Optional

from bs4 import BeautifulSoup

from feedsense.storage.models import Post


def stable_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _normalize_text(text: str) -> str:
    t = re.sub(r"\s+", " ", text).strip()
    return t


def parse_posts_from_html(html: str) -> List[Post]:
    soup = BeautifulSoup(html, "html.parser")
    results: List[Post] = []

    # LinkedIn feed posts use various selectors; keep it heuristic and read-only
    candidates = soup.select("div.feed-shared-update-v2, div.update-components-actor, article")
    seen_urns: set[str] = set()

    for node in candidates:
        try:
            urn = None
            urn_attr = node.get("data-urn") or node.get("data-id") or None
            if urn_attr:
                urn = str(urn_attr)

            author_name = None
            author_role = None
            author_el = node.select_one("span.update-components-actor__name, span.feed-shared-actor__title, a.app-aware-link")
            if author_el:
                author_name = _normalize_text(author_el.get_text(" "))

            text_el = node.select_one("div.update-components-text, div.feed-shared-text, div.break-words")
            text = _normalize_text(text_el.get_text(" ")) if text_el else ""

            link_el = node.select_one("a[href]")
            link_url = link_el["href"] if link_el else None

            # engagement counts are optional
            reactions = None
            comments = None

            created_at = datetime.now(timezone.utc)
            captured_at = datetime.now(timezone.utc)

            norm_basis = f"{text}|{link_url or ''}"
            hash_norm = stable_hash(norm_basis)
            if urn and urn in seen_urns:
                continue
            seen_urns.add(urn or hash_norm)

            raw_html = str(node)

            post = Post(
                urn=urn,
                author=author_name or "Unknown",
                role=author_role,
                text=text,
                link=link_url,
                created_at=created_at,
                captured_at=captured_at,
                raw_html=raw_html,
                hash_norm=hash_norm,
            )
            results.append(post)
        except Exception:
            continue

    return results

