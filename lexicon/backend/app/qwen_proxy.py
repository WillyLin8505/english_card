"""Controlled Qwen entry for dispatched agents (card #1668, 問題回報 #1971).

Agents may only call the 5173 proxy (-> /api). The tagger's /translate needs the
LEXICON_AI_KEY, which agents must never hold, so this route forwards one bounded
chunk server-side: POST /ai/translate. Refuses while Qwen is paused on the board
(423), caps the chunk at MAX_ITEMS and only passes the kinds the fill scripts use.
"""
from __future__ import annotations

import re

from fastapi import HTTPException
from pydantic import BaseModel, Field as PField

from . import agent_pause, config
from .adapters import http

MAX_ITEMS = 40  # the tagger's own per-request limit


class TranslateBody(BaseModel):
    lang: str = "en"
    native: str = "zh-TW"
    kind: str
    items: list[dict] = PField(default_factory=list)
    activity: str = ""


def forward(body: TranslateBody) -> dict:
    if not re.fullmatch(r"[a-z_]{1,24}", body.kind):
        raise HTTPException(400, "kind 格式不對")
    if not body.items:
        raise HTTPException(400, "items 不能是空的")
    if len(body.items) > MAX_ITEMS:
        raise HTTPException(413, f"一次最多 {MAX_ITEMS} 筆")
    if agent_pause.is_paused("Qwen"):
        raise HTTPException(423, "Qwen 已在看板暫停")
    if not config.AI_KEY:
        raise HTTPException(503, "未設定 LEXICON_AI_KEY")
    payload = {"lang": body.lang, "native": body.native, "kind": body.kind, "items": body.items}
    try:
        return http.post_json("ai_translate", config.AI_URL.rstrip("/") + "/translate", payload,
                              timeout=900, headers={"X-API-Key": config.AI_KEY,
                                                    "X-Activity": (body.activity or f"agent {body.kind}")[:120]})
    except http.SourceError as exc:
        raise HTTPException(502, f"Qwen 呼叫失敗：{exc}")


def register(app, auth):
    @app.post("/ai/translate", dependencies=[auth])
    def post_ai_translate(body: TranslateBody):
        return forward(body)
