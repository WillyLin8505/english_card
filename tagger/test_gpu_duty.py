"""GpuDuty: background model calls leave the GPU idle part of the time (owner 11/06)."""
import unittest
import threading

from inference_control import GpuDuty


class FakeClock:
    def __init__(self):
        self.t = 0.0
        self.slept = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s
        self.slept += s


class GpuDutyTest(unittest.TestCase):
    def make(self, duty):
        c = FakeClock()
        g = GpuDuty(duty, clock=c, sleep=c.sleep); g.foreground_file = None
        return g, c

    def call(self, g, c, seconds, wait=True):
        with g.run(wait=wait):
            c.t += seconds

    def test_back_to_back_background_calls_rest_between(self):
        g, c = self.make(0.6)
        for _ in range(10):
            self.call(g, c, 6.0)
        busy = 60.0
        self.assertAlmostEqual(busy / c.t, 0.6, delta=0.05)  # GPU busy ~60 % of the time

    def test_interactive_call_never_waits_but_counts(self):
        g, c = self.make(0.5)
        self.call(g, c, 4.0)
        self.call(g, c, 1.0, wait=False)
        self.assertEqual(c.slept, 0.0)
        self.assertGreater(g.wait_s(), 0.0)

    def test_duty_one_is_off(self):
        g, c = self.make(1)
        for _ in range(5):
            self.call(g, c, 3.0)
        self.assertEqual(c.slept, 0.0)


class ForegroundFlagTest(unittest.TestCase):
    def test_flag_written_during_photo_call_and_removed_after(self):
        import tempfile, pathlib
        c = FakeClock()
        g = GpuDuty(0.6, clock=c, sleep=c.sleep)
        g.foreground_file = pathlib.Path(tempfile.mkdtemp()) / "fg.json"
        with g.run(wait=False):
            self.assertTrue(g.foreground_file.exists())
        self.assertFalse(g.foreground_file.exists())


if __name__ == "__main__":
    unittest.main()


class ForegroundHoldTest(unittest.TestCase):
    """問題回報 #1842: a learner's photo keeps new background calls from starting."""

    def test_background_waits_while_a_photo_is_tagged(self):
        c = FakeClock()
        g = GpuDuty(1.0, clock=c, sleep=c.sleep); g.foreground_file = None
        g.foreground = 1          # a photo call is running
        g.foreground_hold_s = 3.0
        with g.run(wait=True):
            pass
        self.assertGreaterEqual(c.slept, 3.0)  # held, but never longer than the cap

    def test_foreground_counts_itself_and_never_waits(self):
        c = FakeClock()
        g = GpuDuty(1.0, clock=c, sleep=c.sleep); g.foreground_file = None
        g.foreground = 1
        with g.run(wait=False):
            self.assertEqual(g.foreground, 2)
        self.assertEqual(g.foreground, 1)
        self.assertEqual(c.slept, 0.0)


class ConcurrentDutyTest(unittest.TestCase):
    def test_background_waits_for_active_call_and_its_rest(self):
        c = FakeClock()
        g = GpuDuty(0.5, clock=c, sleep=c.sleep); g.foreground_file = None
        attempted = threading.Event()
        entered = threading.Event()
        starts = []

        def second():
            attempted.set()
            with g.run():
                starts.append(c.t)
                entered.set()

        with g.run():
            worker = threading.Thread(target=second)
            worker.start()
            self.assertTrue(attempted.wait(1))
            overlapped = entered.wait(0.05)
            # Interactive work must still bypass background pacing.
            with g.run(wait=False):
                c.t += 0.25
            c.t += 0.75
        worker.join(1)
        self.assertFalse(worker.is_alive())
        self.assertFalse(overlapped)
        self.assertGreaterEqual(starts[0], 2.0)

    def test_failed_background_call_releases_lane_and_accounts_rest(self):
        c = FakeClock()
        g = GpuDuty(0.5, clock=c, sleep=c.sleep); g.foreground_file = None
        with self.assertRaises(ValueError):
            with g.run():
                c.t += 1
                raise ValueError('model failed')
        with g.run():
            self.assertEqual(c.t, 2)

def _json_until(path):
    import json
    return json.loads(path.read_text(encoding="utf-8"))["quiet_until"]


class SharedRestTest(unittest.TestCase):
    """Card #1684 / issue #1976: model_gate's rest time (other processes) is shared with the tagger."""

    def setUp(self):
        import tempfile, pathlib
        self.path = pathlib.Path(tempfile.mkdtemp()) / "model_gate.json"
        self.wall = FakeClock()
        self.wall.t = 1000.0  # wall-clock seconds, shared between processes

    def make(self, duty=0.5):
        c = FakeClock()

        def sleep(s):  # one sleep moves both the local clock and the shared wall clock
            c.sleep(s)
            self.wall.t += s
        g = GpuDuty(duty, clock=c, sleep=sleep, shared_rest=self.path, wall=lambda: self.wall.t)
        g.foreground_file = None
        return g, c

    def test_tagger_rests_for_a_rest_written_by_model_gate(self):
        g, c = self.make()
        self.path.write_text('{"quiet_until": 1010.0}')  # model_gate just ran 5 s at duty 0.5
        self.assertAlmostEqual(g.wait_s(), 10.0)
        with g.run(wait=True):
            pass
        self.assertGreaterEqual(c.slept, 10.0)

    def test_model_gate_rest_is_not_shortened_by_a_tagger_call(self):
        g, c = self.make()
        self.path.write_text('{"quiet_until": 1100.0}')  # model_gate's longer rest
        with g.run(wait=False):  # interactive call: no wait, so the 2 s rest (ends 1002) is the only write
            c.t += 2.0
        self.assertAlmostEqual(_json_until(self.path), 1100.0)

    def test_tagger_writes_its_rest_for_model_gate(self):
        g, c = self.make()
        with g.run(wait=True):
            c.t += 6.0  # duty 0.5 -> 6 s rest
        self.assertAlmostEqual(_json_until(self.path), 1006.0)

    def test_no_shared_file_means_local_only(self):
        c = FakeClock()
        g = GpuDuty(0.5, clock=c, sleep=c.sleep)
        g.foreground_file = None
        self.assertEqual(g.wait_s(), 0.0)
