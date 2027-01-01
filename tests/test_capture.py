"""Unit tests for the capture package (plan, stream, manager, pipeline)."""

from __future__ import annotations

import io
import logging
import subprocess
import threading
from types import SimpleNamespace

import numpy as np
import pytest

from pipewire_controller.capture.manager import CaptureManager
from pipewire_controller.capture.pipeline import SILENCE_BLOCKS, MeterPipeline
from pipewire_controller.capture.plan import StreamSpec, plan_streams
from pipewire_controller.capture.stream import CaptureStream
from pipewire_controller.metering import ChannelMeter


def spec(node_id, direction="out", channels=2, target=None, offset=0):
    return StreamSpec(node_id, direction, channels, target or str(node_id), offset)


def run(running, wanted):
    return plan_streams(dict(enumerate(running)), wanted)


# --- plan_streams ---------------------------------------------------------


def test_plan_added():
    plan = run([], [spec(1)])
    assert plan.start == [spec(1)] and not plan.stop and not plan.reoffset


def test_plan_removed():
    plan = run([spec(1)], [])
    assert plan.stop == [1] and not plan.start


def test_plan_unchanged():
    plan = run([spec(1)], [spec(1)])
    assert not plan.start and not plan.stop and not plan.reoffset


@pytest.mark.parametrize(
    "new",
    [spec(1, channels=4), spec(1, target="99")],
    ids=["channel-change", "target-change"],
)
def test_plan_restart_on_change(new):
    plan = run([spec(1)], [new])
    assert plan.stop == [1] and plan.start == [new]


def test_plan_reorder_only_reoffsets():
    old = [spec(1, offset=0), spec(2, offset=2)]
    new = [spec(2, offset=0), spec(1, offset=2)]
    plan = run(old, new)
    assert not plan.start and not plan.stop
    assert plan.reoffset == {2: 0, 1: 2}


def test_plan_direction_separation():
    plan = run([spec(1, "out")], [spec(1, "in")])
    assert plan.stop == [1] and plan.start == [spec(1, "in")]
    assert plan.stop_specs == [spec(1, "out")]


# --- fakes ----------------------------------------------------------------


class FakeProc:
    def __init__(self, data=b"", ignore_terminate=False, returncode=None, block=None):
        self.stdout = io.BytesIO(data)
        self._block = block
        if block is not None:
            self.stdout = BlockingReader(block)
        self.ignore_terminate = ignore_terminate
        self.returncode = returncode
        self.terminated = False
        self.killed = False

    def poll(self):
        return self.returncode

    def terminate(self):
        self.terminated = True
        if not self.ignore_terminate:
            self._exit(-15)

    def kill(self):
        self.killed = True
        self._exit(-9)

    def _exit(self, code):
        self.returncode = code
        if self._block is not None:
            self._block.set()

    def wait(self, timeout=None):
        if self.returncode is None:
            raise subprocess.TimeoutExpired("pw-record", timeout)
        return self.returncode


class BlockingReader:
    def __init__(self, event):
        self._event = event

    def read(self, n):
        self._event.wait(5)
        return b""


def wait_until(pred, timeout=3.0):
    done = threading.Event()
    for _ in range(int(timeout / 0.01)):
        if pred():
            return True
        done.wait(0.01)
    return pred()


# --- CaptureStream --------------------------------------------------------


def test_stream_emits_whole_frame_blocks_and_drops_partial():
    s = spec(1, channels=2)
    # 3 frames of stereo plus 3 stray bytes
    data = np.arange(6, dtype=np.float32).tobytes() + b"\x00\x01\x02"
    blocks = []
    stream = CaptureStream(s, lambda sp, x: blocks.append(x.copy()), lambda _: FakeProc(data))
    assert stream.start()
    assert wait_until(lambda: not stream.running)
    stream.stop()
    assert len(blocks) == 1 and blocks[0].shape == (3, 2)
    assert blocks[0][2, 1] == 5.0


def test_stream_early_exit_logs_return_code(caplog):
    caplog.set_level(logging.WARNING, logger="pipewire_controller")
    stream = CaptureStream(spec(7), lambda *_: None, lambda _: FakeProc(b"", returncode=3))
    stream.start()
    assert wait_until(lambda: any("exited unexpectedly" in r.message for r in caplog.records))
    assert any("code 3" in r.message for r in caplog.records)
    assert not stream.running


def test_stream_kills_after_terminate_timeout():
    event = threading.Event()
    proc = FakeProc(ignore_terminate=True, block=event)
    stream = CaptureStream(spec(1), lambda *_: None, lambda _: proc)
    stream.start()
    stream.stop(timeout=0.05)
    assert proc.terminated and proc.killed
    assert not stream.running


def test_stream_set_offset_applies_to_later_blocks():
    s = spec(1, channels=1, offset=0)
    seen = []
    gate = threading.Event()

    class GatedReader:
        def __init__(self):
            self.calls = 0

        def read(self, n):
            self.calls += 1
            if self.calls == 1:
                return np.zeros(4, dtype=np.float32).tobytes()
            gate.wait(5)
            return np.zeros(4, dtype=np.float32).tobytes() if self.calls == 2 else b""

    proc = FakeProc()
    proc.stdout = GatedReader()
    stream = CaptureStream(s, lambda sp, x: seen.append(sp.meter_offset), lambda _: proc)
    stream.start()
    assert wait_until(lambda: seen == [0])
    stream.set_offset(5)
    gate.set()
    assert wait_until(lambda: seen == [0, 5])
    stream.stop()


