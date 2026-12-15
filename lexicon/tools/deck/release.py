"""One-command monthly release of the paid Anki deck (board card #1655).

    python lexicon/tools/deck/release.py                 # newest build → publish (the one action)
    python lexicon/tools/deck/release.py --dry-run       # same steps, R2 simulated in a local folder
    python lexicon/tools/deck/release.py --resume        # retry the last unfinished release from its failed step
    python lexicon/tools/deck/release.py check-r2        # after the keys are in lexicon/.env: tiny upload test
    python lexicon/tools/deck/release.py posted v2027.01 # you pasted both posts → release closed
    python lexicon/tools/deck/release.py status          # last releases and their steps

Steps (each one is logged; a failed step stops the release and says which step and how to retry):
  1 build     newest .apkg from the packager (lexicon/tools/deck/build_deck.py, card #1646) or --apkg
  2 check     opens the deck, counts notes / media / GIFs, compares GUIDs with the last release:
              a removed or changed GUID would wipe subscribers' progress, so it stops the release
  3 test      update test (old → review → new) when lexicon/tools/deck/update_test.py exists (card #1648)
  4 upload    R2 (S3 API, keys from lexicon/.env), 3 tries; no keys or --dry-run → local folder
  5 link      monthly download link with a random part (last month's link stops working, step 8)
  6 posts     方格子 and Patreon post drafts with this month's numbers (neither site has a post API)
  7 announce  opens both editors with the text on the clipboard (--open) and waits for `posted`
  8 retire    deletes the release before last from R2 (old links expire; the files stay in the build folder)

Keys are read from the environment or lexicon/.env and never printed:
  R2_ACCOUNT_ID, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY, R2_BUCKET, R2_PUBLIC_BASE (e.g. https://decks.example.com)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LEXICON = ROOT / "lexicon"
ENV_FILE = LEXICON / ".env"
BUILD_DIR = LEXICON / "exports" / "deck_build"
STATE_ROOT = LEXICON / "state" / "deck_releases"
TEMPLATES = HERE / "templates"
SERIES = "delf"
STEPS = ["build", "check", "test", "upload", "link", "posts", "announce", "retire"]
STEP_NAMES = {"build": "取得牌組檔", "check": "檢查牌組", "test": "更新測試", "upload": "上傳 R2",
              "link": "產生下載連結", "posts": "產生貼文草稿", "announce": "發文", "retire": "下架舊連結"}
EDITORS = {"vocus": "https://vocus.cc/", "patreon": "https://www.patreon.com/posts/new"}
R2_KEYS = ("R2_ACCOUNT_ID", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY", "R2_BUCKET")


class StepFailed(Exception):
    pass


# ---------------------------------------------------------------- settings / keys

def env(name: str) -> str:
    if os.environ.get(name):
        return os.environ[name].strip()
    try:
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if line.strip().startswith(name + "="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    except OSError:
        pass
    return ""


def r2_ready() -> bool:
    return all(env(k) for k in R2_KEYS)


# ---------------------------------------------------------------- state

class Release:
    """lexicon/state/deck_releases/[dryrun/]<version>/state.json + releases.jsonl."""

    def __init__(self, version: str, dry_run: bool):
        self.version = version
        self.dry_run = dry_run
        self.root = STATE_ROOT / "dryrun" if dry_run else STATE_ROOT
        self.dir = self.root / version
        self.path = self.dir / "state.json"
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
        else:
            self.data = {"version": version, "dry_run": dry_run, "series": SERIES,
                         "created": now(), "steps": {}, "info": {}}

    def save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def log(self, text: str):
        self.dir.mkdir(parents=True, exist_ok=True)
        with (self.dir / "release.log").open("a", encoding="utf-8") as f:
            f.write(f"{now()} {text}\n")
        print(text, flush=True)

    @property
    def info(self) -> dict:
        return self.data["info"]

    def step(self, name: str) -> dict:
        return self.data["steps"].setdefault(name, {"status": "pending"})

    def finished(self) -> bool:
        return all(self.step(s)["status"] in ("done", "skipped") for s in STEPS)


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


def history(root: Path) -> list[dict]:
    path = root / "releases.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def append_history(rel: Release, outcome: str):
    rel.root.mkdir(parents=True, exist_ok=True)
    info = rel.info
    row = {"time": now(), "version": rel.version, "outcome": outcome, "dry_run": rel.dry_run,
           "file": info.get("file_name"), "bytes": info.get("bytes"), "notes": info.get("notes"),
           "new": info.get("new_notes"), "changed": info.get("changed_notes"), "gifs": info.get("gifs"),
           "key": info.get("r2_key"), "test": rel.step("test")["status"]}
    with (rel.root / "releases.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def previous_release(rel: Release) -> dict | None:
    """The last release that reached its subscribers (announced), other than this one."""
    for row in reversed(history(rel.root)):
        if row["version"] != rel.version and row["outcome"] == "published":
            state = rel.root / row["version"] / "state.json"
            if state.exists():
                return json.loads(state.read_text(encoding="utf-8"))
    return None


def next_version(dry_run: bool) -> str:
    root = STATE_ROOT / "dryrun" if dry_run else STATE_ROOT
    base = dt.date.today().strftime("v%Y.%m")
    version, n = base, 1
    while (root / version / "state.json").exists():
        state = json.loads((root / version / "state.json").read_text(encoding="utf-8"))
        if not all(state["steps"].get(s, {}).get("status") in ("done", "skipped") for s in STEPS):
            return version  # an unfinished release this month: carry on with it
        n += 1
        version = f"{base}.{n}"
    return version


# ---------------------------------------------------------------- 1 build

def step_build(rel: Release, args) -> str:
    if args.apkg:
        path = Path(args.apkg).resolve()
    elif rel.info.get("apkg") and Path(rel.info["apkg"]).exists():
        path = Path(rel.info["apkg"])
    else:
        builder = HERE / "build_deck.py"
        if builder.exists():
            out = subprocess.run([sys.executable, str(builder), "--out", str(BUILD_DIR)],
                                 capture_output=True, text=True, encoding="utf-8", errors="replace")
            if out.returncode:
                raise StepFailed(f"打包器 build_deck.py 失敗（exit {out.returncode}）：{out.stderr.strip()[-400:]}")
        candidates = sorted(BUILD_DIR.glob("*.apkg"), key=lambda p: p.stat().st_mtime)
        if not candidates:
            raise StepFailed(f"找不到牌組檔：{BUILD_DIR} 裡沒有 .apkg（打包器是卡 #1646），或用 --apkg 指定")
        path = candidates[-1]
    if not path.is_file() or path.suffix != ".apkg":
        raise StepFailed(f"不是 .apkg 檔：{path}")
    rel.info["apkg"] = str(path)
    return f"{path.name}（{path.stat().st_size / 1e6:.1f} MB）"


# ---------------------------------------------------------------- 2 check

def read_deck(path: Path) -> dict:
    """Notes (guid → hash of the fields), media counts. Legacy .anki2/.anki21 collections only;
    .anki21b (zstd) needs the zstandard package."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        coll = next((n for n in ("collection.anki21", "collection.anki2") if n in names), None)
        if coll is None:
            if "collection.anki21b" in names:
                try:
                    import zstandard  # noqa: F401
                except ImportError as e:
                    raise StepFailed("這個 .apkg 是新格式（anki21b），要先 pip install zstandard") from e
                coll = "collection.anki21b"
            else:
                raise StepFailed("檔案裡沒有 collection.anki2／anki21，不是 Anki 牌組")
        try:
            media = json.loads(z.read("media") or b"{}") if "media" in names else {}
        except ValueError:
            media = {}  # new-format media map (protobuf): counted from the files instead
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "c.sqlite"
            raw = z.read(coll)
            if coll.endswith("b"):
                import zstandard
                raw = zstandard.ZstdDecompressor().decompress(raw, max_output_size=2 << 30)
            db.write_bytes(raw)
            con = sqlite3.connect(db)
            try:
                rows = con.execute("select guid, flds from notes").fetchall()
            finally:
                con.close()
        media_bytes = sum(z.getinfo(k).file_size for k in media if k in names)
    gif = sum(1 for v in media.values() if str(v).lower().endswith(".gif"))
    notes = {g: hashlib.sha1(f.encode("utf-8")).hexdigest()[:12] for g, f in rows}
    if len(notes) != len(rows):
        raise StepFailed(f"有重複的 GUID：{len(rows)} 筆筆記只有 {len(notes)} 個不同 GUID")
    return {"notes": notes, "media": len(media), "gifs": gif, "media_bytes": media_bytes}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def step_check(rel: Release, args) -> str:
    path = Path(rel.info["apkg"])
    deck = read_deck(path)
    if not deck["notes"]:
        raise StepFailed("牌組裡沒有任何筆記")
    rel.info.update(file_name=f"french_{SERIES}_{rel.version}.apkg", bytes=path.stat().st_size,
                    sha256=sha256_file(path), notes=len(deck["notes"]), media=deck["media"],
                    gifs=deck["gifs"], media_bytes=deck["media_bytes"])
    (rel.dir / "notes.json").parent.mkdir(parents=True, exist_ok=True)
    (rel.dir / "notes.json").write_text(json.dumps(deck["notes"]), encoding="utf-8")
    prev = previous_release(rel)
    if prev:
        prev_notes = json.loads((rel.root / prev["version"] / "notes.json").read_text(encoding="utf-8"))
        removed = [g for g in prev_notes if g not in deck["notes"]]
        rel.info["new_notes"] = sum(1 for g in deck["notes"] if g not in prev_notes)
        rel.info["changed_notes"] = sum(1 for g, h in deck["notes"].items()
                                        if g in prev_notes and prev_notes[g] != h)
        rel.info["previous"] = prev["version"]
        if removed and not args.allow_removed:
            sample = "、".join(removed[:5])
            raise StepFailed(f"和上一版 {prev['version']} 比，有 {len(removed)} 張筆記的 GUID 不見了（例如 {sample}）。"
                             "訂閱者重新匯入後這些卡的進度會斷掉。確定是要刪的字，才加 --allow-removed 再跑")
    else:
        rel.info.update(new_notes=len(deck["notes"]), changed_notes=0, previous=None)
    # #1677: every word must pass the fixed per-word pipeline (fields, audio ×2, 10 examples, animation or no-anim list)
    wcheck = HERE / "word_check.py"
    if wcheck.exists() and not getattr(args, "skip_word_check", False):
        out = subprocess.run([sys.executable, str(wcheck), "--apkg", str(path), "--pending", "anim",
                              "--report", str(rel.dir / "word_check.json")],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
        if out.returncode not in (0, 3):  # 3 = not a French Top deck, nothing to check
            raise StepFailed("逐字品質檢查沒過（word_check.py）：" + out.stdout.strip()[-600:])
    size_mb = rel.info["bytes"] / 1e6
    warn ="；⚠ 超過 AnkiWeb 同步上限 100 MB，訂閱者要用電腦匯入" if size_mb > 100 else ""
    return (f"{rel.info['notes']} 張筆記（新增 {rel.info['new_notes']}、修改 {rel.info['changed_notes']}），"
            f"媒體 {deck['media']} 個（GIF {deck['gifs']}），{size_mb:.1f} MB{warn}")


# ---------------------------------------------------------------- 3 test

def step_test(rel: Release, args):
    tester = HERE / "update_test.py"
    if not tester.exists():
        return "skipped", "更新測試還沒做好（卡 #1648），這一步先略過"
    prev = rel.info.get("previous")
    prev_apkg = (rel.root / prev / "state.json") if prev else None
    cmd = [sys.executable, str(tester), "--new", rel.info["apkg"]]
    if prev_apkg and prev_apkg.exists():
        cmd += ["--old", json.loads(prev_apkg.read_text(encoding="utf-8"))["info"]["apkg"]]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if out.returncode:
        raise StepFailed(f"更新測試沒過：{(out.stdout + out.stderr).strip()[-600:]}")
    return "done", (out.stdout.strip().splitlines() or ["通過"])[-1]


# ---------------------------------------------------------------- 4 upload (R2, S3 API, SigV4)

def _sign(key: bytes, msg: str) -> bytes:
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def r2_request(method: str, key: str, body_path: Path | None = None, payload_hash: str | None = None,
               timeout: int = 600) -> tuple[int, dict]:
    """Signed S3 request to https://<account>.r2.cloudflarestorage.com/<bucket>/<key>."""
    account, access, secret_key, bucket = (env(k) for k in R2_KEYS)
    host = f"{account}.r2.cloudflarestorage.com"
    path = "/" + urllib.parse.quote(f"{bucket}/{key}", safe="/-_.~")
    payload_hash = payload_hash or hashlib.sha256(b"").hexdigest()
    t = dt.datetime.now(dt.timezone.utc)
    amz_date, date = t.strftime("%Y%m%dT%H%M%SZ"), t.strftime("%Y%m%d")
    headers = {"host": host, "x-amz-content-sha256": payload_hash, "x-amz-date": amz_date}
    signed = ";".join(sorted(headers))
    canonical = "\n".join([method, path, "", "".join(f"{k}:{headers[k]}\n" for k in sorted(headers)),
                           signed, payload_hash])
    scope = f"{date}/auto/s3/aws4_request"
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope,
                         hashlib.sha256(canonical.encode()).hexdigest()])
    k = _sign(_sign(_sign(_sign(("AWS4" + secret_key).encode(), date), "auto"), "s3"), "aws4_request")
    signature = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    headers["Authorization"] = (f"AWS4-HMAC-SHA256 Credential={access}/{scope}, "
                                f"SignedHeaders={signed}, Signature={signature}")
    del headers["host"]
    data = None
    if body_path is not None:
        headers["Content-Length"] = str(body_path.stat().st_size)
        headers["Content-Type"] = "application/octet-stream"
        data = body_path.open("rb")
    req = urllib.request.Request(f"https://{host}{path}", data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, {"error": e.read().decode("utf-8", "replace")[:300]}
    finally:
        if data is not None:
            data.close()


def mock_r2_dir(rel: Release) -> Path:
    return rel.root / "_r2_simulated"


def step_upload(rel: Release, args) -> str:
    path = Path(rel.info["apkg"])
    token = rel.info.get("token") or secrets.token_hex(8)
    rel.info["token"] = token
    key = f"{SERIES}/{rel.version}-{token}/{rel.info['file_name']}"
    rel.info["r2_key"] = key
    fail = args.simulate_fail == "upload"
    if rel.dry_run or not r2_ready():
        rel.info["upload_mode"] = "simulated"
        target = mock_r2_dir(rel) / key
        if fail:
            raise StepFailed("（模擬失敗）上傳中斷：連線被重設")
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, target)
        if target.stat().st_size != path.stat().st_size:
            raise StepFailed("模擬上傳後大小不符")
        why = "dry-run" if rel.dry_run else "lexicon/.env 還沒有 R2 金鑰"
        return f"模擬上傳（{why}）→ {target}"
    rel.info["upload_mode"] = "r2"
    last = ""
    for attempt in range(1, 4):
        status, info = r2_request("PUT", key, path, rel.info["sha256"])
        if status in (200, 201):
            head, hinfo = r2_request("HEAD", key)
            size = int(hinfo.get("Content-Length", hinfo.get("content-length", -1)))
            if head == 200 and size == path.stat().st_size:
                return f"已上傳 R2：{key}（{size / 1e6:.1f} MB，第 {attempt} 次成功）"
            last = f"上傳後檢查大小不符（HEAD {head}，{size} bytes）"
        else:
            last = f"HTTP {status} {info.get('error', '')}"
            if status in (401, 403):
                break  # wrong keys: retrying won't help
        rel.log(f"  上傳第 {attempt} 次失敗：{last}")
        time.sleep(5 * attempt)
    hint = "；金鑰或 bucket 名稱不對，先跑 release.py check-r2" if "40" in last[:8] else ""
    raise StepFailed(f"上傳 R2 失敗 3 次：{last}{hint}")


