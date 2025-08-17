from __future__ import annotations

from datetime import datetime
from typing import Iterable, List, Optional

from jinja2 import Template

from feedsense.core.config import load_config
from feedsense.storage.models import Analysis


EMAIL_TEMPLATE = Template(
    """
<html>
  <body>
    <h2>FeedSense Daily Digest</h2>
    {% if mocked %}<p>(Mocked sample)</p>{% endif %}
    {% for group, items in groups.items() %}
      <h3>{{ group }}</h3>
      <ol>
      {% for it in items %}
        <li>
          <div><strong>{{ it.summary.title }}</strong> — score {{ '%.0f' % it.analysis.score }}</div>
          <div><em>{{ it.summary.evidence }}</em></div>
          <ul>
            {% for b in it.summary.bullets %}
            <li>{{ b }}</li>
            {% endfor %}
          </ul>
          <div>Action: {{ it.summary.action.action }} {% if it.summary.link %} — <a href="{{ it.summary.link }}">Link</a>{% endif %}</div>
        </li>
      {% endfor %}
      </ol>
    {% endfor %}
  </body>
</html>
    """
)


def render_digest_html(items: Optional[List[dict]], mocked: bool, include_maybe: bool) -> str:
    config = load_config()
    if mocked:
        mock_items = [
            {
                "analysis": {"category": "JOB", "score": 88},
                "summary": {
                    "title": "New-grad SWE role in Toronto",
                    "bullets": ["Apply by end of week", "Message the recruiter"],
                    "action": {"action": "APPLY"},
                    "evidence": "We're hiring a new grad SWE in Toronto...",
                    "link": "https://example.com/job",
                },
            },
            {
                "analysis": {"category": "INSIGHT", "score": 74},
                "summary": {
                    "title": "Infra launch: scalable indexing",
                    "bullets": ["Bookmark and review in detail."],
                    "action": {"action": "LEARN"},
                    "evidence": "We launched a new indexing engine...",
                    "link": "https://example.com/blog",
                },
            },
        ]
        groups = {"Include": mock_items}
        return EMAIL_TEMPLATE.render(groups=groups, mocked=True)

    items = items or []
    items_sorted = sorted(items, key=lambda x: (x["analysis"].get("score") or 0, 0), reverse=True)
    include = [it for it in items_sorted if (it["analysis"].get("score") or 0) >= config.INCLUDE_THRESHOLD]
    maybe_items = [it for it in items_sorted if config.MAYBE_THRESHOLD <= (it["analysis"].get("score") or 0) < config.INCLUDE_THRESHOLD]
    groups = {"Include": include}
    if include_maybe:
        groups["Maybe"] = maybe_items
    return EMAIL_TEMPLATE.render(groups=groups, mocked=False)

