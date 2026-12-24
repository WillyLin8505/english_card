"""word_check dashboard (owner 12/22, card #1692 item 7): one page that shows where the French deck stands.

    python lexicon/tools/deck/dashboard.py [--report lexicon/state/word_check.json] [--out lexicon/exports/word_check_dashboard.html]

Runs word_check on the owner's Anki (a copy, Anki may stay open) unless --report is given, then writes a self-contained
HTML page: pass rate per check, counts, and every failing word with its reason. Manager republishes it as the
「法文牌組進度」 artifact after every import, so the owner sees the state without asking.
"""
from __future__ import annotations

import argparse
import html
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEXICON = HERE.parents[1]
OUT = LEXICON / "exports" / "word_check_dashboard.html"
LABEL = {"fields": "基本欄位", "audio": "發音 1", "audio2": "發音 2", "examples": "10 句例句", "anim": "動畫",
         "pron": "發音聽得對", "derived": "衍生字英文"}

CSS = """
:root{--bg:#fbf9f4;--fg:#2a2622;--muted:#7a7268;--line:#e6e0d6;--ok:#4f8a5b;--warn:#c98a2e;--bad:#b9524a;--card:#fff}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#1b1917;--fg:#efe9df;--muted:#a39a8e;--line:#36312c;--ok:#7fc08a;--warn:#e0a85a;--bad:#e07a71;--card:#24211e;color-scheme:dark}}
:root[data-theme=dark]{--bg:#1b1917;--fg:#efe9df;--muted:#a39a8e;--line:#36312c;--ok:#7fc08a;--warn:#e0a85a;--bad:#e07a71;--card:#24211e;color-scheme:dark}
body{background:var(--bg);color:var(--fg);font:15px/1.55 -apple-system,"Noto Sans TC","PingFang TC",system-ui,sans-serif;margin:0;
 padding-block:24px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
main{max-width:760px;margin:0 auto;display:grid;gap:20px}
h1{font-size:1.5rem;margin:0;text-wrap:balance}h2{font-size:1.05rem;margin:0 0 8px}
.sub{color:var(--muted);font-size:.9rem}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}
.tile{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px;min-width:0}
.tile b{display:block;font-size:1.6rem;line-height:1.1}.tile span{color:var(--muted);font-size:.85rem}
.bars{display:grid;gap:8px}.bar{display:grid;grid-template-columns:7.5em 1fr 4em;align-items:center;gap:10px}
.track{background:var(--line);border-radius:6px;height:12px;overflow:hidden}.fill{height:100%;border-radius:6px}
.ok{background:var(--ok)}.warn{background:var(--warn)}.bad{background:var(--bad)}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:10px 14px}
summary{cursor:pointer;font-weight:600}ul{margin:8px 0 0;padding-left:1.2em}li{margin:2px 0;overflow-wrap:anywhere}
li span{color:var(--muted)}
"""


def build(rep: dict, when: str) -> str:
    notes, ok = rep["notes"], rep["pass"]
    rates = rep["rates"]
    fails = rep.get("fail_by_check", {})
    anim_needed = notes - rep.get("anim_not_needed", 0)
    anim_have = anim_needed - fails.get("anim", 0)
    bars = []
    for k, label in LABEL.items():
        r = rates.get(k, 100.0)
        cls = "ok" if r >= 99.9 else "warn" if r >= 90 else "bad"
        bars.append(f'<div class="bar"><span>{label}</span><div class="track"><div class="fill {cls}" style="width:{r}%"></div></div><span>{r:g} %</span></div>')
    by_check: dict[str, list[str]] = {}
    for w, probs in rep.get("words", {}).items():
        for p in probs:
            key = next((k for k, lab in LABEL.items() if lab and k in p.lower()), None)
            if "動畫" in p: key = "anim"
            elif "發音聽" in p: key = "pron"
            elif "衍生" in p: key = "derived"
            elif "例句" in p: key = "examples"
            elif "發音" in p: key = "audio"
            else: key = key or "fields"
            by_check.setdefault(key, {}).setdefault(w, []).append(html.escape(p))
    details = "".join(
        f'<details><summary>{LABEL[k]}：{len(v)} 個字沒過</summary><ul>'
        + "".join(f"<li>{html.escape(w)} <span>— {'；'.join(ps)}</span></li>" for w, ps in v.items())
        + '</ul></details>'
        for k, v in sorted(by_check.items(), key=lambda x: -len(x[1])))
    return f"""<title>法文牌組進度</title>
<meta name="claude:viewport-fit-sides" content="cover">
<style>{CSS}</style>
<main>
<header><h1>法文牌組進度</h1><div class="sub">word_check 於 {when} 檢查主人的 Anki（{html.escape(str(rep.get('input', '')))}）</div></header>
<section class="tiles">
<div class="tile"><b>{notes}</b><span>個字</span></div>
<div class="tile"><b>{ok}</b><span>全部通過</span></div>
<div class="tile"><b>{anim_have} / {anim_needed}</b><span>有動畫（另 {rep.get('anim_not_needed', 0)} 字不做動畫{f"；其中 {rep['anim_marked']} 個沒過審、先放進去並標示「未過審」" if rep.get('anim_marked') else ''}）</span></div>
<div class="tile"><b>{len(rep.get('words', {}))}</b><span>個字還有問題</span></div>
</section>
<section><h2>每項檢查的通過率</h2><div class="bars">{"".join(bars)}</div></section>
<section><h2>還沒過的字和原因</h2>{details or '<div class="sub">全部通過</div>'}</section>
</main>"""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--report")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args(argv)
    rep_path = Path(a.report) if a.report else LEXICON / "state" / "word_check.json"
    if not a.report:
        subprocess.run([sys.executable, str(HERE / "word_check.py"), "--quiet", "--report", str(rep_path)])
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(rep, time.strftime("%m/%d %H:%M")), encoding="utf-8")
    print(out, "| pass", rep["pass"], "/", rep["notes"], rep["rates"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
