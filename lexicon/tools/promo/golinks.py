"""Tracked promotion links and the deck landing page (board card #1656), served by serve_app.py.

    /go/<code>            a post on platform <code> → counted → landing page /deck?src=<code>&utm_…
    /go/<code>/<target>   a button on the landing page → counted → 方格子 / Patreon / free sample
    /deck/files/<name>    the free 200-word deck (.apkg) and its credits page
    /deck                 landing page (docs/deck_landing/index.html + its GIFs)
    /promo/reach          the numbers (local only: serve_app's key check)

Platforms and targets: lexicon/docs/promo/links.json. Clicks: lexicon/state/promo_clicks.jsonl, one line per
click with a daily-salted visitor hash (no IP address is stored). Link-preview robots are logged as bots and
left out of the counts. Kept apart from serve_app so a mistake here can't break the dictionary server.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import secrets
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LINKS = ROOT / "lexicon" / "docs" / "promo" / "links.json"
CLICKS = ROOT / "lexicon" / "state" / "promo_clicks.jsonl"
SALT = ROOT / "lexicon" / "state" / "promo_salt.json"
LANDING = ROOT / "docs" / "deck_landing"
# Files of the free deck, built into lexicon/exports/free_deck (too big for git): /deck/files/<name>, only these names.
FREE_DECK = ROOT / "lexicon" / "exports" / "free_deck"
FREE_FILES = {"hamster_french_free200.apkg": "application/octet-stream", "credits.html": "text/html; charset=utf-8"}
BOT_WORDS = ("bot", "crawl", "spider", "preview", "facebookexternalhit", "slurp", "embedly", "whatsapp",
             "telegram", "discord", "redditbot", "headless", "python-", "curl/", "wget", "monitor")
LANDING_TYPES = {".html": "text/html; charset=utf-8", ".gif": "image/gif", ".webp": "image/webp",
                 ".png": "image/png", ".jpg": "image/jpeg", ".css": "text/css; charset=utf-8",
                 ".js": "text/javascript; charset=utf-8", ".mp3": "audio/mpeg"}  # card #1681: config, texts, demo audio


def load_links() -> dict:
    return json.loads(LINKS.read_text(encoding="utf-8"))


def is_bot(user_agent: str) -> bool:
    ua = (user_agent or "").lower()
    return not ua or any(w in ua for w in BOT_WORDS)


def daily_salt(today: str) -> str:
    """A new random salt each day, so a visitor hash can't be followed across days."""
    try:
        data = json.loads(SALT.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if data.get("day") != today:
        data = {"day": today, "salt": secrets.token_hex(16)}
        SALT.parent.mkdir(parents=True, exist_ok=True)
        SALT.write_text(json.dumps(data), encoding="utf-8")
    return data["salt"]


def log_click(code: str, kind: str, target: str | None, headers, client_ip: str) -> None:
    now = dt.datetime.now()
    ip = headers.get("CF-Connecting-IP") or client_ip or ""
    ua = headers.get("User-Agent", "")
    visitor = hashlib.sha256(f"{daily_salt(now.date().isoformat())}|{ip}|{ua}".encode()).hexdigest()[:12]
    ref = urllib.parse.urlsplit(headers.get("Referer", "")).hostname or ""
    row = {"t": now.isoformat(timespec="seconds"), "code": code, "kind": kind, "target": target,
           "v": visitor, "ref": ref, "bot": is_bot(ua), "country": headers.get("CF-IPCountry", "")}
    CLICKS.parent.mkdir(parents=True, exist_ok=True)
    with CLICKS.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def utm(url: str, platform: dict, code: str, content: str | None = None) -> str:
    parts = urllib.parse.urlsplit(url)
    query = urllib.parse.parse_qsl(parts.query)
    query += [("utm_source", platform.get("utm_source", code)), ("utm_medium", platform.get("utm_medium", "social")),
              ("utm_campaign", platform.get("utm_campaign", "deck_launch"))]
    if content:
        query.append(("utm_content", content))
    return urllib.parse.urlunsplit(parts._replace(query=urllib.parse.urlencode(query)))


def route(path: str, headers, client_ip: str) -> tuple[int, dict, bytes] | None:
    """(status, headers, body) for /go/… and /deck…, None for any other path."""
    if path.startswith("/go/"):
        parts = [p for p in path[4:].split("/") if p]
        links = load_links()
        code = parts[0].lower() if parts else ""
        platform = links["platforms"].get(code)
        if platform is None:  # unknown code: still land on the page, counted as "other"
            code, platform = "other", {"utm_source": "other"}
        if len(parts) > 1:
            target = parts[1].lower()
            dest = links["targets"].get(target) or ""
            log_click(code, "out", target, headers, client_ip)
            location = utm(dest, platform, code, target) if dest else f"/deck?src={code}&soon={target}"
        else:
            log_click(code, "visit", None, headers, client_ip)
            location = utm(f"/deck?src={code}", platform, code)
        return 302, {"Location": location, "Cache-Control": "no-store", "Referrer-Policy": "no-referrer"}, b""
    if path in ("/deck", "/deck/"):
        path = "/deck/index.html"
    if path.startswith("/deck/"):
        name = path[len("/deck/"):]
        if name.startswith("files/") and name[6:] in FREE_FILES:
            name = name[6:]
            file = FREE_DECK / name
            if not file.is_file():
                return 404, {"Content-Type": "text/plain; charset=utf-8"}, b"not found"
            head = {"Content-Type": FREE_FILES[name], "Cache-Control": "no-cache"}
            if name.endswith(".apkg"):
                head["Content-Disposition"] = f'attachment; filename="{name}"'
            return 200, head, file.read_bytes()
        file = (LANDING / name).resolve()
        if not file.is_relative_to(LANDING.resolve()) or not file.is_file() or file.suffix not in LANDING_TYPES:
            return 404, {"Content-Type": "text/plain; charset=utf-8"}, b"not found"
        cache = "no-cache" if file.suffix == ".html" else "public, max-age=86400"
        return 200, {"Content-Type": LANDING_TYPES[file.suffix], "Cache-Control": cache}, file.read_bytes()
    return None
