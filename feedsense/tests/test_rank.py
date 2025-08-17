from __future__ import annotations

import numpy as np

from feedsense.analysis.rank import score_post
from feedsense.analysis.skills import ResumeProfile
from feedsense.analysis.embed import EmbeddingService


class DummyEmbed(EmbeddingService):
    def __init__(self):
        self.dim = 4
    @classmethod
    async def create(cls, model_name: str):
        return cls()
    def embed(self, texts):
        # trivial: encode length as vector
        return np.array([[len(texts[0])]*4], dtype="float32")
    async def persist(self):
        pass


def make_post(text: str):
    class P:
        def __init__(self, text):
            self.text = text
            import datetime
            self.captured_at = datetime.datetime.now(datetime.timezone.utc)
    return P(text)


def test_entry_level_boost():
    post = make_post("New grad role in Toronto")
    payload = {"post": post, "analysis": {"category": "JOB"}}
    resume = ResumeProfile(skills=["python"], vector=None)
    embedder = DummyEmbed()
    out = score_post(payload, resume, embedder)
    assert out["analysis"]["score"] > 10

