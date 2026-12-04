"""Card #1615 / issue #1936: heavy_lock never starts a job without the slot, and the tree a holder starts
ends with it (timeout, holder killed). Also: every Python launcher of `flutter test` goes through the lock."""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

import psutil
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "lexicon" / "tools"))
import heavy_lock  # noqa: E402

# a child that starts a grandchild (like flutter.bat -> flutter_tester), writes its pid, then waits
SLEEPER = ("import subprocess,sys,time;"
           "g=subprocess.Popen([sys.executable,'-c','import time;time.sleep(120)']);"
           "open(sys.argv[1],'w').write(str(g.pid));time.sleep(120)")


@pytest.fixture
def lock(tmp_path, monkeypatch):
    monkeypatch.setattr(heavy_lock, "LOCK", tmp_path / "h.lock")
    monkeypatch.setattr(heavy_lock, "HOLDER", tmp_path / "h.holder.json")
    monkeypatch.setattr(heavy_lock, "_FH", None)
    monkeypatch.delenv(heavy_lock.ENV, raising=False)
    yield tmp_path
    heavy_lock.release()


def _hold(path: Path) -> subprocess.Popen:
    """Another process holding the lock file (as a running heavy job would)."""
    code = ("import sys,time;sys.path.insert(0,sys.argv[2]);import heavy_lock;"
            "fh=open(sys.argv[1],'a+');assert heavy_lock._try(fh);print('held',flush=True);time.sleep(60)")
    p = subprocess.Popen([sys.executable, "-c", code, str(path), str(ROOT / "lexicon" / "tools")],
                         stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline().strip() == "held"
    return p


def _gone(pid: int, wait_s: float = 10) -> bool:
    end = time.time() + wait_s
    while time.time() < end:
        if not psutil.pid_exists(pid) or psutil.Process(pid).status() == psutil.STATUS_ZOMBIE:
            return True
        time.sleep(0.2)
    return False


def _grandchild(pidfile: Path) -> int:
    end = time.time() + 20
    while time.time() < end:
        if pidfile.exists() and pidfile.read_text().strip():
            return int(pidfile.read_text())
        time.sleep(0.1)
    raise AssertionError("grandchild never started")


def test_busy_slot_starts_nothing(lock, monkeypatch):
    holder = _hold(lock / "h.lock")
    marker = lock / "ran"
    try:
        monkeypatch.setattr(heavy_lock.time, "sleep", lambda s: None)
        with pytest.raises(heavy_lock.Busy):
            heavy_lock.run([sys.executable, "-c", f"open(r'{marker}','w')"], wait_s=0)
        assert not marker.exists() and heavy_lock._FH is None
        # the CLI form too: exit 75 and the command never runs
        monkeypatch.setattr(heavy_lock, "require", lambda timeout_s=0: (_ for _ in ()).throw(heavy_lock.Busy("x")))
        assert heavy_lock.main(["run", "--", sys.executable, "-c", f"open(r'{marker}','w')"]) == heavy_lock.BUSY_EXIT
        assert not marker.exists()
    finally:
        holder.kill(); holder.wait()


def test_free_slot_runs_and_holds(lock):
    marker = lock / "ran"
    assert heavy_lock.run([sys.executable, "-c", f"open(r'{marker}','w')"], wait_s=0) == 0
    assert marker.exists() and os.environ.get(heavy_lock.ENV) == "1"
    # a second process cannot take it while we hold it
    probe = subprocess.run([sys.executable, "-c", "import sys;sys.path.insert(0,sys.argv[2]);import heavy_lock;"
                            "print(heavy_lock._try(open(sys.argv[1],'a+')))", str(lock / "h.lock"),
                            str(ROOT / "lexicon" / "tools")], capture_output=True, text=True)
    assert probe.stdout.strip() == "False"


def test_timeout_ends_the_whole_tree(lock):
    pidfile = lock / "g.pid"
    with pytest.raises(subprocess.TimeoutExpired):
        heavy_lock.run([sys.executable, "-c", SLEEPER, str(pidfile)], timeout=4, wait_s=0)
    assert _gone(_grandchild(pidfile))


@pytest.mark.skipif(os.name != "nt", reason="kill-on-close job is Windows only")
def test_killed_holder_takes_its_tree_along(lock):
    pidfile = lock / "g.pid"
    env = {**os.environ, heavy_lock.ENV: "1"}       # skip the real lock; this is about the child tree
    p = subprocess.Popen([sys.executable, str(ROOT / "lexicon" / "tools" / "heavy_lock.py"), "run", "--",
                          sys.executable, "-c", SLEEPER, str(pidfile)], env=env)
    g = _grandchild(pidfile)
    subprocess.run(["taskkill", "/F", "/PID", str(p.pid)], capture_output=True)   # holder only, no /T
    p.wait()
    assert _gone(g)


def test_every_flutter_test_launcher_takes_the_lock():
    """A Python script that starts `flutter test` must call heavy_lock.run (issue #1936: card224_pin_range.py
    called subprocess.call(flutter.bat test) and ran a 10 GB flutter_tester beside another heavy job)."""
    launch = re.compile(r"subprocess\.(call|run|Popen|check_call|check_output)\(\s*\[?\s*['\"]?(flutter|\w*FLUTTER|flutter_cmd)"
                        r"[^\n]*\btest\b", re.I)
    bad = []
    for d in (ROOT / "app" / "test", ROOT / "app" / "tool", ROOT / "lexicon" / "tools", ROOT / "tools"):
        for f in d.rglob("*.py") if d.exists() else ():
            for n, line in enumerate(f.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if launch.search(line):
                    bad.append(f"{f.relative_to(ROOT)}:{n}")
    assert not bad, "use heavy_lock.run for flutter test: " + ", ".join(bad)
