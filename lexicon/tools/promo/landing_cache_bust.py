"""Version stamps for the deck landing page's .js/.css (board card #1681).

Cloudflare keeps .js/.css for hours; index.html is served no-cache, so a ?v=<content hash> on every
script/stylesheet URL makes visitors fetch the new files as soon as they change. Run after editing
anything under docs/deck_landing:

    python lexicon/tools/promo/landing_cache_bust.py
"""
from __future__ import annotations

import hashlib
import re
from pathlib import Path

LANDING = Path(__file__).resolve().parents[3] / "docs" / "deck_landing"
REF = re.compile(r'((?:src|href)="|file: ")([\w./-]+\.(?:js|css))(?:\?v=[0-9a-f]*)?(")')


def stamp(text: str) -> str:
    def one(m: re.Match) -> str:
        f = LANDING / m.group(2)
        if not f.is_file():
            return m.group(0)
        v = hashlib.sha256(f.read_bytes()).hexdigest()[:10]
        return f"{m.group(1)}{m.group(2)}?v={v}{m.group(3)}"
    return REF.sub(one, text)


def main() -> None:
    # config first (it names the language files), then the page (it names config).
    for name in ("config/site.js", "index.html"):
        p = LANDING / name
        old = p.read_text(encoding="utf-8")
        new = stamp(old)
        if new != old:
            p.write_text(new, encoding="utf-8", newline="")
        print(name, "updated" if new != old else "unchanged")


if __name__ == "__main__":
    main()