# ---------------------------------------------------------------- 5 link

def step_link(rel: Release, args) -> str:
    key = rel.info["r2_key"]
    if rel.info.get("upload_mode") == "simulated":
        url = (mock_r2_dir(rel) / key).as_uri()
    else:
        base = env("R2_PUBLIC_BASE").rstrip("/")
        if not base:
            raise StepFailed("lexicon/.env 沒有 R2_PUBLIC_BASE（bucket 的公開網址，例如 https://decks.你的網域）")
        url = f"{base}/{urllib.parse.quote(key)}"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=30) as r:
                if r.status != 200:
                    raise StepFailed(f"下載連結打不開：HTTP {r.status}")
        except urllib.error.URLError as e:
            raise StepFailed(f"下載連結打不開（{url.split('/')[2]}）：{e}。檢查 bucket 的公開網域設定") from e
    rel.info["url"] = url
    latest = {"version": rel.version, "url": url, "bytes": rel.info["bytes"], "sha256": rel.info["sha256"],
              "notes": rel.info["notes"], "gifs": rel.info["gifs"], "time": now()}
    (rel.root / "latest.json").write_text(json.dumps(latest, ensure_ascii=False, indent=2), encoding="utf-8")
    return "下載連結已產生（在貼文草稿裡；連結有隨機碼，不要貼到公開的地方）"


