from __future__ import annotations

from datetime import datetime, timedelta, timezone

from feedsense.storage.ttl import purge_raw_html_older_than


class P:
    def __init__(self, captured_at, raw_html):
        self.captured_at = captured_at
        self.raw_html = raw_html


def test_purge_logic_monkeypatch(monkeypatch):
    posts = [
        P(datetime.now(timezone.utc) - timedelta(days=5), "<html>old</html>"),
        P(datetime.now(timezone.utc) - timedelta(days=1), "<html>new</html>"),
    ]

    class DummySession:
        def query(self, model):
            return self
        def filter(self, *args, **kwargs):
            return self
        def all(self):
            return posts[:1]
        def add(self, p):
            pass
        def commit(self):
            pass

    async def fake_get_session():
        yield DummySession()

    monkeypatch.setattr("feedsense.storage.ttl.get_session", fake_get_session)
    deleted = __import__("asyncio").get_event_loop().run_until_complete(purge_raw_html_older_than(3))
    assert deleted == 1

