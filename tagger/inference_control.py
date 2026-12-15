"""Admission control shared by every model call in one tagger process."""
import contextlib
import json
import threading
import time
from pathlib import Path


class PrioritySlots:
    def __init__(self, capacity):
        self.capacity = max(1, capacity)
        self.background_limit = max(1, self.capacity - 1)
        self.active = self.background_active = self.interactive_waiting = 0
        self.interactive_active = 0
        self.condition = threading.Condition()
        self.local = threading.local()

    @contextlib.contextmanager
    def request(self, background=False):
        previous = getattr(self.local, "background", False)
        self.local.background = background
        try:
            yield
        finally:
            self.local.background = previous

    @contextlib.contextmanager
    def slot(self):
        background = getattr(self.local, "background", False)
        with self.condition:
            if not background:
                self.interactive_waiting += 1
            try:
                # Batch (background) work starts nothing new while a learner's photo
                # is queued or running (owner 11/25: 照片找單字太慢). In-flight calls finish.
                self.condition.wait_for(lambda: self.active < self.capacity and (
                    not background or (self.background_active < self.background_limit
                                       and self.interactive_waiting == 0
                                       and self.interactive_active == 0)))
                self.active += 1
                self.background_active += int(background)
                self.interactive_active += int(not background)
            finally:
                if not background:
                    self.interactive_waiting -= 1
                self.condition.notify_all()
        try:
            yield
        finally:
            with self.condition:
                self.active -= 1
                self.background_active -= int(background)
                self.interactive_active -= int(not background)
                self.condition.notify_all()


_FOREGROUND_FILE = Path(__file__).resolve().parents[1] / "lexicon" / "state" / "gpu_foreground.json"
# Card #1684 / issue #1976: lexicon/tools/model_gate.py (other processes) keeps its rest time here.
# The tagger shares it so the two background streams cannot fill each other's rest.
SHARED_REST_FILE = Path(__file__).resolve().parents[1] / "lexicon" / "state" / "model_gate.json"


def _read_shared_rest(path):
    try:
        return float(json.loads(path.read_text(encoding="utf-8"))["quiet_until"])
    except (OSError, ValueError, KeyError, TypeError):
        return 0.0


def _write_shared_rest(path, until):
    # Keeps the later end time: model_gate may have written a longer rest meanwhile.
    try:
        until = max(until, _read_shared_rest(path))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"quiet_until": until}), encoding="utf-8")
    except OSError:
        pass


class GpuDuty:
    """Keeps the GPU idle part of the time (owner 11/06: 「GPU 已經百分百快爆了」).

    Any model call keeps the GPU at ~92-100 %. After a call that ran T seconds, no
    background call starts for T * (1 - duty) / duty seconds, so under steady
    import load the GPU is busy about ``duty`` of the time. Interactive calls (a
    learner's photo) never wait but still count. Cooperative: nothing is suspended
    (suspending llama-server preceded three VIDEO_TDR_FAILURE crashes)."""

    def __init__(self, duty, clock=time.monotonic, sleep=time.sleep, shared_rest=None, wall=time.time):
        self.duty = min(1.0, max(0.05, float(duty)))
        self.clock, self.sleep = clock, sleep
        self.quiet_until = 0.0
        # Wall-clock rest end shared with model_gate (other processes). None = not shared.
        self.shared_rest, self.wall = shared_rest, wall
        self.lock = threading.Lock()
        self.background_lock = threading.Lock()
        # 問題回報 #1842: while a learner's photo is being tagged, background
        # calls do not start (calls already running finish); at most
        # FOREGROUND_HOLD_S so imports never stall for good.
        self.foreground = 0
        self.foreground_hold_s = 120.0
        self.foreground_file = _FOREGROUND_FILE

    def _mark_foreground(self):
        # Card #1465: tools/model_gate.py (other processes) waits while this file is fresh.
        # Written at each photo call start/end; a long call is covered by its 30 s freshness window.
        try:
            if self.foreground_file is None:
                return
            if self.foreground > 0:
                self.foreground_file.write_text('{"at": %f}' % time.time())
            else:
                self.foreground_file.unlink(missing_ok=True)
        except OSError:
            pass

    def wait_s(self):
        with self.lock:
            local = max(0.0, self.quiet_until - self.clock())
        if self.shared_rest is None:
            return local
        return max(local, _read_shared_rest(self.shared_rest) - self.wall())

    @contextlib.contextmanager
    def run(self, wait=True):
        # Card #1463: reserve the background lane through both inference and
        # cooldown accounting. Otherwise concurrent callers all observe an
        # expired quiet_until and keep the GPU busy while others should rest.
        # Interactive photos bypass this lane; never suspend the model process.
        lane = self.background_lock if wait and self.duty < 1 else contextlib.nullcontext()
        with lane, self._run(wait):
            yield

    @contextlib.contextmanager
    def _run(self, wait):
        if wait:
            held_since = self.clock()
            while self.foreground > 0 and self.clock() - held_since < self.foreground_hold_s:
                self.sleep(0.5)
        while wait and self.duty < 1:
            delay = self.wait_s()
            if delay <= 0:
                break
            self.sleep(min(delay, 1.0))
        if not wait:
            with self.lock:
                self.foreground += 1
            self._mark_foreground()
        started = self.clock()
        try:
            yield
        finally:
            if not wait:
                with self.lock:
                    self.foreground -= 1
                self._mark_foreground()
            if self.duty < 1:
                ran = self.clock() - started
                rest = ran * (1 - self.duty) / self.duty
                with self.lock:
                    self.quiet_until = max(self.quiet_until, self.clock() + rest)
                if self.shared_rest is not None:
                    _write_shared_rest(self.shared_rest, self.wall() + rest)


def is_background(path, headers):
    # Existing workers already send image:<id>, including their /score rounds.
    # Explicit priority also covers standalone import tools. Unmarked App
    # camera calls remain interactive without requiring an App upgrade.
    return (path == "/translate"
            or headers.get("X-Inference-Priority", "").lower() == "background"
            or headers.get("X-Activity-Ref", "").startswith("image:"))


# Board pause for the local model (name "Qwen"). Written by the lexicon
# backend when the owner presses pause on the schedule board.
_PAUSED_FILE = Path(__file__).resolve().parents[1] / "lexicon" / "state" / "paused_agents.json"
_PAUSED_CACHE = {"at": 0.0, "paused": False}


def is_qwen_paused(max_age: float = 3.0) -> bool:
    """True when the owner paused Qwen on the board. Cached a few seconds."""
    now = time.monotonic()
    if now - _PAUSED_CACHE["at"] < max_age:
        return _PAUSED_CACHE["paused"]
    try:
        data = json.loads(_PAUSED_FILE.read_text(encoding="utf-8"))
        paused = isinstance(data, dict) and "Qwen" in data
    except (OSError, ValueError):
        paused = False
    _PAUSED_CACHE["at"] = now
    _PAUSED_CACHE["paused"] = paused
    return paused