# ---------------------------------------------------------------- 6 posts

def render(template: str, rel: Release, extra: dict | None = None) -> str:
    v = rel.version
    year, month = v[1:5], v[6:8]
    values = {"version": v, "year": year, "month": str(int(month)), "url": rel.info.get("url", ""),
              "notes": rel.info.get("notes", 0), "new": rel.info.get("new_notes", 0),
              "changed": rel.info.get("changed_notes", 0), "gifs": rel.info.get("gifs", 0),
              "size_mb": f"{rel.info.get('bytes', 0) / 1e6:.0f}",
              "changelog": rel.info.get("changelog") or "（本月修正項目）", **(extra or {})}
    return template.format(**values)


def step_posts(rel: Release, args) -> str:
    changelog = Path(args.changelog) if args.changelog else BUILD_DIR / "CHANGELOG.md"
    if changelog.exists():
        rel.info["changelog"] = changelog.read_text(encoding="utf-8").strip()[:1500]
    out = []
    for site in ("vocus", "patreon"):
        tpl = (TEMPLATES / f"post_{site}.md").read_text(encoding="utf-8")
        text = render(tpl, rel)
        (rel.dir / f"post_{site}.md").write_text(text, encoding="utf-8")
        out.append(str(rel.dir / f"post_{site}.md"))
    return "草稿：" + "、".join(out)


