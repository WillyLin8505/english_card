"""card #1668: /ai/translate forwards one bounded chunk to the tagger, refuses when paused."""
import pytest
from fastapi import HTTPException

from app import qwen_proxy as q


def body(**kw):
    d = dict(kind="example", items=[{"id": "0", "text": "run"}])
    d.update(kw)
    return q.TranslateBody(**d)


def test_caps_and_kind():
    with pytest.raises(HTTPException) as e:
        q.forward(body(items=[{"id": str(i), "text": "x"} for i in range(q.MAX_ITEMS + 1)]))
    assert e.value.status_code == 413
    with pytest.raises(HTTPException) as e:
        q.forward(body(kind="../x"))
    assert e.value.status_code == 400
    with pytest.raises(HTTPException) as e:
        q.forward(body(items=[]))
    assert e.value.status_code == 400


def test_paused_refuses(monkeypatch):
    monkeypatch.setattr(q.agent_pause, "is_paused", lambda n: True)
    with pytest.raises(HTTPException) as e:
        q.forward(body())
    assert e.value.status_code == 423


def test_forwards_with_key_server_side(monkeypatch):
    seen = {}
    monkeypatch.setattr(q.agent_pause, "is_paused", lambda n: False)
    monkeypatch.setattr(q.config, "AI_KEY", "k")
    monkeypatch.setattr(q.http, "post_json", lambda src, url, payload, **kw: seen.update(url=url, kw=kw) or {"items": []})
    assert q.forward(body()) == {"items": []}
    assert seen["url"].endswith("/translate") and seen["kw"]["headers"]["X-API-Key"] == "k"