def test_stream_start_returns_false_when_binary_missing():
    def launcher(_):
        raise FileNotFoundError

    assert CaptureStream(spec(1), lambda *_: None, launcher).start() is False


# --- CaptureManager -------------------------------------------------------


def node(node_id, channels=2, serial=None):
    props = {"object.serial": serial} if serial else {}
    return SimpleNamespace(
        id=node_id,
        channel_positions=["L", "R", "C", "LFE"][:channels],
        channel_count=channels,
        props=props,
    )


def graph(sinks=(), sources=()):
    return SimpleNamespace(sinks=list(sinks), sources=list(sources))


class Recorder:
    def __init__(self):
        self.procs = []
        self.specs = []

    def __call__(self, s):
        self.specs.append(s)
        proc = FakeProc(block=threading.Event())
        self.procs.append(proc)
        return proc


def make_manager(rec=None):
    pipeline = MeterPipeline()
    pipeline.set_meters("out", [ChannelMeter() for _ in range(8)])
    pipeline.set_meters("in", [ChannelMeter() for _ in range(8)])
    rec = rec or Recorder()
    return CaptureManager(pipeline, rec), rec, pipeline


def test_manager_one_stream_per_node():
    mgr, rec, _ = make_manager()
    mgr.apply(graph(sinks=[node(1), node(2)], sources=[node(3)]))
    assert len(rec.specs) == 3
    assert {(s.direction, s.node_id) for s in rec.specs} == {("out", 1), ("out", 2), ("in", 3)}
    mgr.shutdown()


def test_manager_kept_streams_not_restarted_and_removed_stop():
    mgr, rec, _ = make_manager()
    mgr.apply(graph(sinks=[node(1), node(2)]))
    mgr.apply(graph(sinks=[node(1)]))
    assert len(rec.specs) == 2  # node 1 not relaunched
    assert not rec.procs[0].terminated
    assert rec.procs[1].terminated
    mgr.shutdown()


def test_manager_reorder_does_not_restart():
    mgr, rec, _ = make_manager()
    mgr.apply(graph(sinks=[node(1), node(2)]))
    mgr.apply(graph(sinks=[node(2), node(1)]))
    assert len(rec.specs) == 2
    assert not any(p.terminated for p in rec.procs)
    mgr.shutdown()


def test_manager_shutdown_idempotent_and_blocks_apply():
    mgr, rec, _ = make_manager()
    mgr.apply(graph(sinks=[node(1)]))
    mgr.shutdown()
    mgr.shutdown()
    assert rec.procs[0].terminated
    mgr.apply(graph(sinks=[node(5)]))
    assert len(rec.specs) == 1


def test_manager_missing_pw_record_warns_once(caplog):
    def launcher(_):
        raise FileNotFoundError

    caplog.set_level(logging.WARNING, logger="pipewire_controller.capture.manager")
    mgr = CaptureManager(MeterPipeline(), launcher)
    mgr.apply(graph(sinks=[node(1)]))
    mgr.apply(graph(sinks=[node(1), node(2)]))
    warnings = [r for r in caplog.records if r.name.endswith("capture.manager")]
    assert len(warnings) == 1
    assert mgr.disabled


# --- MeterPipeline --------------------------------------------------------


def loud(channels=2):
    return np.full((64, channels), 0.5, dtype=np.float32)


def silent(channels=2):
    return np.zeros((64, channels), dtype=np.float32)


def test_pipeline_silence_resets_after_50_blocks():
    p = MeterPipeline()
    p.set_meters("out", [ChannelMeter(), ChannelMeter()])
    s = spec(1)
    p.process(s, loud())
    assert p.output_meters[0].peak_linear > 0
    for _ in range(SILENCE_BLOCKS - 1):
        p.process(s, silent())
    assert p.output_meters[0].peak_linear > 0
    p.process(s, silent())
    assert p.output_meters[0].peak_linear == 0.0
    assert p.output_meters[1].rms_linear == 0.0


def test_pipeline_reset_slice_zeroes_only_slice():
    p = MeterPipeline()
    p.set_meters("out", [ChannelMeter() for _ in range(4)])
    p.process(spec(1, offset=0), loud())
    p.process(spec(2, offset=2), loud())
    p.reset_slice(0, 2, "out")
    assert p.output_meters[0].peak_linear == 0.0
    assert p.output_meters[1].peak_linear == 0.0
    assert p.output_meters[2].peak_linear > 0


def test_manager_stop_zeroes_slice():
    mgr, rec, pipeline = make_manager()
    mgr.apply(graph(sinks=[node(1)]))
    pipeline.process(rec.specs[0], loud())
    assert pipeline.output_meters[0].peak_linear > 0
    mgr.apply(graph())
    assert pipeline.output_meters[0].peak_linear == 0.0
    mgr.shutdown()


def test_manager_stops_unwanted_directions():
    mgr, rec, _ = make_manager()
    g = graph(sinks=[node(1)], sources=[node(2)])
    mgr.apply(g, frozenset())
    assert rec.specs == []
    mgr.apply(g)
    mgr.apply(g, frozenset({"out"}))
    stopped = {s.direction for s, p in zip(rec.specs, rec.procs) if p.terminated}
    assert stopped == {"in"}
    mgr.shutdown()
