from __future__ import annotations

from feedsense.analysis.classify import classify_post


class Dummy:
    def __init__(self, text, link=None):
        self.text = text
        self.link = link


def test_job_detection():
    post = Dummy("We're hiring a new grad SWE in NYC")
    out = classify_post({"post": post})
    assert out["analysis"]["category"] == "JOB"


def test_exclude_keyword():
    post = Dummy("Senior Director role")
    out = classify_post({"post": post})
    assert out["analysis"]["category"] == "OTHER"

