#!/usr/bin/env python3
"""Benchmark capture block processing: reworked pipeline vs the old controller loop.

Feeds synthetic interleaved float32 data through a fake pw-record pipe and reports
process CPU time per block (time.process_time) for 8 and 16 channels.

Usage: python scripts/bench_capture.py [--blocks N] [--repeat R]
"""

from __future__ import annotations

import argparse
import io
import logging
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from pipewire_controller.capture.pipeline import MeterPipeline  # noqa: E402
from pipewire_controller.capture.plan import StreamSpec  # noqa: E402
from pipewire_controller.capture.stream import CaptureStream  # noqa: E402
from pipewire_controller.metering import (  # noqa: E402
    ChannelMeter,
    LUFSMeter,
    StereoAnalyzer,
    mean_square_k_weighted,
)

RATE = 48000
FRAMES = 512
LUFS_BLOCK = int(0.4 * RATE)


class FakeProc:
    """Minimal Popen stand-in whose stdout is an in-memory byte stream."""

    def __init__(self, data: bytes) -> None:
        self.stdout = io.BytesIO(data)

    def poll(self) -> int | None:
        return None if self.stdout.tell() < len(self.stdout.getbuffer()) else 0

    def wait(self, timeout: float | None = None) -> int:
        return 0

    def terminate(self) -> None:
        pass

    def kill(self) -> None:
        pass


def make_pipe_data(channels: int, blocks: int) -> bytes:
    rng = np.random.default_rng(0)
    t = np.arange(FRAMES * blocks) / RATE
    tone = 0.1 * np.sin(2 * np.pi * 440 * t)[:, None]
    noise = 0.01 * rng.standard_normal((FRAMES * blocks, channels))
    return (tone + noise).astype(np.float32).tobytes()


def bench_new(channels: int, data: bytes) -> float:
    pipeline = MeterPipeline()
    pipeline.set_meters("out", [ChannelMeter() for _ in range(channels)])
    pipeline.set_stereo_indices(0, 1)

    def on_block(spec: StreamSpec, samples: np.ndarray) -> None:
        pipeline.process(spec, samples)

    spec = StreamSpec(direction="out", node_id=1, channels=channels, target="1", meter_offset=0)
    stream = CaptureStream(spec, on_block, launcher=lambda _s: FakeProc(data), block_frames=FRAMES)
    start = time.process_time()
    stream.start()
    thread = stream._thread
    assert thread is not None
    thread.join()
    elapsed = time.process_time() - start
    return elapsed


class OldLoop:
    """Per-block processing as in the pre-rework controller._capture_loop_channels."""

    def __init__(self, channels: int) -> None:
        self.capture_lock = threading.Lock()
        self.output_meters = [ChannelMeter() for _ in range(channels)]
        self.input_meters: list[ChannelMeter] = []
        self.lufs_meters = [LUFSMeter(sample_rate=RATE) for _ in range(channels)]
        self.lufs_buffer: dict[int, list[float]] = {i: [] for i in range(channels)}
        self.stereo_analyzer = StereoAnalyzer()
        self.stereo_l_idx = 0
        self.stereo_r_idx = 1

    def run(self, proc: FakeProc, ch_count: int, meter_offset: int, direction: str) -> None:
        bytes_per_frame = ch_count * 4
        chunk = bytes_per_frame * FRAMES
        silent_count = 0

        def meters() -> list[ChannelMeter]:
            lst = self.input_meters if direction == "in" else self.output_meters
            with self.capture_lock:
                return lst[meter_offset : meter_offset + ch_count]

        while proc.poll() is None:
            data = proc.stdout.read(chunk)
            if not data:
                break
            n_frames = len(data) // bytes_per_frame
            if n_frames == 0:
                continue
            samples = np.frombuffer(data[: n_frames * bytes_per_frame], dtype=np.float32)
            samples = samples.reshape(-1, ch_count)
            if np.max(np.abs(samples)) < 1e-6:
                silent_count += 1
                continue
            silent_count = 0
            for i, meter in enumerate(meters()):
                meter.process_block(samples[:, i])
            if direction == "out":
                l_col = self.stereo_l_idx - meter_offset
                r_col = self.stereo_r_idx - meter_offset
                if 0 <= l_col < ch_count and 0 <= r_col < ch_count:
                    self.stereo_analyzer.process_block(samples[:, l_col], samples[:, r_col])
                with self.capture_lock:
                    for i in range(ch_count):
                        idx = meter_offset + i
                        if idx not in self.lufs_buffer:
                            continue
                        self.lufs_buffer[idx].extend(samples[:, i].tolist())
                        while len(self.lufs_buffer[idx]) >= LUFS_BLOCK:
                            block = np.array(self.lufs_buffer[idx][:LUFS_BLOCK], dtype=np.float32)
                            self.lufs_buffer[idx] = self.lufs_buffer[idx][LUFS_BLOCK:]
                            ms = mean_square_k_weighted(block, RATE)
                            self.lufs_meters[idx].process_block(ms)


def bench_old(channels: int, data: bytes) -> float:
    loop = OldLoop(channels)
    start = time.process_time()
    loop.run(FakeProc(data), channels, 0, "out")
    return time.process_time() - start


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--blocks", type=int, default=400, help="blocks per run (default 400)")
    parser.add_argument("--repeat", type=int, default=3, help="runs per case (default 3)")
    args = parser.parse_args()
    logging.disable(logging.WARNING)  # fake pipe EOF logs an 'unexpected exit'

    print(f"{args.blocks} blocks x {FRAMES} frames @ {RATE} Hz, best of {args.repeat}")
    print(f"{'channels':>8} {'old us/block':>14} {'new us/block':>14} {'ratio new/old':>14}")
    for channels in (8, 16):
        data = make_pipe_data(channels, args.blocks)
        old = min(bench_old(channels, data) for _ in range(args.repeat))
        new = min(bench_new(channels, data) for _ in range(args.repeat))
        old_us = old / args.blocks * 1e6
        new_us = new / args.blocks * 1e6
        print(f"{channels:>8} {old_us:>14.1f} {new_us:>14.1f} {new_us / old_us:>14.2f}")


if __name__ == "__main__":
    main()
