"""Promotion reach numbers per platform (board card #1656).

    python lexicon/tools/promo/reach.py            # table in the terminal
    python lexicon/tools/promo/reach.py --html F   # write the page to F
    http://127.0.0.1:8123/promo/reach              # the same page live (serve_app, this PC only)

Three sources:
  1 clicks on the tracked links: lexicon/state/promo_clicks.jsonl (golinks.py), robots left out,
    one visitor counted once per day
  2 each platform's own numbers (views, likes, comments) typed into lexicon/docs/promo/platform_stats.csv
  3 subscribers: Patreon from its API when PATREON_CREATOR_TOKEN is in lexicon/.env (read only),
    方格子 typed into the same CSV (platform = vocus_subs; 方格子 has no API)
點擊率 here = unique visitors from the post ÷ the post's views; 轉換 = subscribe-button clicks ÷ visitors.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import html
import json
import sys
import urllib.request
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import golinks  # noqa: E402

ROOT = golinks.ROOT
STATS = ROOT / "lexicon" / "docs" / "promo" / "platform_stats.csv"
ENV_FILE = ROOT / "lexicon" / ".env"
CACHE = ROOT / "lexicon" / "state" / "promo_patreon.json"


def env(name: str) -> str:
    try:
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return ""


def clicks(days: int | None = None) -> list[dict]:
    if not golinks.CLICKS.exists():
        return []
    since = (dt.datetime.now() - dt.timedelta(days=days)).isoformat() if days else ""
    rows = []
    for line in golinks.CLICKS.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not row.get("bot") and row["t"] >= since:
            rows.append(row)
    return rows


def manual_stats() -> dict[str, dict]:
    """Latest views/likes/comments per platform code (the CSV may hold several posts per platform: summed,
    each post's last line wins)."""
    out: dict[str, dict] = defaultdict(lambda: {"views": 0, "likes": 0, "comments": 0, "posts": 0})
    if not STATS.exists():
        return out
    latest: dict[tuple, dict] = {}
    with STATS.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            if not row.get("platform"):
                continue
            latest[(row["platform"].strip(), (row.get("post_url") or "").strip())] = row
    for (code, _), row in latest.items():
        o = out[code]
        o["posts"] += 1
        for k in ("views", "likes", "comments"):
            try:
                o[k] += int(float(row.get(k) or 0))
            except ValueError:
                pass
        o["date"] = max(o.get("date", ""), row.get("date", ""))
    return out


def patreon_patrons() -> int | None:
    """Paid members from Patreon's API (creator access token, read only), cached 1 hour."""
    token = env("PATREON_CREATOR_TOKEN")
    if not token:
        return None
    try:
        cached = json.loads(CACHE.read_text(encoding="utf-8"))
        if dt.datetime.fromisoformat(cached["t"]) > dt.datetime.now() - dt.timedelta(hours=1):
            return cached["n"]
    except (OSError, ValueError, KeyError):
        pass
    req = urllib.request.Request("https://www.patreon.com/api/oauth2/v2/campaigns?fields%5Bcampaign%5D=patron_count",
                                 headers={"Authorization": f"Bearer {token}", "User-Agent": "deck-reach/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.loads(r.read())
        n = sum(c["attributes"].get("patron_count", 0) for c in data.get("data", []))
    except (OSError, ValueError, KeyError):
        return None
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps({"t": dt.datetime.now().isoformat(), "n": n}), encoding="utf-8")
    return n


def table(days: int | None = None) -> dict:
    links = golinks.load_links()
    rows = clicks(days)
    manual = manual_stats()
    per = {}
    codes = list(links["platforms"]) + ["other"]
    for code in codes:
        mine = [r for r in rows if r["code"] == code]
        visitors = {(r["t"][:10], r["v"]) for r in mine if r["kind"] == "visit"}
        out = defaultdict(set)
        for r in mine:
            if r["kind"] == "out":
                out[r["target"]].add((r["t"][:10], r["v"]))
        m = manual.get(code, {})
        views = m.get("views", 0)
        subscribe = len(out["vocus"]) + len(out["patreon"])
        per[code] = {"name": links["platforms"].get(code, {}).get("name", "其他／直接"),
                     "posts": m.get("posts", 0), "views": views, "likes": m.get("likes", 0),
                     "comments": m.get("comments", 0), "visitors": len(visitors),
                     "sample": len(out["sample"]), "vocus": len(out["vocus"]), "patreon": len(out["patreon"]),
                     "reach": (len(visitors) / views) if views else None,
                     "conversion": (subscribe / len(visitors)) if visitors else None,
                     "updated": m.get("date", "")}
    subs = {"patreon": patreon_patrons(), "vocus": None}
    vs = manual.get("vocus_subs")
    if vs and vs.get("posts"):
        subs["vocus"] = vs["views"]  # the CSV row for vocus_subs keeps the subscriber count in "views"
    daily = defaultdict(int)
    for r in rows:
        if r["kind"] == "visit":
            daily[r["t"][:10]] += 1
    return {"platforms": per, "subscribers": subs, "daily": dict(sorted(daily.items())[-30:]),
            "total_visitors": sum(p["visitors"] for p in per.values()), "generated": dt.datetime.now().isoformat(timespec="seconds")}


def pct(x) -> str:
    return "—" if x is None else f"{x * 100:.1f}%"


def render_html(days: int | None = None) -> str:
    t = table(days)
    base = golinks.load_links()["base"]
    rows = sorted(t["platforms"].items(), key=lambda kv: (-kv[1]["visitors"], -kv[1]["views"]))
    body = []
    for code, p in rows:
        body.append(
            f"<tr><td>{html.escape(p['name'])}<br><code>{base}/go/{code}</code></td>"
            f"<td>{p['posts'] or ''}</td><td>{p['views'] or '—'}</td><td>{p['likes'] or ''}</td>"
            f"<td><b>{p['visitors']}</b></td><td>{pct(p['reach'])}</td><td>{p['sample'] or ''}</td>"
            f"<td>{p['vocus'] or ''}</td><td>{p['patreon'] or ''}</td><td>{pct(p['conversion'])}</td>"
            f"<td>{html.escape(p['updated'])}</td></tr>")
    s = t["subscribers"]
    sub = lambda v, how: f"<b>{v}</b>" if v is not None else f"<span class=dim>{how}</span>"
    peak = max(t["daily"].values(), default=0) or 1
    bars = "".join(f"<div title='{d} {n}'><span style='height:{n / peak * 60:.0f}px'></span><i>{d[5:]}</i></div>"
                   for d, n in t["daily"].items()) or "<p class=dim>還沒有人點過宣傳連結</p>"
    period = f"最近 {days} 天" if days else "全部"
    return f"""<!DOCTYPE html><html lang="zh-Hant"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>宣傳觸及率</title>
<style>body{{font-family:-apple-system,"Microsoft JhengHei",sans-serif;margin:20px;color:#222}}
table{{border-collapse:collapse;font-size:14px;width:100%}}th,td{{border-bottom:1px solid #ddd;padding:6px 8px;text-align:right}}
th:first-child,td:first-child{{text-align:left}}code{{font-size:11px;color:#777}}.dim{{color:#999}}
.kpi{{display:flex;gap:24px;margin:12px 0 20px}}.kpi div{{font-size:13px;color:#555}}.kpi b{{display:block;font-size:26px;color:#222}}
.bars{{display:flex;align-items:flex-end;gap:3px;height:80px;margin:8px 0 24px}}.bars div{{display:flex;flex-direction:column;align-items:center}}
.bars span{{width:14px;background:#c8692c;display:block}}.bars i{{font-size:9px;color:#999;font-style:normal}}</style></head><body>
<h2>宣傳觸及率（{period}）</h2>
<div class=kpi><div>宣傳連結訪客<b>{t['total_visitors']}</b></div>
<div>方格子訂閱<b>{sub(s['vocus'], '手動填')}</b></div><div>Patreon 訂閱<b>{sub(s['patreon'], '需金鑰')}</b></div></div>
<div class=bars>{bars}</div>
<table><tr><th>平台／追蹤連結</th><th>貼文</th><th>觸及（觀看）</th><th>讚</th><th>訪客</th><th>點擊率</th>
<th>試用</th><th>方格子</th><th>Patreon</th><th>轉換</th><th>數字更新</th></tr>{''.join(body)}</table>
<p class=dim>觸及＝平台自己顯示的觀看／曝光數；點擊率＝從該平台點進落地頁的人 ÷ 觀看數；轉換＝點訂閱按鈕的人 ÷ 訪客。觀看、讚、方格子訂閱數填在
lexicon/docs/promo/platform_stats.csv。機器人（連結預覽）已排除，同一人同一天只算一次。產生時間 {t['generated']}</p>
</body></html>"""


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--days", type=int)
    ap.add_argument("--html")
    a = ap.parse_args()
    if a.html:
        Path(a.html).write_text(render_html(a.days), encoding="utf-8")
        print(a.html)
        return 0
    t = table(a.days)
    print(f"訪客合計 {t['total_visitors']}　方格子訂閱 {t['subscribers']['vocus']}　Patreon {t['subscribers']['patreon']}")
    for code, p in sorted(t["platforms"].items(), key=lambda kv: -kv[1]["visitors"]):
        print(f"{code:<10} 觀看 {p['views']:>6}  訪客 {p['visitors']:>5}  點擊 {pct(p['reach']):>6}  "
              f"試用 {p['sample']:>4}  訂閱鈕 {p['vocus'] + p['patreon']:>4}  轉換 {pct(p['conversion'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
