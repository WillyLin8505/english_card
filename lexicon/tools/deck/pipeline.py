"""One command for a batch of new French words, with no memory of its own (card #1701, owner 12/23, P1).

    python lexicon/tools/deck/pipeline.py --words <words_A_B.json> --range 2001-2150 --work <dir> [--set 2001]
                                          [--text-source web|offline] [--stop-before import] [--dry-run]

Run it again and again: everything it knows is in <work>/batch_state.json, so any session (or none) can continue it.
It does every step it can, then stops with its own exit code and a short message that names the file to write.

--text-source web (default; owner 12/23: Verification A reached 89.2 %, the offline build is not adopted, new words keep
the web flow and the etymology stays French text + AI English translation):

  step        what runs                                                             stops with
  text        new_words/run.py --work <work> --words .. --range .. --deliver <work>/web_deliv --batch <all>
              (lexicon data, Wiktionnaire pages, second recording, Piper, AI text, build, word_check, delivery; it
              skips what it has done, so every rerun of the pipeline simply runs it again). Its exit codes:
                10 AI todo      -> 20 NEED_AI (ai_todo/*.json -> ai_done/<same name>; the same stop asks for the storyboards)
                11 Qwen drafts  -> 23 NEED_SPOT_CHECK (only with --ai qwen: check ai_review.json, rerun with --accept)
                12 word_check   -> 22 WORD_CHECK_FAILED
              --skip-audio2, --usage, --ai, --accept are handed to run.py as they are. Real second recordings found after a
              --skip-audio2 delivery: run.py --supplement by hand (not a pipeline step).
  ai          only checks comfy_trial/scenes<set>.json (storyboards) when run.py had no AI todo   20 NEED_AI
  anim, import, dashboard   as below (import: import_batch.py --words <work>/web_deliv --tag <a>_<b> <animation delivery>)

--text-source offline (kept as an option; local files only, no network, no AI in the text step):

  step        what runs                                                             stops with
  text        new_words/offline_build.py (--frhtml <dir>: saved pages instead of the French extract)   -
  audio       new_words/fetch_audio.py (the planned Commons mp3 files, 1 request/s) -
  piper       new_words/piper_run.py (example sentences, stand-in second recording) -
  ai          needs <work>/ai_done.json for ai_todo.json and comfy_trial/scenes<set>.json (storyboards)   20 NEED_AI
  source      a field no local file has (ai_todo.json "needs_source")                21 NEED_SOURCE
  deliver     <work>/deliv_<a>_<b>/ = notes_<a>_<b>.json + media/                     -
  word_check  word_check.check_word on every note (animation still pending)         22 WORD_CHECK_FAILED

Both:
  anim        comfy_trial/ltx100.py batch --set <set> --paw --style chibi (flow v2)  24 NEED_JUDGE_START, 25 NEED_JUDGE,
                                                                                    26 BAD_COMPOSITION, 27 NO_RESOURCES
  import      deck/import_batch.py <text delivery> <animation delivery>             30 STOP_BEFORE (default: only Manager imports)
  dashboard   deck/dashboard.py
Exit 0 = every step done. 40 = a step's command failed (see the message). 2 = bad arguments (also: a work folder started
with the other --text-source).
Seconds per step add up in batch_state.json ("steps": {name: {status, seconds, runs, exit, at}}); in web mode run.py also
keeps its own per-step seconds in <work>/timing_<a>_<b>.json and stats_<a>_<b>.json in the delivery.
--dry-run prints each step, its state and the command it would run; it writes nothing and starts nothing.
--stop-before <step> stops before that step (default import; "none" runs everything, which closes and reopens Anki).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
NEW = HERE / "new_words"
COMFY = ROOT / "lexicon" / "tools" / "comfy_trial"
PIPER = ROOT / "lexicon" / "raw-data" / "card879_piper"
PIPER_PY, PIPER_MODEL = PIPER / "ttsenv" / "Scripts" / "python.exe", PIPER / "fr_FR-siwis-medium.onnx"

OK, NEED_AI, NEED_SOURCE, WORD_CHECK_FAILED, NEED_SPOT_CHECK = 0, 20, 21, 22, 23
NEED_JUDGE_START, NEED_JUDGE, BAD_COMPOSITION, NO_RESOURCES, STOP_BEFORE, STEP_FAILED = 24, 25, 26, 27, 30, 40
# ltx100.py batch (comfy_trial/batch.py): 0 done, 10 NEED_JUDGE, 11 NO_RESOURCES, 12 NEED_JUDGE_START, 13 BAD_COMPOSITION
LTX_EXIT = {10: NEED_JUDGE, 11: NO_RESOURCES, 12: NEED_JUDGE_START, 13: BAD_COMPOSITION}
STEPS = ["text", "audio", "piper", "ai", "source", "deliver", "word_check", "anim", "import", "dashboard"]
WEB_STEPS = ["text", "ai", "anim", "import", "dashboard"]   # run.py does text .. word_check in one command
# new_words/run.py: 0 all delivered, 10 AI todo written, 11 Qwen drafts wait for the spot check, 12 word_check failed
RUN_EXIT = {10: NEED_AI, 11: NEED_SPOT_CHECK, 12: WORD_CHECK_FAILED}


class Stop(Exception):
    """A step cannot go on by itself: exit code + the one-screen message."""

    def __init__(self, code: int, message: str):
        super().__init__(message)
        self.code, self.message = code, message


def rd(p, default=None):
    p = Path(p)
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def wr(p, obj):
    tmp = Path(str(p) + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, p)


def run_cmd(cmd, cwd=None) -> int:
    print(">>", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], cwd=str(cwd) if cwd else None,
                          env=dict(os.environ, PYTHONIOENCODING="utf-8")).returncode


# ---------------------------------------------------------------- the engine (tested in lexicon/tests/test_deck_pipeline.py)
def run_steps(steps, state_path, stop_before=None, dry_run=False, out=print, clock=time.time):
    """steps: [(name, func, describe)]. func() returns None when done or raises Stop; describe() is the command line(s).
    A step that is done is never run again; a step that stopped is tried again on the next run."""
    state_path = Path(state_path)
    st = rd(state_path, None) or {"version": 1, "steps": {}}
    if dry_run:
        out("dry run: nothing is started, nothing is written")
        for name, _, describe in steps:
            s = st["steps"].get(name, {})
            mark = " (stops here: --stop-before)" if name == stop_before and s.get("status") != "done" else ""
            out("  %-10s %-8s %6.0f s  %s%s" % (name, s.get("status", "to do"), s.get("seconds", 0), describe(), mark))
        return OK
    for name, func, _ in steps:
        s = st["steps"].setdefault(name, {"status": "to do", "seconds": 0, "runs": 0})
        if s["status"] == "done":
            continue
        if name == stop_before:
            s.update(status="waiting", exit=STOP_BEFORE)
            wr(state_path, st)
            out("STOP_BEFORE %s (exit %d): every step before it is done. Run it with --stop-before none, or by hand:\n  %s"
                % (name, STOP_BEFORE, dict((n, d) for n, _, d in steps)[name]()))
            return STOP_BEFORE
        t0 = clock()
        code, msg = OK, ""
        try:
            func()
        except Stop as e:
            code, msg = e.code, e.message
        s["seconds"] = round(s.get("seconds", 0) + clock() - t0, 1)
        s["runs"] = s.get("runs", 0) + 1
        s["exit"] = code
        s["at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        s["status"] = "done" if code == OK else "failed" if code == STEP_FAILED else "waiting"
        if msg:
            s["message"] = msg
        else:
            s.pop("message", None)
        wr(state_path, st)
        if code != OK:
            out("%s (exit %d) at step %s\n%s\nThen run the same command again." % (EXIT_NAME.get(code, "STOP"), code, name, msg))
            return code
        out("done: %s (%.0f s)" % (name, s["seconds"]))
    out("all steps done")
    return OK


EXIT_NAME = {NEED_SPOT_CHECK: "NEED_SPOT_CHECK", NEED_AI: "NEED_AI", NEED_SOURCE: "NEED_SOURCE", WORD_CHECK_FAILED: "WORD_CHECK_FAILED", NEED_JUDGE_START: "NEED_JUDGE_START",
             NEED_JUDGE: "NEED_JUDGE", BAD_COMPOSITION: "BAD_COMPOSITION", NO_RESOURCES: "NO_RESOURCES", STEP_FAILED: "STEP_FAILED"}


# ---------------------------------------------------------------- the steps
class Batch:
    def __init__(self, words, rng, work, set_name=None, frhtml=None, runner=run_cmd, text_source="web", run_args=()):
        self.text_source, self.run_args = text_source, list(run_args)
        self.words, self.range = Path(words).resolve(), rng
        self.lo, self.hi = map(int, rng.split("-"))
        self.tag = "%d_%d" % (self.lo, self.hi)
        self.work = Path(work).resolve()
        self.set = set_name or str(self.lo)
        self.frhtml = Path(frhtml).resolve() if frhtml else None
        self.run = runner
        self.deliv = self.work / ("deliv_" + self.tag)
        self.web_deliv = self.work / "web_deliv"
        self.scenes = COMFY / ("scenes%s.json" % self.set)
        self.ltx_dir = COMFY / "out2" / ("ltx%s_paw_chibi" % self.set)

    def f(self, name):
        return self.work / (name % self.tag if "%s" in name else name)

    def must(self, code, what):
        if code:
            raise Stop(STEP_FAILED, "%s failed (exit %d). Fix it, then rerun." % (what, code))

    # -- text
    def cmd_text(self):
        return [sys.executable, NEW / "offline_build.py", "--words", self.words, "--range", self.range, "--out", self.work] + (
            ["--frhtml", self.frhtml] if self.frhtml else [])

    def text(self):
        self.work.mkdir(parents=True, exist_ok=True)
        self.must(self.run(self.cmd_text()), "offline_build.py")

    # -- audio
    def cmd_audio(self):
        return [sys.executable, NEW / "fetch_audio.py", self.f("audio_plan_%s.json"), self.work / "media"]

    def audio(self):
        self.must(self.run(self.cmd_audio()), "fetch_audio.py")

    # -- piper
    def piper_todo(self):
        plan = rd(self.f("audio_plan_%s.json"), {})
        failed = rd(self.work / "audio_failed.json", {})
        words = [{"text_hash": p["text_hash"], "text": p["text"]} for p in plan.values() if p.get("kind") == "piper"]
        # a second recording that could not be downloaded gets the Piper stand-in too (run.py does the same)
        words += [{"text_hash": "w2_" + _h16(p["lemma"]), "text": p["lemma"]} for n, p in plan.items()
                  if p.get("kind") == "download" and p.get("field") == "Audio2" and n in failed]
        return rd(self.f("piper_todo_%s.json"), []), words

    def cmd_piper(self):
        return [[PIPER_PY, NEW / "piper_run.py", self.work / "piper_sentences.json", self.work / "piper", PIPER_MODEL],
                [PIPER_PY, NEW / "piper_run.py", self.work / "piper_words.json", self.work / "audio2_pp", PIPER_MODEL]]

    def piper(self):
        sent, words = self.piper_todo()
        for todo, name, cmd in zip((sent, words), ("piper_sentences.json", "piper_words.json"), self.cmd_piper()):
            out = Path(cmd[3])
            todo = [t for t in todo if not (out / (t["text_hash"] + ".mp3")).exists()]
            if todo:
                wr(self.work / name, todo)
                self.must(self.run(cmd), "piper_run.py")

    # -- ai: everything a model has to write, asked for in one stop
    def ai(self):
        todo = rd(self.work / "ai_todo.json", {"items": []})
        done = rd(self.work / "ai_done.json", {})
        open_items = [x for x in todo["items"] if x["id"] not in done]
        need = []
        if open_items:
            kinds = {}
            for x in open_items:
                kinds[x["kind"]] = kinds.get(x["kind"], 0) + 1
            need.append("1. %s  <- answers for %d items of %s (%s). Format and rules are in that file's \"how\"; "
                        "one fresh Sonnet sub-agent is enough. Everything written here is marked AI on the card."
                        % (self.work / "ai_done.json", len(open_items), self.work / "ai_todo.json",
                           ", ".join("%s %d" % kv for kv in sorted(kinds.items()))))
        if not self.scenes.exists():
            need.append("%d. %s  <- storyboards {word: {pos, shot, place, pose, scene, action, check, guid, rank}} for the words of %s "
                        "that can be drawn, {word: {\"no_anim\": \"reason\"}} for the others (recipes: lexicon/docs/mascot_playbook.md, "
                        "mascots/hamster.json storyboard_recipes)." % (len(need) + 1, self.scenes, self.f("list_%s.json")))
        if need:
            raise Stop(NEED_AI, "Write:\n" + "\n".join(need))
        if todo["items"]:   # answers are in: build the text again with them (seconds), new sentences get their recording
            self.text()
            self.piper()

    # -- source
    def source(self):
        ns = rd(self.work / "ai_todo.json", {}).get("needs_source") or []
        ok = rd(self.work / "needs_source_ok.json", [])
        left = [x for x in ns if x["id"] not in ok]
        if left:
            by = {}
            for x in left:
                by.setdefault(x["field"], []).append(x["id"].split(":", 1)[1])
            lines = ["  %s: %d words (%s%s)" % (f, len(w), ", ".join(w[:8]), "…" if len(w) > 8 else "") for f, w in sorted(by.items())]
            raise Stop(NEED_SOURCE, "No local file has these fields, and AI must not write them:\n" + "\n".join(lines) +
                       "\nEither give the source (French: pages <lemma>.html in a folder) and rerun with --frhtml <folder> --redo text,"
                       "\nor accept them empty: write %s = the list of ids from ai_todo.json \"needs_source\" (word_check then decides)."
                       % (self.work / "needs_source_ok.json"))

    # -- deliver
    def deliver(self):
        notes = rd(self.f("notes_%s.json"))
        plan = rd(self.f("audio_plan_%s.json"), {})
        failed = rd(self.work / "audio_failed.json", {})
        media = self.deliv / "media"
        media.mkdir(parents=True, exist_ok=True)
        src = {}
        for n, p in plan.items():
            if p.get("kind") == "piper":
                src[n] = self.work / "audio2_pp" / (p["text_hash"] + ".mp3")
            elif n in failed and p.get("field") == "Audio2":
                stand = "frtop2_pp_%s.mp3" % _h16(p["lemma"])
                src[stand] = self.work / "audio2_pp" / ("w2_%s.mp3" % _h16(p["lemma"]))
                for note in notes:
                    if note["lemma"] == p["lemma"]:
                        note["fields"]["Audio2"] = "[sound:%s]" % stand
            else:
                src[n] = self.work / "media" / n
        used = set()
        for note in notes:
            for fld in ("Audio", "Audio2", "Examples"):
                used |= {x or y for x, y in re.findall(r'\[sound:([^\]]+)\]|src="([^"]+)"', note["fields"].get(fld, ""))}
        for n in used:
            s = src.get(n) or (self.work / "piper" / (n[len("frtop_piper_"):]) if n.startswith("frtop_piper_") else None)
            if s and Path(s).exists() and not (media / n).exists():
                shutil.copy2(s, media / n)
        wr(self.deliv / ("notes_%s.json" % self.tag), notes)
        shutil.copy2(self.f("list_%s.json"), self.deliv / ("list_%s.json" % self.tag))

    # -- word_check
    def word_check(self):
        sys.path.insert(0, str(HERE))
        import word_check as wc
        notes = rd(self.deliv / ("notes_%s.json" % self.tag))
        media = set(os.listdir(self.deliv / "media"))
        no_anim, pron = wc.no_anim_words(), wc.pron_verdicts()
        words, bad = {}, []
        for n in notes:
            probs = wc.check_word(n["fields"], media, no_anim, pron)
            if probs:
                words[n["lemma"]] = ["%s%s" % ("（待做）" if c == "anim" else "", m) for c, m in probs]
            real = [m for c, m in probs if c != "anim"]
            if real:
                bad.append({"word": n["lemma"], "problems": real})
        rep = self.deliv / ("word_check_%s.json" % self.tag)
        wr(rep, {"notes": len(notes), "pass": len(notes) - len(bad), "pending": ["anim"], "words": words, "for_owner": bad})
        if bad:
            lines = ["  %s: %s" % (b["word"], "；".join(b["problems"])) for b in bad[:12]]
            raise Stop(WORD_CHECK_FAILED, "%d of %d words fail word_check (report: %s):\n%s%s\nFix the cause (a missing source -> "
                       "see ai_todo.json; a missing form -> answer it in ai_done.json), then rerun with --redo text."
                       % (len(bad), len(notes), rep, "\n".join(lines), "\n  …" if len(bad) > 12 else ""))

    # -- web mode: new_words/run.py is the whole text part (owner 12/23: the default)
    def cmd_web_text(self):
        return [sys.executable, NEW / "run.py", "--work", self.work, "--words", self.words, "--range", self.range,
                "--deliver", self.web_deliv, "--batch", self.hi - self.lo + 1] + self.run_args

    def storyboards_line(self, n):
        return ("%d. %s  <- storyboards {word: {pos, shot, place, pose, scene, action, check, guid, rank}} for the words that can "
                "be drawn, {word: {\"no_anim\": \"reason\"}} for the others. The words: ranks %s of %s (after delivery also %s). "
                "Recipes: lexicon/docs/mascot_playbook.md, mascots/hamster.json storyboard_recipes."
                % (n, self.scenes, self.range, self.words, self.web_deliv / ("list_%s.json" % self.tag)))

    def web_text(self):
        self.work.mkdir(parents=True, exist_ok=True)
        code = self.run(self.cmd_web_text())
        if code == 0:
            return
        if code == 10:
            todo, done = self.work / "ai_todo", self.work / "ai_done"
            files = sorted(f.name for f in todo.glob("*.json") if not (done / f.name).exists()) if todo.is_dir() else []
            need = ["1. %s\\<same name> for each of: %s  <- one Sonnet sub-agent per file; the prompts are in %s. Then %s = "
                    "{file: {\"agents\": 1, \"tokens\": n, \"model\": \"sonnet\"}}. Spot-check 50 items before the rerun; "
                    "everything written here is marked AI on the card."
                    % (done, ", ".join(files) or "(see the folder)", todo / "README.md", done / "_usage.json")]
            if not self.scenes.exists():   # same round trip: the storyboards need only the word list
                need.append(self.storyboards_line(2))
            raise Stop(NEED_AI, "Write:\n" + "\n".join(need))
        if code == 11:
            raise Stop(NEED_SPOT_CHECK, "Qwen drafted the AI text into %s. Check the 50 items in %s:\n  fewer than 10 %% wrong -> rerun "
                       "this command with --accept;\n  otherwise delete %s and rerun with --ai claude."
                       % (self.work / "ai_done", self.work / "ai_review.json", self.work / "ai_done"))
        if code == 12:
            raise Stop(WORD_CHECK_FAILED, "A batch fails word_check (report: %s; run.py printed the words above).\nFix the cause "
                       "(forms: new_words/forms_1692.py MANUAL, or manual.json in %s), then rerun."
                       % (self.work / ("wc_%s.json" % self.tag), self.work))
        raise Stop(STEP_FAILED, "run.py failed (exit %d); the failing step is in its output above. Fix it, then rerun "
                   "(it skips what is done)." % code)

    def web_ai(self):
        if not self.scenes.exists():
            raise Stop(NEED_AI, "Write:\n" + self.storyboards_line(1))

    def cmd_web_import(self):
        return [sys.executable, HERE / "import_batch.py", "--words", self.web_deliv, "--tag", self.tag, self.ltx_dir / "delivery"]

    def web_import(self):
        self.must(self.run(self.cmd_web_import()), "import_batch.py")

    def web_steps(self):
        show = lambda c: " ".join(str(x) for x in c)
        return [
            ("text", self.web_text, lambda: show(self.cmd_web_text())),
            ("ai", self.web_ai, lambda: "(checks the storyboards %s)" % self.scenes),
            ("anim", self.anim, lambda: "cd %s && %s" % (COMFY, show(self.cmd_anim()))),
            ("import", self.web_import, lambda: show(self.cmd_web_import())),
            ("dashboard", self.dashboard, lambda: show(self.cmd_dashboard())),
        ]

    # -- animation
    def cmd_anim(self):
        return [sys.executable, "ltx100.py", "batch", "--set", self.set, "--paw", "--style", "chibi"]

    def anim(self):
        code = self.run(self.cmd_anim(), cwd=COMFY)
        d = self.ltx_dir
        if code == 0:
            return
        if code == 12:
            raise Stop(NEED_JUDGE_START, "Look at the start stills: %s (sheets in %s).\nWrite %s = {word: {\"ok\": true|false, \"why\": \"…\", "
                       "\"try\": <the try shown in judge_todo.json>}} for every word listed (object drawn big? no human hands? the right mascot?)."
                       % (d / "judge_todo.json", d / "judge_start", d / "claude_judge_start.json"))
        if code == 10:
            raise Stop(NEED_JUDGE, "Look at the clips: %s (3-frame sheets in %s).\nWrite %s = {word: {\"ok\": true|false, \"why\": \"…\", "
                       "\"seed\": <seed in judge_todo.json>}} for every word listed (Q1/Q6/Q7/Q8, hamster.json hand standard)."
                       % (d / "judge_todo.json", d, d / "claude_judge.json"))
        if code == 13:
            raise Stop(BAD_COMPOSITION, "The storyboards are too alike (ltx100 printed the list above). Edit shot / place / pose in %s." % self.scenes)
        if code == 11:
            raise Stop(NO_RESOURCES, "RAM / VRAM / GPU stayed short for 60 minutes (another job has the GPU). Nothing to write: rerun later.")
        raise Stop(STEP_FAILED, "ltx100.py batch failed (exit %d); its log is in %s." % (code, COMFY / "out2"))

    # -- import + dashboard
    def cmd_import(self):
        return [sys.executable, HERE / "import_batch.py", self.deliv, self.ltx_dir / "delivery"]

    def do_import(self):
        self.must(self.run(self.cmd_import()), "import_batch.py")

    def cmd_dashboard(self):
        return [sys.executable, HERE / "dashboard.py"]

    def dashboard(self):
        self.must(self.run(self.cmd_dashboard()), "dashboard.py")

    def steps(self):
        if self.text_source == "web":
            return self.web_steps()
        show = lambda c: " ".join(str(x) for x in c)
        return [
            ("text", self.text, lambda: show(self.cmd_text())),
            ("audio", self.audio, lambda: show(self.cmd_audio())),
            ("piper", self.piper, lambda: " ; ".join(show(c) for c in self.cmd_piper())),
            ("ai", self.ai, lambda: "(checks %s and %s; rebuilds the text when the answers are in)" % (self.work / "ai_done.json", self.scenes)),
            ("source", self.source, lambda: "(checks ai_todo.json needs_source against %s)" % (self.work / "needs_source_ok.json")),
            ("deliver", self.deliver, lambda: "(copies notes + media to %s)" % self.deliv),
            ("word_check", self.word_check, lambda: "(word_check.check_word on %s, animation pending)" % self.deliv),
            ("anim", self.anim, lambda: "cd %s && %s" % (COMFY, show(self.cmd_anim()))),
            ("import", self.do_import, lambda: show(self.cmd_import())),
            ("dashboard", self.dashboard, lambda: show(self.cmd_dashboard())),
        ]


def _h16(t):
    import hashlib
    return hashlib.sha1(t.encode()).hexdigest()[:16]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--words", required=True, help="word list json (lemma, pos, rank, guid, meaning_en, concrete)")
    ap.add_argument("--range", required=True, help="ranks, e.g. 2001-2150")
    ap.add_argument("--work", required=True, help="work folder; holds batch_state.json and every intermediate file")
    ap.add_argument("--set", help="animation set name (scenes<set>.json, out2/ltx<set>_paw_chibi); default: the first rank")
    ap.add_argument("--text-source", choices=["web", "offline"], default="web",
                    help="web = new_words/run.py (default, owner 12/23); offline = offline_build.py, local files only")
    ap.add_argument("--frhtml", help="offline only: folder of fr.wiktionary pages already on disk (<lemma>.html)")
    ap.add_argument("--skip-audio2", action="store_true", help="web only, handed to run.py: Piper stands in for the second recording")
    ap.add_argument("--usage", help='web only, handed to run.py: plan usage now as "5h%%,weekly%%"')
    ap.add_argument("--ai", choices=["claude", "qwen"], help="web only, handed to run.py (default there: claude)")
    ap.add_argument("--accept", action="store_true", help="web only, handed to run.py: the Qwen spot check passed")
    ap.add_argument("--stop-before", default="import", choices=STEPS + ["none"])
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--redo", choices=STEPS, help="do this step and every later one again (their seconds are kept and added to)")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"\d+-\d+", a.range):
        ap.error("--range looks like 2001-2150")
    web = a.text_source == "web"
    if web and a.frhtml:
        ap.error("--frhtml belongs to --text-source offline")
    if not web and (a.skip_audio2 or a.usage or a.ai or a.accept):
        ap.error("--skip-audio2 / --usage / --ai / --accept belong to --text-source web")
    names = WEB_STEPS if web else STEPS
    for opt, v in (("--stop-before", a.stop_before), ("--redo", a.redo)):
        if v and v != "none" and v not in names:
            ap.error("%s %s: --text-source %s has the steps %s" % (opt, v, a.text_source, ", ".join(names)))
    run_args = (["--skip-audio2"] if a.skip_audio2 else []) + (["--usage", a.usage] if a.usage else []) + (
        ["--ai", a.ai] if a.ai else []) + (["--accept"] if a.accept else [])
    b = Batch(a.words, a.range, a.work, a.set, a.frhtml, text_source=a.text_source, run_args=run_args)
    sp = b.work / "batch_state.json"
    was = ((rd(sp, None) or {}).get("batch") or {}).get("text_source", a.text_source if not sp.exists() else "offline")
    if was != a.text_source:
        ap.error("%s was started with --text-source %s; use that, or another --work folder" % (b.work, was))
    if not a.dry_run:
        b.work.mkdir(parents=True, exist_ok=True)
        st = rd(sp, None) or {"version": 1, "steps": {}}
        st["batch"] = {"words": str(b.words), "range": a.range, "set": b.set, "text_source": a.text_source, "frhtml": str(b.frhtml) if b.frhtml else None}
        redo(st, a.redo)
        wr(sp, st)
    return run_steps(b.steps(), sp, None if a.stop_before == "none" else a.stop_before, a.dry_run)


def redo(st, step):
    """mark `step` and every later step as not done (state only; files are kept, so finished work is skipped again)"""
    if step:
        for name in STEPS[STEPS.index(step):]:
            if name in st["steps"]:
                st["steps"][name]["status"] = "to do"
    return st


if __name__ == "__main__":
    sys.exit(main())
