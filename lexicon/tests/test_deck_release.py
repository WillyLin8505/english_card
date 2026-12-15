"""lexicon/tools/deck/release.py (card #1655): dry-run flow, GUID guard, failure + resume, retire."""
import importlib.util
import json
import sqlite3
import zipfile
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location(
    "deck_release", Path(__file__).resolve().parents[1] / "tools" / "deck" / "release.py")
release = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(release)


def make_apkg(path: Path, notes: dict[str, str], gifs: int = 1) -> Path:
    db = path.with_suffix(".sqlite")
    if db.exists():
        db.unlink()
    con = sqlite3.connect(db)
    con.execute("create table notes (id integer primary key, guid text, flds text)")
    con.executemany("insert into notes (guid, flds) values (?, ?)", notes.items())
    con.commit()
    con.close()
    media = {str(i): f"g{i}.gif" for i in range(gifs)}
    media[str(gifs)] = "a.mp3"
    with zipfile.ZipFile(path, "w") as z:
        z.write(db, "collection.anki2")
        z.writestr("media", json.dumps(media))
        for k in media:
            z.writestr(k, b"x" * 10)
    db.unlink()
    return path


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "STATE_ROOT", tmp_path / "state")
    monkeypatch.setattr(release, "BUILD_DIR", tmp_path / "build")
    monkeypatch.setattr(release, "env", lambda name: "")  # no R2 keys
    monkeypatch.setenv("DECK_RELEASE_NO_ISSUE", "1")
    (tmp_path / "build").mkdir()
    return tmp_path


def history(tmp):
    return release.history(tmp / "state" / "dryrun")


def test_dry_run_publishes_and_writes_posts(env):
    apkg = make_apkg(env / "build" / "a.apkg", {"g1": "chat\x1fcat", "g2": "chien\x1fdog"}, gifs=2)
    assert release.main(["--dry-run", "--apkg", str(apkg), "--version", "v2027.01"]) == 0
    state = json.loads((env / "state/dryrun/v2027.01/state.json").read_text(encoding="utf-8"))
    assert {s: v["status"] for s, v in state["steps"].items()} == {
        "build": "done", "check": "done", "test": "skipped", "upload": "done", "link": "done",
        "posts": "done", "announce": "done", "retire": "done"}
    assert state["info"]["notes"] == 2 and state["info"]["gifs"] == 2
    post = (env / "state/dryrun/v2027.01/post_vocus.md").read_text(encoding="utf-8")
    assert "2027 年 1 月版" in post and "共 2 張卡、2 個 GIF" in post and state["info"]["token"] in post
    assert (env / "state/dryrun/_r2_simulated" / state["info"]["r2_key"]).exists()
    assert history(env)[-1]["outcome"] == "published"


def test_removed_guid_stops_the_release(env):
    a = make_apkg(env / "build" / "a.apkg", {"g1": "x", "g2": "y"})
    assert release.main(["--dry-run", "--apkg", str(a), "--version", "v2027.01"]) == 0
    b = make_apkg(env / "build" / "b.apkg", {"g1": "x2", "g3": "z"})
    assert release.main(["--dry-run", "--apkg", str(b), "--version", "v2027.02"]) == 1
    state = json.loads((env / "state/dryrun/v2027.02/state.json").read_text(encoding="utf-8"))
    assert state["steps"]["check"]["status"] == "failed" and "GUID" in state["steps"]["check"]["detail"]
    assert "upload" not in state["steps"]
    # the owner confirms the word really goes: resume with --allow-removed
    assert release.main(["--dry-run", "--resume", "--allow-removed"]) == 0
    state = json.loads((env / "state/dryrun/v2027.02/state.json").read_text(encoding="utf-8"))
    assert state["info"]["new_notes"] == 1 and state["info"]["changed_notes"] == 1


def test_failed_upload_resumes_from_that_step(env):
    a = make_apkg(env / "build" / "a.apkg", {"g1": "x"})
    assert release.main(["--dry-run", "--apkg", str(a), "--version", "v2027.03",
                         "--simulate-fail", "upload"]) == 1
    log = (env / "state/dryrun/v2027.03/release.log").read_text(encoding="utf-8")
    assert "停在第 4 步〈上傳 R2〉" in log
    assert release.main(["--dry-run", "--resume"]) == 0
    state = json.loads((env / "state/dryrun/v2027.03/state.json").read_text(encoding="utf-8"))
    assert state["steps"]["check"]["tries"] == 1 and state["steps"]["upload"]["tries"] == 2
    assert [r["outcome"] for r in history(env)] == ["failed:upload", "published"]


def test_newest_build_is_picked_and_old_links_retired(env):
    keys = []
    for i, v in enumerate(["v2027.01", "v2027.02", "v2027.03"]):
        make_apkg(env / "build" / f"deck{i}.apkg", {f"g{n}": "x" for n in range(i + 1)})
        assert release.main(["--dry-run", "--version", v]) == 0
        st = json.loads((env / f"state/dryrun/{v}/state.json").read_text(encoding="utf-8"))
        assert st["info"]["notes"] == i + 1  # the newest file in the build folder
        keys.append(st["info"]["r2_key"])
    sim = env / "state/dryrun/_r2_simulated"
    assert not (sim / keys[0]).exists()          # two months old: link removed
    assert (sim / keys[1]).exists() and (sim / keys[2]).exists()


def test_no_build_says_which_step_and_why(env, capsys):
    assert release.main(["--dry-run", "--version", "v2027.04"]) == 1
    out = capsys.readouterr().out
    assert "停在第 1 步〈取得牌組檔〉" in out and "#1646" in out


def test_real_run_without_keys_waits_for_the_owner_then_posted(env):
    a = make_apkg(env / "build" / "a.apkg", {"g1": "x"})
    assert release.main(["--apkg", str(a), "--version", "v2027.05"]) == 0
    rows = release.history(env / "state")
    assert rows[-1]["outcome"] == "waiting_owner"
    state = json.loads((env / "state/v2027.05/state.json").read_text(encoding="utf-8"))
    assert state["info"]["upload_mode"] == "simulated" and state["steps"]["announce"]["status"] == "waiting"
    assert "retire" not in state["steps"]
    assert release.main(["posted", "v2027.05"]) == 0
    state = json.loads((env / "state/v2027.05/state.json").read_text(encoding="utf-8"))
    assert all(state["steps"][s]["status"] in ("done", "skipped") for s in release.STEPS)
    assert release.history(env / "state")[-1]["outcome"] == "published"