# ---------------------------------------------------------------- 7 announce

def copy_to_clipboard(text: str):
    subprocess.run(["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value ([Console]::In.ReadToEnd())"],
                   input=text, text=True, encoding="utf-8", check=False)


def step_announce(rel: Release, args):
    if rel.step("announce").get("owner_posted"):
        return "done", "主人已貼文"
    if args.open and not rel.dry_run:
        import webbrowser
        copy_to_clipboard((rel.dir / "post_vocus.md").read_text(encoding="utf-8"))
        webbrowser.open(EDITORS["vocus"])
        print("方格子貼文已複製到剪貼簿，已開啟方格子。貼好後按 Enter，換 Patreon。")
        try:
            input()
        except EOFError:
            pass
        copy_to_clipboard((rel.dir / "post_patreon.md").read_text(encoding="utf-8"))
        webbrowser.open(EDITORS["patreon"])
        print("Patreon 貼文已複製到剪貼簿，已開啟 Patreon。")
    return "waiting", (f"等主人把 {rel.dir / 'post_vocus.md'} 和 post_patreon.md 貼到兩個平台"
                       f"（訂閱者限定），貼好執行：release.py posted {rel.version}")


# ---------------------------------------------------------------- 8 retire

def step_retire(rel: Release, args) -> str:
    published = [r for r in history(rel.root) if r["outcome"] == "published" and r["version"] != rel.version]
    # keep this month and last month (grace for people who were slow to download); delete older links
    old = [r for r in published[:-1] if r.get("key") and not r.get("retired")]
    done = []
    for r in old:
        if rel.dry_run or not r2_ready():
            target = mock_r2_dir(rel) / r["key"]
            if target.exists():
                target.unlink()
        else:
            status, info = r2_request("DELETE", r["key"])
            if status not in (200, 204, 404):
                raise StepFailed(f"刪除舊版 {r['version']} 失敗：HTTP {status} {info.get('error', '')}")
        done.append(r["version"])
    if done:
        rows = history(rel.root)
        for row in rows:
            if row["version"] in done:
                row["retired"] = now()
        (rel.root / "releases.jsonl").write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        return "舊連結已下架：" + "、".join(done)
    return "沒有要下架的舊版（保留本月和上月）"


