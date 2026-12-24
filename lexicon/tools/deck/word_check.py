"""Per-word quality check for the French top-1000 deck (owner 12/13, card #1677).

Owner: every new word must go through one fixed pipeline so nothing is missing (flows/word-pipeline on the 主人待辦
page). This checks each word of a deck against that pipeline, without an LLM:

  fields    Word POS IPA Meaning English French Examples Etymology are not empty
  audio     Audio has a [sound:] whose file exists
  audio2    Audio2 (second recording, other source) has a file that exists
  examples  at least 10 example recordings, every file exists
  anim      Animation has a file that exists, or the word is on a no-animation list (abstract words)
  derived   every item of Derived has an English gloss (owner 12/15 「mots dérivés 也要有英文翻譯」, card #1682)

    python word_check.py                      # the owner's Anki (a copy, so Anki may stay open)
    python word_check.py --apkg deck.apkg     # a built deck before import / release
    python word_check.py --pending audio2,anim   # these count as "not done yet" instead of failing

Exit 0 = every word passes (pending checks excepted), 1 = some word fails, 2 = cannot read the input,
3 = not a French Top deck (nothing to check).
Report: lexicon/state/word_check.json {summary, words: {word: [problem, ...]}}. Used by release.py step 2 and by
Manager before every import into the owner's Anki.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEXICON = HERE.parent.parent
REPORT = LEXICON / "state" / "word_check.json"
NOTETYPE = "French Top (layout A)"
REQUIRED = ["Word", "POS", "IPA", "Meaning", "English", "French", "Examples", "Etymology"]
MIN_EXAMPLES = 10
CHECKS = ["fields", "audio", "audio2", "examples", "anim", "pron", "derived", "forms"]
# owner 12/22「formes 形容詞變化都要完整」: what the Forms / Conjugation field must hold, by POS (flow step 2)
FOUR_CELLS = ["masculin singulier", "masculin pluriel", "féminin singulier", "féminin pluriel"]
NOUN_CELLS = ["singulier", "pluriel"]
NOUN_ONLY_ONE = ("pas de pluriel", "toujours au pluriel")  # plupart, gens
PRON_CACHE = LEXICON / "state" / "pron_check.json"
# recordings Whisper mishears but that are this word (short words, isolated words; #1692): file -> word, field, reason
PRON_WHITELIST = HERE / "pron_whitelist.json"
COMFY = LEXICON / "tools" / "comfy_trial"
# abstract / function words judged "no animation": rank ≤ 466 (words200_selection.json "skipped") and the rest
NO_ANIM_LISTS = [COMFY / "words200_selection.json", COMFY / "words_rest_skipped.json"]
FINALS_GLOB = "out2/*/finals.json"
ANIM_REASONS = COMFY / "anim_fail_reasons.json"  # {word: why two rounds failed} (#1676)

SOUND = re.compile(r"\[sound:([^\]]+)\]")
SRC = re.compile(r'src="([^"]+)"')
TAG = re.compile(r"<[^>]+>")


class NotThisDeck(Exception):
    """The deck has no French Top note type (another deck, or a test fixture): exit 3, nothing to check."""


def owner_collection() -> Path:
    return Path(os.environ["APPDATA"]) / "Anki2" / "User 1" / "collection.anki2"


def no_anim_words() -> set[str]:
    words: set[str] = set()
    for p in NO_ANIM_LISTS:
        if p.exists():
            d = json.loads(p.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                lst = d.get("words", d.get("skipped", []))
                words.update(x if isinstance(x, str) else x.get("word", "") for x in lst)
            else:
                words.update(d)
    for fj in COMFY.glob(FINALS_GLOB):
        try:
            for w, v in json.loads(fj.read_text(encoding="utf-8")).items():
                if isinstance(v, dict) and v.get("no_anim"):
                    words.add(w)
        except ValueError:
            pass
    return words


_REASONS: dict | None = None


def pron_verdicts(path: Path | None = None) -> dict[str, tuple[bool, str]]:
    """file name -> (heard as the word?, what Whisper heard), from pron_check.py's last run (the bigger model's
    verdict for words it re-heard). Files never heard are left out and not judged."""
    p = path or PRON_CACHE
    if not p.exists():
        return {}
    out = {}
    for v in json.loads(p.read_text(encoding="utf-8")).get("words", {}).values():
        for x in v.values():
            out[x["file"]] = (bool(x["ok"]), x.get("heard", ""))
    for f in pron_whitelist():
        if f in out:
            out[f] = (True, out[f][1])
    return out


def pron_whitelist(path: Path | None = None) -> dict:
    """pron_whitelist.json: files checked by hand that are the word although Whisper heard something else."""
    p = path or PRON_WHITELIST
    return json.loads(p.read_text(encoding="utf-8")).get("files", {}) if p.exists() else {}


def anim_reasons() -> dict:
    global _REASONS
    if _REASONS is None:
        _REASONS = json.loads(ANIM_REASONS.read_text(encoding="utf-8")) if ANIM_REASONS.exists() else {}
    return _REASONS


def _varint(b: bytes, i: int) -> tuple[int, int]:
    n = shift = 0
    while True:
        c = b[i]; i += 1
        n |= (c & 0x7F) << shift; shift += 7
        if c < 0x80:
            return n, i


def _media_names_protobuf(b: bytes) -> list[str]:
    """MediaEntries { repeated MediaEntry entries = 1; }  MediaEntry { string name = 1; ... }"""
    names, i = [], 0
    while i < len(b):
        key, i = _varint(b, i)
        if key & 7 != 2:
            raise ValueError("unexpected wire type")
        ln, i = _varint(b, i)
        entry, i = b[i:i + ln], i + ln
        j = 0
        while j < len(entry):
            k, j = _varint(entry, j)
            wt = k & 7
            if wt == 2:
                l2, j = _varint(entry, j)
                if k >> 3 == 1:
                    names.append(entry[j:j + l2].decode("utf-8"))
                j += l2
            elif wt == 0:
                _, j = _varint(entry, j)
            else:
                raise ValueError("unexpected wire type")
    return names


def _zstd(raw: bytes) -> bytes:
    import zstandard
    return zstandard.ZstdDecompressor().decompress(raw, max_output_size=2 << 30)


def open_apkg(path: Path, tmp: Path) -> tuple[Path, set[str]]:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        coll = next((n for n in ("collection.anki21b", "collection.anki21", "collection.anki2") if n in names), None)
        if coll is None:
            raise SystemExit(2)
        raw = z.read(coll)
        if coll.endswith("b"):
            raw = _zstd(raw)
        db = tmp / "c.sqlite"
        db.write_bytes(raw)
        media: set[str] = set()
        if "media" in names:
            m = z.read("media")
            try:
                media = set(json.loads(m or b"{}").values())
            except ValueError:
                try:
                    m = _zstd(m)
                except Exception:  # noqa: BLE001 — not compressed
                    pass
                media = set(_media_names_protobuf(m))
    return db, media


def field_names(con: sqlite3.Connection, ntid: int) -> list[str]:
    try:
        return [r[0] for r in con.execute("select name from fields where ntid=? order by ord", (ntid,))]
    except sqlite3.OperationalError:  # legacy schema: note types as JSON in col.models
        models = json.loads(con.execute("select models from col").fetchone()[0])
        return [f["name"] for f in sorted(models[str(ntid)]["flds"], key=lambda f: f["ord"])]


def notetype_id(con: sqlite3.Connection) -> int:
    try:
        row = con.execute("select id from notetypes where name=?", (NOTETYPE,)).fetchone()
        if row:
            return row[0]
    except sqlite3.OperationalError:
        try:
            models = json.loads(con.execute("select models from col").fetchone()[0] or "{}")
        except (sqlite3.Error, TypeError, ValueError):
            models = {}
        for mid, m in models.items():
            if m.get("name") == NOTETYPE:
                return int(mid)
    raise NotThisDeck(NOTETYPE)


def text(s: str) -> str:
    return re.sub(r"\s+", "", TAG.sub("", SOUND.sub("", s or "")).replace("&nbsp;", ""))


DERIVED_ITEM = re.compile(r"<div(?![^>]*class=\"lab\")[^>]*>(.*?)</div>", re.S)
GLOSS = re.compile(r'<span class="gloss(?: [^"]*)?">(.*?)</span>', re.S)


def derived_without_gloss(html_: str) -> list[str]:
    """Items of the Derived field (one <div> each; the "apparentés" label div is not an item) with no English gloss."""
    out = []
    for item in DERIVED_ITEM.findall(html_ or ""):
        g = GLOSS.search(item)
        if not (g and text(g.group(1)).strip("—-")):
            out.append(TAG.sub("", item).strip())
    return out


def forms_problem(f: dict) -> str | None:
    """Why the Forms / Conjugation field is incomplete for this word's POS, or None (owner 12/22).

    verbe → Conjugation filled; nom → singulier + pluriel (or 「pas de pluriel」/「toujours au pluriel」);
    adjectif / déterminant / numéral → the four cells masc./fém. × sing./plur., even when identical;
    everything else (adverbe, pronom, préposition…) → Forms not empty (cells or 「invariable」).
    """
    pos = TAG.sub("", f.get("POS", "")).lower().strip()
    head = re.split(r"[\s·,/(]+", pos)[0] if pos else ""
    forms = TAG.sub("", f.get("Forms", ""))
    conj = text(f.get("Conjugation", ""))
    if head == "verbe":
        return None if conj else "動詞沒有 Conjugation"
    if not text(forms):
        return "Forms 空白"
    if head == "nom":
        if any(x in forms for x in NOUN_ONLY_ONE):
            return None
        miss = [c for c in NOUN_CELLS if f"{c} :" not in forms]
        return f"名詞缺 {'、'.join(miss)}" if miss else None
    if head == "numéral" and all(f"{c} :" in forms for c in NOUN_CELLS):
        return None  # million, milliard: nouns in all but name
    if head in ("adjectif", "déterminant", "numéral"):
        miss = [c for c in FOUR_CELLS if f"{c} :" not in forms]
        return f"{head} 缺 {'、'.join(miss)}（要四格）" if miss else None
    return None


def check_word(f: dict, media: set[str], no_anim: set[str], pron: dict | None = None) -> list[tuple[str, str]]:
    probs: list[tuple[str, str]] = []
    for k in REQUIRED:
        if k in f and not text(f[k]):
            probs.append(("fields", f"{k} 空白"))
    snd = SOUND.findall(f.get("Audio", ""))
    if not snd:
        probs.append(("audio", "沒有單字發音"))
    elif any(s not in media for s in snd):
        probs.append(("audio", "單字發音檔不見"))
    if "Audio2" not in f:
        probs.append(("audio2", "沒有 Audio2 欄位"))
    else:
        s2 = SOUND.findall(f["Audio2"])
        if not s2:
            probs.append(("audio2", "沒有第二段發音"))
        elif any(s not in media for s in s2):
            probs.append(("audio2", "第二段發音檔不見"))
    ex = f.get("Examples", "")
    files = SRC.findall(ex) + SOUND.findall(ex)
    files = [x for x in files if re.search(r"\.(mp3|ogg|wav|m4a|opus)$", x, re.I)]
    if len(files) < MIN_EXAMPLES:
        probs.append(("examples", f"例句發音 {len(files)} 句（要 {MIN_EXAMPLES}）"))
    missing = [x for x in files if x not in media]
    if missing:
        probs.append(("examples", f"例句發音檔不見 {len(missing)} 個"))
    word = text(f.get("Word", "")).lower()
    anim = f.get("Animation", "")
    afiles = SRC.findall(anim)
    if afiles:
        if any(a not in media for a in afiles):
            probs.append(("anim", "動畫檔不見"))
    elif word not in no_anim and TAG.sub("", f.get("Word", "")).strip().lower() not in no_anim:
        why = anim_reasons().get(word)
        probs.append(("anim", f"動畫兩輪都不合格：{why}" if why else "還沒有動畫（也不在不做動畫的名單）"))
    nog = derived_without_gloss(f.get("Derived", ""))
    if nog:
        probs.append(("derived", f"衍生詞 {len(nog)} 個沒有英文：{'、'.join(nog[:5])}{'…' if len(nog) > 5 else ''}"))
    fp = forms_problem(f)
    if fp:
        probs.append(("forms", fp))
    for fld, label in (("Audio", "第一段"), ("Audio2", "第二段")):
        for s_ in SOUND.findall(f.get(fld, ""))[:1]:
            v = (pron or {}).get(s_)
            if v and not v[0]:
                probs.append(("pron", f"{label}發音聽起來不像這個字（語音辨識聽成「{v[1] or '（沒聲音）'}」）"))
    return probs


def run(db: Path, media: set[str], pending: set[str]) -> dict:
    con = sqlite3.connect(db)
    con.create_collation("unicase", lambda a, b: (a.lower() > b.lower()) - (a.lower() < b.lower()))
    try:
        ntid = notetype_id(con)
        names = field_names(con, ntid)
        rows = con.execute("select flds from notes where mid=?", (ntid,)).fetchall()
    finally:
        con.close()
    no_anim = no_anim_words()
    pron = pron_verdicts()
    words: dict[str, list[str]] = {}
    fail, pend, skipped_anim = Counter(), Counter(), 0
    failed_any, needs_anim = Counter(), 0
    anim_marked = 0  # owner 12/25: animations that failed review are shown anyway, marked on the card (class anim-fail)
    for (flds,) in rows:
        f = dict(zip(names, flds.split("\x1f")))
        w = TAG.sub("", f.get("Word", "")).strip()
        probs = check_word(f, media, no_anim, pron)
        if "anim-fail" in f.get("Animation", ""):
            anim_marked += 1
        if not SRC.findall(f.get("Animation", "")) and w.lower() in no_anim:
            skipped_anim += 1
        else:
            needs_anim += 1
        for c in {c for c, _ in probs}:
            failed_any[c] += 1
        if probs:
            words[w] = [f"{'（待做）' if c in pending else ''}{msg}" for c, msg in probs]
        for c in {c for c, _ in probs}:
            (pend if c in pending else fail)[c] += 1
    ok = sum(1 for (flds,) in rows) - sum(1 for p in words.values() if any(not x.startswith("（待做）") for x in p))
    applies = {k: len(rows) for k in CHECKS}
    applies["anim"] = needs_anim
    rates = {k: round(100 * (1 - failed_any[k] / applies[k]), 1) if applies[k] else 100.0 for k in CHECKS}
    return {"notes": len(rows), "pass": ok, "rates": rates, "fail_by_check": dict(fail), "pending_by_check": dict(pend),
            "anim_not_needed": skipped_anim, "anim_marked": anim_marked, "pending": sorted(pending), "words": words}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--apkg", help="check a built .apkg instead of the owner's Anki")
    ap.add_argument("--collection", help="a collection.anki2 (default: the owner's, read from a copy)")
    ap.add_argument("--pending", default="", help=f"comma list of checks that only count as not done yet: {','.join(CHECKS)}")
    ap.add_argument("--report", default=str(REPORT))
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--gate", type=float, help="pass when every check passes for at least this %% of the words it "
                    "applies to (owner 12/14: 90); failing words and why go to the report's for_owner list")
    a = ap.parse_args(argv)
    pending = {x.strip() for x in a.pending.split(",") if x.strip()}
    with tempfile.TemporaryDirectory() as t:
        tmp = Path(t)
        if a.apkg:
            db, media = open_apkg(Path(a.apkg), tmp)
        else:
            src = Path(a.collection) if a.collection else owner_collection()
            if not src.exists():
                print(f"找不到 {src}", file=sys.stderr)
                return 2
            db = tmp / "c.anki2"
            shutil.copy2(src, db)  # Anki may hold a lock on the original
            wal = Path(str(src) + "-wal")
            if wal.exists():
                shutil.copy2(wal, Path(str(db) + "-wal"))
            mdir = src.parent / "collection.media"
            media = set(os.listdir(mdir)) if mdir.exists() else set()
        try:
            res = run(db, media, pending)
        except NotThisDeck:
            print(f"沒有「{NOTETYPE}」筆記類型，不檢查")
            return 3
    res["input"] = a.apkg or a.collection or "owner Anki"
    res["gate"] = a.gate
    res["for_owner"] = [{"word": w, "problems": [x.replace("（待做）", "") for x in p]} for w, p in res["words"].items()]
    Path(a.report).parent.mkdir(parents=True, exist_ok=True)
    Path(a.report).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    if not a.quiet:
        print(f"{res['notes']} 個字：{res['pass']} 個全部通過；不需要動畫 {res['anim_not_needed']} 個")
        for c in CHECKS:
            if c in res["fail_by_check"]:
                print(f"  ✖ {c}: {res['fail_by_check'][c]} 個字")
            if c in res["pending_by_check"]:
                print(f"  … {c}（待做）: {res['pending_by_check'][c]} 個字")
        bad = [(w, p) for w, p in res["words"].items() if any(not x.startswith("（待做）") for x in p)]
        for w, p in bad[:15]:
            print(f"    {w}: {'；'.join(x for x in p if not x.startswith('（待做）'))}")
        if len(bad) > 15:
            print(f"    …另外 {len(bad) - 15} 個，見 {a.report}")
    if a.gate is not None:
        low = {k: r for k, r in res["rates"].items() if r < a.gate}
        if not a.quiet:
            print("  通過率：" + "、".join(f"{k} {r}%" for k, r in res["rates"].items()) + f"（門檻 {a.gate:g}%）")
            print("  ✖ 未達門檻：" + "、".join(low) if low else "  ✔ 每一項都達到門檻")
        return 1 if low else 0
    return 1 if res["fail_by_check"] else 0


if __name__ == "__main__":
    sys.exit(main())
