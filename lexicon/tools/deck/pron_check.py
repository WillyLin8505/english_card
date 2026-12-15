"""Does each word recording really say the word? (owner 12/14, card #1678)

Listens to Audio and Audio2 of every French Top note with a local Whisper model (faster-whisper "small", CPU int8,
no LLM tokens) and compares what it heard with the word. Results are cached by file hash in
lexicon/state/pron_check.json, so only new or changed recordings are heard again; word_check.py reads this file
and fails a word whose recording was heard as something else.

    python pron_check.py              # all words of the owner's Anki (read from a copy)
    python pron_check.py --limit 20   # quick try
    python pron_check.py --words boire,plus

A recording passes when the heard text, normalised (lower case, no accents, no article or punctuation), contains
the word, is within edit similarity 0.75 of it, or matches one of the word's homophones (ver/vert/verre sound
alike, so Whisper may write any of them).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import unicodedata
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import word_check as wc  # noqa: E402

CACHE = wc.LEXICON / "state" / "pron_check.json"
FIELDS = ["Audio", "Audio2"]
ARTICLES = r"^(le|la|les|l|un|une|des|du|de|d)\s+"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFD", s.lower())
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    s = re.sub(r"[^a-z0-9 ]+", " ", s.replace("'", " ").replace("’", " "))
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(ARTICLES, "", s)


def matches(word: str, heard: str, homophones: list[str]) -> bool:
    w, h = norm(word), norm(heard)
    if not h:
        return False
    targets = {w, *(norm(x) for x in homophones if x.strip())}
    for t in targets:
        if not t:
            continue
        if t == h or f" {t} " in f" {h} " or SequenceMatcher(None, t, h).ratio() >= 0.75:
            return True
    return False


def load_audio(p: Path):
    """16 kHz mono float32. Decoded here because faster-whisper 1.2.1 passes an argument PyAV 19 no longer takes."""
    import av
    import numpy as np
    out = []
    with av.open(str(p)) as c:
        rs = av.AudioResampler(format="s16", layout="mono", rate=16000)
        for frame in c.decode(audio=0):
            for f in rs.resample(frame):
                out.append(f.to_ndarray().reshape(-1))
        for f in rs.resample(None):
            out.append(f.to_ndarray().reshape(-1))
    a = (np.concatenate(out).astype(np.float32) / 32768.0) if out else np.zeros(1600, np.float32)
    pad = np.zeros(8000, np.float32)  # 0.5 s of silence each side: Whisper mishears clips under a second
    return np.concatenate([pad, a, pad])


def sha(p: Path) -> str:
    return hashlib.sha1(p.read_bytes()).hexdigest()[:16]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--limit", type=int)
    ap.add_argument("--words", help="comma list")
    ap.add_argument("--model", default="small")
    ap.add_argument("--threads", type=int, default=4)
    ap.add_argument("--only-bad", action="store_true", help="only words that failed in the last run (re-listen with a bigger --model)")
    a = ap.parse_args(argv)

    src = wc.owner_collection()
    mdir = src.parent / "collection.media"
    with tempfile.TemporaryDirectory() as t:
        db = Path(t) / "c.anki2"
        shutil.copy2(src, db)
        if Path(str(src) + "-wal").exists():
            shutil.copy2(Path(str(src) + "-wal"), Path(str(db) + "-wal"))
        con = sqlite3.connect(db)
        con.create_collation("unicase", lambda x, y: (x.lower() > y.lower()) - (x.lower() < y.lower()))
        ntid = wc.notetype_id(con)
        names = wc.field_names(con, ntid)
        rows = [dict(zip(names, f.split("\x1f"))) for (f,) in con.execute("select flds from notes where mid=?", (ntid,))]
        con.close()
    want = {w.strip() for w in a.words.split(",")} if a.words else None
    rows = [r for r in rows if not want or wc.TAG.sub("", r["Word"]).strip() in want]
    cache = json.loads(CACHE.read_text(encoding="utf-8")) if CACHE.exists() else {"files": {}, "words": {}}
    if a.only_bad:
        badw = {w for w, v in cache["words"].items() if any(not x["ok"] for x in v.values())}
        rows = [r for r in rows if wc.TAG.sub("", r["Word"]).strip() in badw]
    if a.limit:
        rows = rows[:a.limit]

    from faster_whisper import WhisperModel
    model = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=a.threads)

    bad = 0
    for i, r in enumerate(rows, 1):
        word = wc.TAG.sub("", r["Word"]).strip()
        homs = [x for x in re.split(r"[,;，、/]| ", wc.TAG.sub(" ", r.get("Homophones", ""))) if x]
        out = {}
        for f in FIELDS:
            snd = wc.SOUND.findall(r.get(f, ""))
            if not snd or not (mdir / snd[0]).exists():
                continue
            p = mdir / snd[0]
            key = f"{snd[0]}:{sha(p)}" if a.model == "small" else f"{a.model}|{snd[0]}:{sha(p)}"
            heard = cache["files"].get(key)
            if heard is None:
                segs, _ = model.transcribe(load_audio(p), language="fr", beam_size=5, hotwords=word,
                                           initial_prompt="Un mot français prononcé seul.", condition_on_previous_text=False,
                                           vad_filter=False, without_timestamps=True)
                heard = " ".join(s.text for s in segs).strip()
                cache["files"][key] = heard
            out[f] = {"file": snd[0], "heard": heard, "ok": matches(word, heard, homs), "model": a.model}
        cache["words"][word] = out
        if any(not v["ok"] for v in out.values()):
            bad += 1
            print(f"  ✖ {word}: " + "；".join(f"{k} 聽成「{v['heard']}」" for k, v in out.items() if not v["ok"]))
        if i % 50 == 0:
            CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"[{i}/{len(rows)}] 有問題 {bad}", flush=True)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"聽了 {len(rows)} 個字，{bad} 個字至少一段聽起來不對（{100 * (1 - bad / max(1, len(rows))):.1f}% 通過）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
