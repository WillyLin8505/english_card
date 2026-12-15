"""GPU evidence must distinguish processes without inflating engine load."""
import sys
from pathlib import Path
from types import SimpleNamespace

import psutil

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import ai_watch as w


def process(born=100, denied=False):
    def cmdline():
        if denied:
            raise psutil.AccessDenied(12)
        return ["python.exe", "D:/work/render.py", "--token", "NEVER_LOG_THIS"]
    return SimpleNamespace(create_time=lambda: born, name=lambda: "python.exe", cmdline=cmdline)


def test_overlapping_engines_are_not_summed_and_arguments_are_private(monkeypatch):
    monkeypatch.setattr(w.psutil, "Process", lambda pid: process())
    result = w.format_gpu_users("pid_12_x_engtype_3d=70 pid_12_x_engtype_copy=60", 110)
    assert "peak-engine=70%/3d" in result
    assert "130%" not in result
    assert "pid12 born=100.000 script=render.py" in result
    assert "NEVER_LOG_THIS" not in result


def test_reused_pid_is_not_attributed_to_new_process(monkeypatch):
    monkeypatch.setattr(w.psutil, "Process", lambda pid: process(born=120))
    result = w.format_gpu_users("pid_12_x_engtype_3d=90", 110)
    assert result == "pid12 identity-unavailable peak-engine=90%/3d"


def test_exited_and_inaccessible_processes_keep_counter_evidence(monkeypatch):
    def gone(pid):
        raise psutil.NoSuchProcess(pid)
    monkeypatch.setattr(w.psutil, "Process", gone)
    assert "pid12 identity-unavailable" in w.format_gpu_users("pid_12_x=90", 110)
    monkeypatch.setattr(w.psutil, "Process", lambda pid: process(denied=True))
    assert "born=100.000" in w.format_gpu_users("pid_12_x=90", 110)


def test_malformed_counters_and_top_limit(monkeypatch):
    monkeypatch.setattr(w.psutil, "Process", lambda pid: process())
    assert w.format_gpu_users("junk pid_bad_x=99 pid_12_x=oops", 110) == "-"
    result = w.format_gpu_users("pid_12_x=20 pid_13_x=80", 110, top=1)
    assert "pid13" in result and "pid12" not in result
