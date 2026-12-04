"""Card #731 / issue #872: one heavy job at a time on this PC (qc check --live, flutter test, full
exports, card*_measure scans). The OS lock dies with the process, so a crash never blocks the next.

    python lexicon/tools/heavy_lock.py run -- flutter test      # waits for its turn, then runs it
    (Qwen scripts such as card828_translate.py are routed to the light qwen_slot lock instead, card #1071)
    from heavy_lock import slot; slot()                         # inside a script: wait, hold until exit
    heavy_lock.run(["flutter.bat", "test", ...], timeout=540)   # inside a script: lock + run + end its tree

Card #1615 / issue #1936: a job that did not get the slot is never started (`run` exits 75, `require` /
`run()` raise Busy), and the child tree a holder starts is ended with it: on a timeout, and on Windows also
when the holder itself dies (kill-on-close job), so a flutter_tester never keeps running without the lock.
Python launchers of `flutter test` must go through run() (lexicon/tests/test_heavy_lock.py checks the tree).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import proc_identity  # noqa: E402

LOCK = Path(__file__).resolve().parents[1] / "state" / "heavy.lock"
HOLDER = LOCK.with_name("heavy.holder.json")  # who holds the lock (card #1044): dispatch_tick ends an orphan
ENV = "HEAVY_LOCK_HELD"  # children of a holder skip the lock (else qc inside `run` would deadlock)
BUSY_EXIT = 75          # EX_TEMPFAIL: `run` gave up waiting and started nothing; rerun later
_FH = None


class Busy(RuntimeError):
    """The heavy slot did not come free in time; nothing was started."""


def _try(fh) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def slot(timeout_s: float = 3000.0) -> bool:
    """Wait for the heavy-job slot; keep it until this process exits. False = gave up waiting:
    the caller must not start its heavy work (card #1615); use require() to get an exception instead."""
    global _FH
    if os.environ.get(ENV) or _FH is not None:
        return True
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    _FH = open(LOCK, "a+")
    end = time.time() + timeout_s
    while not _try(_FH):
        if time.time() > end:
            release()       # a later slot() in this process must not take the open file for the lock
            return False
        time.sleep(5)
    os.environ[ENV] = "1"
    _write_holder()
    return True


def require(timeout_s: float = 3000.0) -> None:
    """slot() or raise Busy: for scripts that must not run their heavy step without the lock."""
    if not slot(timeout_s):
        h = holder() or {}
        raise Busy(f"heavy_lock: slot still busy after {timeout_s:.0f} s (holder pid {h.get('pid')}, "
                   f"card {h.get('card')}); nothing started, rerun later")


def _write_holder():
    """Record this process as the holder; LEXICON_CARD / LEXICON_AGENT come from launch_agent."""
    pid = os.getpid()
    card = os.environ.get("LEXICON_CARD")
    info = {"pid": pid, "started": proc_identity.process_started(pid), "at": time.time(),
            "card": int(card) if card and card.isdigit() else None, "agent": os.environ.get("LEXICON_AGENT")}
    HOLDER.write_text(json.dumps(info), encoding="utf-8")


def holder() -> dict | None:
    """The recorded lock holder (may be stale: check proc_identity.run_alive before acting on it)."""
    try:
        info = json.loads(HOLDER.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return info if isinstance(info, dict) else None


def release():
    """Give the slot back early, for a caller that needs it for only part of its run."""
    global _FH
    if _FH is None:
        return
    _FH.close()     # closing drops the OS lock
    _FH = None
    os.environ.pop(ENV, None)


def _tree_job(pid: int):
    """Windows: put the child in a kill-on-close job, so its tree ends when this holder dies or closes the
    handle. Best effort (None): nested jobs need Windows 8+, the dispatched CLI's own job stays as it is."""
    if os.name != "nt":
        return None
    try:
        import ctypes
        from ctypes import wintypes
        import job_limits
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.CreateJobObjectW.restype = wintypes.HANDLE
        k.OpenProcess.restype = wintypes.HANDLE
        job = k.CreateJobObjectW(None, None)
        if not job:
            return None
        e = job_limits._Ext()
        e.Basic.LimitFlags = 0x2000     # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, no other limit
        h = k.OpenProcess(job_limits.PROCESS_SET_QUOTA | job_limits.PROCESS_TERMINATE, False, pid)
        ok = bool(h) and k.SetInformationJobObject(wintypes.HANDLE(job), 9, ctypes.byref(e), ctypes.sizeof(e))             and k.AssignProcessToJobObject(wintypes.HANDLE(job), wintypes.HANDLE(h))
        if h:
            k.CloseHandle(wintypes.HANDLE(h))
        if not ok:
            k.CloseHandle(wintypes.HANDLE(job))
            return None
        return (k, job)
    except Exception:  # noqa: BLE001
        return None


def kill_tree(p: subprocess.Popen) -> None:
    """End a child this process started and everything under it (flutter.bat -> dart -> flutter_tester)."""
    if p.poll() is None and os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True,
                       creationflags=0x08000000)
    elif p.poll() is None:
        try:
            os.killpg(p.pid, 9)
        except OSError:
            pass
    try:
        p.kill()
    except OSError:
        pass
    p.wait()


def _spawn(cmd, timeout: float | None = None, **kw) -> int:
    """Run cmd to the end; on timeout or interrupt end its whole tree and re-raise (TimeoutExpired as
    subprocess.call does). The kill-on-close job also ends children left behind after a normal exit."""
    if os.name != "nt":
        kw.setdefault("start_new_session", True)
    p = subprocess.Popen(cmd, **kw)
    job = _tree_job(p.pid)
    try:
        return p.wait(timeout)
    except BaseException:
        kill_tree(p)
        raise
    finally:
        if job:
            job[0].CloseHandle(job[1])


def run(cmd, timeout: float | None = None, wait_s: float = 3000.0, **kw) -> int:
    """Heavy-lock a command and run it (cwd / env / stdout ... as for subprocess.call). Raises Busy when the
    slot stays taken for wait_s (nothing started), subprocess.TimeoutExpired after ending the tree."""
    require(wait_s)
    return _spawn(cmd, timeout, **kw)


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0] != "run":
        print(__doc__)
        return 2
    cmd = argv[1:]
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    import qwen_slot
    if qwen_slot.is_qwen_command(cmd):
        qwen_slot.slot()    # card #1071: waiting on Qwen's GPU is not heavy CPU / memory work; don't block qc / flutter test
    else:
        try:
            require()
        except Busy as e:   # card #1615: never start a heavy job without the slot
            print(e, file=sys.stderr)
            return BUSY_EXIT
    try:
        return _spawn(cmd, shell=(os.name == "nt"))
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
