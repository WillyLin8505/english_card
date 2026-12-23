"""deck/pipeline.py (card #1701): the state machine — resume, exit codes, seconds, dry run. No Anki, no GPU, no network."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "deck"))
import pipeline as pl  # noqa: E402


def fake_steps(log, stops):
    """three steps; `stops` = {name: [codes to stop with, one per run]} (empty list -> done)"""
    def mk(name):
        def f():
            log.append(name)
            if stops.get(name):
                raise pl.Stop(stops[name].pop(0), "write %s.json" % name)
        return (name, f, lambda: "cmd " + name)
    return [mk("text"), mk("ai"), mk("import")]


def test_runs_all_steps_and_records_seconds(tmp_path):
    log, sp = [], tmp_path / "batch_state.json"
    ticks = iter(range(0, 1000, 5))
    assert pl.run_steps(fake_steps(log, {}), sp, out=lambda *_: None, clock=lambda: next(ticks)) == pl.OK
    st = json.loads(sp.read_text(encoding="utf-8"))
    assert log == ["text", "ai", "import"]
    assert [st["steps"][n]["status"] for n in ("text", "ai", "import")] == ["done"] * 3
    assert st["steps"]["text"]["seconds"] == 5 and st["steps"]["text"]["runs"] == 1


def test_stops_with_the_steps_code_then_resumes_at_that_step(tmp_path):
    log, sp, said = [], tmp_path / "batch_state.json", []
    stops = {"ai": [pl.NEED_AI]}
    assert pl.run_steps(fake_steps(log, stops), sp, out=said.append) == pl.NEED_AI
    assert log == ["text", "ai"]
    assert "NEED_AI" in said[-1] and "write ai.json" in said[-1]
    st = json.loads(sp.read_text(encoding="utf-8"))
    assert st["steps"]["ai"]["status"] == "waiting" and st["steps"]["ai"]["exit"] == pl.NEED_AI
    # rerun: text is not run again, ai is tried again and now passes, import follows
    assert pl.run_steps(fake_steps(log, stops), sp, out=said.append) == pl.OK
    assert log == ["text", "ai", "ai", "import"]
    st = json.loads(sp.read_text(encoding="utf-8"))
    assert st["steps"]["ai"]["runs"] == 2 and st["steps"]["ai"]["status"] == "done" and "message" not in st["steps"]["ai"]


def test_seconds_add_up_across_reruns(tmp_path):
    sp = tmp_path / "batch_state.json"
    stops = {"text": [pl.STEP_FAILED]}
    t = iter([0, 7, 100, 103, 103, 103, 103, 103])
    assert pl.run_steps(fake_steps([], stops), sp, out=lambda *_: None, clock=lambda: next(t)) == pl.STEP_FAILED
    assert json.loads(sp.read_text(encoding="utf-8"))["steps"]["text"]["status"] == "failed"
    assert pl.run_steps(fake_steps([], stops), sp, out=lambda *_: None, clock=lambda: next(t)) == pl.OK
    assert json.loads(sp.read_text(encoding="utf-8"))["steps"]["text"]["seconds"] == 10


def test_stop_before_import_is_the_gate_for_manager(tmp_path):
    log, sp, said = [], tmp_path / "batch_state.json", []
    assert pl.run_steps(fake_steps(log, {}), sp, stop_before="import", out=said.append) == pl.STOP_BEFORE
    assert log == ["text", "ai"] and "cmd import" in said[-1]
    assert pl.run_steps(fake_steps(log, {}), sp, stop_before="import", out=said.append) == pl.STOP_BEFORE  # still held
    assert pl.run_steps(fake_steps(log, {}), sp, stop_before=None, out=said.append) == pl.OK
    assert log == ["text", "ai", "import"]


def test_dry_run_starts_nothing_and_writes_nothing(tmp_path):
    log, sp, said = [], tmp_path / "batch_state.json", []
    assert pl.run_steps(fake_steps(log, {}), sp, stop_before="import", dry_run=True, out=said.append) == pl.OK
    assert log == [] and not sp.exists() and list(tmp_path.iterdir()) == []
    assert any("cmd text" in s for s in said) and any("stops here" in s for s in said)


def test_redo_marks_the_step_and_later_ones():
    st = {"steps": {n: {"status": "done", "seconds": 3} for n in pl.STEPS}}
    pl.redo(st, "deliver")
    assert st["steps"]["piper"]["status"] == "done" and st["steps"]["deliver"]["status"] == "to do"
    assert st["steps"]["dashboard"]["status"] == "to do" and st["steps"]["deliver"]["seconds"] == 3


@pytest.mark.parametrize("ltx_exit, code", [(10, pl.NEED_JUDGE), (12, pl.NEED_JUDGE_START), (13, pl.BAD_COMPOSITION),
                                            (11, pl.NO_RESOURCES), (1, pl.STEP_FAILED)])
def test_animation_exit_codes_become_distinct_stops(tmp_path, ltx_exit, code):
    calls = []
    b = pl.Batch(tmp_path / "w.json", "2001-2010", tmp_path / "work", runner=lambda cmd, cwd=None: calls.append((cmd, cwd)) or ltx_exit)
    with pytest.raises(pl.Stop) as e:
        b.anim()
    assert e.value.code == code
    cmd, cwd = calls[0]
    assert [str(c) for c in cmd[1:]] == ["ltx100.py", "batch", "--set", "2001", "--paw", "--style", "chibi"] and cwd == pl.COMFY
    if code in (pl.NEED_JUDGE, pl.NEED_JUDGE_START):
        assert "claude_judge" in e.value.message and "ltx2001_paw_chibi" in e.value.message


def test_ai_step_names_both_files_then_rebuilds_text(tmp_path, monkeypatch):
    calls = []
    work = tmp_path / "work"
    work.mkdir()
    b = pl.Batch(tmp_path / "w.json", "2001-2010", work, runner=lambda cmd, cwd=None: calls.append(cmd) or 0)
    b.scenes = tmp_path / "scenes2001.json"            # never the real comfy_trial folder
    pl.wr(work / "ai_todo.json", {"items": [{"id": "gloss:syn:a:b", "kind": "gloss"}], "needs_source": []})
    with pytest.raises(pl.Stop) as e:
        b.ai()
    assert e.value.code == pl.NEED_AI and "ai_done.json" in e.value.message and "scenes2001.json" in e.value.message
    pl.wr(work / "ai_done.json", {"gloss:syn:a:b": "thing"})
    with pytest.raises(pl.Stop) as e:
        b.ai()
    assert "ai_done.json  <-" not in e.value.message and "scenes2001.json" in e.value.message   # only the storyboards are left
    pl.wr(b.scenes, {})
    b.ai()
    assert any("offline_build.py" in str(c[1]) for c in calls)     # answers in -> the text is built again


def test_source_step_stops_until_accepted(tmp_path):
    work = tmp_path / "work"
    work.mkdir()
    b = pl.Batch(tmp_path / "w.json", "2001-2010", work)
    pl.wr(work / "ai_todo.json", {"items": [], "needs_source": [{"id": "french:chat", "kind": "needs_source", "field": "French"}]})
    with pytest.raises(pl.Stop) as e:
        b.source()
    assert e.value.code == pl.NEED_SOURCE and "French: 1 words (chat)" in e.value.message
    pl.wr(work / "needs_source_ok.json", ["french:chat"])
    b.source()