RUNNERS = {"build": step_build, "check": step_check, "test": step_test, "upload": step_upload,
           "link": step_link, "posts": step_posts, "announce": step_announce, "retire": step_retire}


# ---------------------------------------------------------------- failure report

def report_failure(rel: Release, step: str, error: str):
    """Real releases open one 問題回報 per version+step so the owner (and the issue swarm) sees it."""
    if rel.dry_run or os.environ.get("DECK_RELEASE_NO_ISSUE"):
        return
    title = f"[牌組發布] {rel.version} 第 {STEPS.index(step) + 1} 步〈{STEP_NAMES[step]}〉失敗"
    if rel.step(step).get("issue_title") == title:
        return
    body = {"title": title, "kind": "bug", "severity": "high", "reporter": "release.py",
            "detail": f"{error}\n\n紀錄：{rel.dir / 'release.log'}\n修好後重試：python lexicon/tools/deck/release.py --resume"}
    try:
        req = urllib.request.Request("http://127.0.0.1:5173/api/issues", method="POST",
                                     data=json.dumps(body, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as r:
            rel.step(step)["issue"] = json.loads(r.read()).get("id")
            rel.step(step)["issue_title"] = title
    except (urllib.error.URLError, OSError, ValueError) as e:
        rel.log(f"  （問題回報 API 沒有回應，沒開問題回報：{e}）")


# ---------------------------------------------------------------- driver

def run(rel: Release, args) -> int:
    rel.log(f"== 牌組發布 {rel.version}{'（dry-run，不會真的上傳或發文）' if rel.dry_run else ''} ==")
    for i, name in enumerate(STEPS, 1):
        st = rel.step(name)
        if st["status"] in ("done", "skipped") and not (args.from_step and STEPS.index(name) >= STEPS.index(args.from_step)):
            rel.log(f"[{i}/{len(STEPS)}] {STEP_NAMES[name]}：已完成，略過")
            continue
        st.update(status="running", started=now(), tries=st.get("tries", 0) + 1)
        rel.save()
        try:
            result = RUNNERS[name](rel, args)
            status, detail = result if isinstance(result, tuple) else ("done", result)
        except StepFailed as e:
            status, detail = "failed", str(e)
        except Exception as e:  # unexpected: still recorded, with the step's name
            status, detail = "failed", f"{type(e).__name__}: {e}"
        st.update(status=status, ended=now(), detail=detail)
        rel.save()
        mark = {"done": "✓", "skipped": "－", "waiting": "…", "failed": "✗"}[status]
        rel.log(f"[{i}/{len(STEPS)}] {mark} {STEP_NAMES[name]}：{detail}")
        if status == "failed":
            report_failure(rel, name, detail)
            rel.save()
            append_history(rel, f"failed:{name}")
            rel.log(f"✗ 停在第 {i} 步〈{STEP_NAMES[name]}〉。修好後執行："
                    f"python lexicon/tools/deck/release.py --resume{' --dry-run' if rel.dry_run else ''}")
            return 1
        if status == "waiting":
            if rel.dry_run:
                rel.log("  （dry-run：當作主人已貼文，繼續下一步）")  # a dry run pretends the owner posted, to exercise the last step
                st.update(status="done", owner_posted="dry-run", detail="（dry-run 視為已貼文）")
                rel.save()
                append_history(rel, "published")
                continue
            rel.log(f"… 停在第 {i} 步〈{STEP_NAMES[name]}〉，等主人貼文。")
            append_history(rel, "waiting_owner")
            return 0
        if name == "announce":
            append_history(rel, "published")
    rel.log(f"✓ {rel.version} 發布完成：{rel.info.get('notes')} 張筆記、GIF {rel.info.get('gifs')} 個。")
    return 0


def latest_unfinished(dry_run: bool) -> str | None:
    root = STATE_ROOT / "dryrun" if dry_run else STATE_ROOT
    states = sorted(root.glob("v*/state.json"), key=lambda p: p.stat().st_mtime)
    for p in reversed(states):
        st = json.loads(p.read_text(encoding="utf-8"))
        if not all(st["steps"].get(s, {}).get("status") in ("done", "skipped") for s in STEPS):
            return st["version"]
    return None


def cmd_check_r2() -> int:
    missing = [k for k in R2_KEYS + ("R2_PUBLIC_BASE",) if not env(k)]
    if missing:
        print("lexicon/.env 還缺：" + "、".join(missing))
        return 1
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp) / "probe.txt"
        probe.write_text(f"release.py check-r2 {now()}\n", encoding="utf-8")
        key = f"_check/{secrets.token_hex(6)}.txt"
        status, info = r2_request("PUT", key, probe, sha256_file(probe))
        print(f"1 上傳測試檔：HTTP {status} {info.get('error', '') if status >= 300 else '✓'}")
        if status >= 300:
            print("  → 401/403：金鑰不對或權杖沒有這個 bucket 的寫入權限；404：R2_BUCKET 名稱不對")
            return 1
        url = env("R2_PUBLIC_BASE").rstrip("/") + "/" + key
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                ok = r.status == 200
            print(f"2 公開網址讀取：{'✓' if ok else '✗'}")
        except urllib.error.URLError as e:
            ok = False
            print(f"2 公開網址讀取：✗ {e}  → bucket 還沒接公開網域，或 R2_PUBLIC_BASE 打錯")
        status, _ = r2_request("DELETE", key)
        print(f"3 刪除測試檔：{'✓' if status in (200, 204) else f'HTTP {status}'}")
        print("R2 設定完成，可以發布。" if ok else "上傳可以，但公開網址還不行。")
        return 0 if ok else 1


def cmd_status(dry_run: bool) -> int:
    root = STATE_ROOT / "dryrun" if dry_run else STATE_ROOT
    rows = history(root)[-8:]
    if not rows:
        print("還沒有發布紀錄")
    for r in rows:
        print(f"{r['time']}  {r['version']:<10} {r['outcome']:<16} 筆記 {r.get('notes')}  "
              f"新增 {r.get('new')}  GIF {r.get('gifs')}  {(r.get('bytes') or 0) / 1e6:.0f} MB")
    return 0


def main(argv=None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("command", nargs="?", default="release", choices=("release", "check-r2", "posted", "status"))
    ap.add_argument("version", nargs="?")
    ap.add_argument("--apkg", help="deck file (default: newest in lexicon/exports/deck_build/)")
    ap.add_argument("--version", dest="version_opt", help="e.g. v2027.01 (default: this month)")
    ap.add_argument("--dry-run", action="store_true", help="simulate R2 and posting; separate history")
    ap.add_argument("--resume", action="store_true", help="carry on with the last unfinished release")
    ap.add_argument("--from-step", choices=STEPS, help="redo from this step on")
    ap.add_argument("--skip-word-check", action="store_true", help="skip the per-word quality check in step 2 (#1677)")
    ap.add_argument("--allow-removed", action="store_true", help="the deck really drops some notes")
    ap.add_argument("--changelog", help="text for the posts (default lexicon/exports/deck_build/CHANGELOG.md)")
    ap.add_argument("--open", action="store_true", help="announce: open both editors, text on the clipboard")
    ap.add_argument("--simulate-fail", choices=STEPS, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    if args.command == "check-r2":
        return cmd_check_r2()
    if args.command == "status":
        return cmd_status(args.dry_run)
    if args.command == "posted":
        version = args.version or latest_unfinished(args.dry_run)
        if not version:
            print("沒有等待發文的版本")
            return 1
        rel = Release(version, args.dry_run)
        rel.step("announce")["owner_posted"] = now()
        rel.save()
        return run(rel, args)
    if args.resume:
        version = args.version_opt or latest_unfinished(args.dry_run)
        if not version:
            print("沒有未完成的發布")
            return 1
    else:
        version = args.version_opt or next_version(args.dry_run)
    rel = Release(version, args.dry_run)
    if args.simulate_fail and args.simulate_fail != "upload":
        RUNNERS[args.simulate_fail] = lambda r, a: (_ for _ in ()).throw(StepFailed("（模擬失敗）"))
    return run(rel, args)


if __name__ == "__main__":
    sys.exit(main())
