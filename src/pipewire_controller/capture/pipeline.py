"""Turn captured float32 blocks into meter, stereo, and LUFS updates."""

from __future__ import annotations

import threading
from typing import Any

import numpy as np

from ..metering import ChannelMeter, LUFSMeter, StereoAnalyzer, mean_square_k_weighted
from .plan import Direction, StreamSpec

CAPTURE_RATE = 48000
SILENCE_BLOCKS = 50  # consecutive silent blocks before meters are forced to zero
SILENCE_THRESHOLD = 1e-6
_LUFS_BLOCK_SIZE = int(0.4 * CAPTURE_RATE)


class MeterPipeline:
    def __init__(self, stereo_analyzer: StereoAnalyzer | None = None) -> None:
        self.lock = threading.Lock()
        self.stereo_analyzer = stereo_analyzer if stereo_analyzer is not None else StereoAnalyzer()
        self.input_meters: list[ChannelMeter] = []
        self.output_meters: list[ChannelMeter] = []
        self.lufs_meters: list[LUFSMeter] = []  # one per output channel
        self.lufs_buffer: dict[int, list[float]] = {}
        # Flat output-meter indices for the master L/R selection; -1 = not selected.
        self.stereo_l_idx = -1
        self.stereo_r_idx = -1
        # Stereo and LUFS analysis are only shown by the master meter.
        self.analyze_master = True
        self._silent: dict[tuple[Direction, int], int] = {}

    def set_meters(self, direction: Direction, meters: list[ChannelMeter]) -> None:
        with self.lock:
            if direction == "in":
                self.input_meters = meters
            else:
                self.output_meters = meters
                self.lufs_meters = [LUFSMeter(sample_rate=CAPTURE_RATE) for _ in meters]
                self.lufs_buffer = {i: [] for i in range(len(meters))}

    def set_stereo_indices(self, left: int, right: int) -> None:
        self.stereo_l_idx = left
        self.stereo_r_idx = right

    def reset_slice(self, offset: int, channels: int, direction: Direction = "out") -> None:
        """Zero the meters of one stream's slice (and the stereo analyzer for outputs)."""
        with self.lock:
            meters = self.input_meters if direction == "in" else self.output_meters
            for meter in meters[offset : offset + channels]:
                meter.peak_linear = 0.0
                meter.rms_linear = 0.0
        if direction == "out":
            self.stereo_analyzer.reset()

    def process(self, spec: StreamSpec, samples: Any) -> None:
        key = (spec.direction, spec.node_id)
        offset, channels = spec.meter_offset, spec.channels
        if np.max(np.abs(samples)) < SILENCE_THRESHOLD:
            count = self._silent.get(key, 0) + 1
            if count >= SILENCE_BLOCKS:
                self.reset_slice(offset, channels, spec.direction)
                count = 0
            self._silent[key] = count
            return
        self._silent[key] = 0

        with self.lock:
            meters = self.input_meters if spec.direction == "in" else self.output_meters
            for i, meter in enumerate(meters[offset : offset + channels]):
                meter.process_block(samples[:, i])

        if spec.direction != "out" or not self.analyze_master:
            return

        l_col = self.stereo_l_idx - offset
        r_col = self.stereo_r_idx - offset
        if (
            self.stereo_l_idx >= 0
            and self.stereo_r_idx >= 0
            and 0 <= l_col < channels
            and 0 <= r_col < channels
        ):
            self.stereo_analyzer.process_block(samples[:, l_col], samples[:, r_col])

        with self.lock:
            for i in range(channels):
                idx = offset + i
                buf = self.lufs_buffer.get(idx)
                if buf is None:
                    continue
                buf.extend(samples[:, i].tolist())
                while len(buf) >= _LUFS_BLOCK_SIZE:
                    block = np.array(buf[:_LUFS_BLOCK_SIZE], dtype=np.float32)
                    del buf[:_LUFS_BLOCK_SIZE]
                    if idx < len(self.lufs_meters):
                        ms = mean_square_k_weighted(block, CAPTURE_RATE)
                        self.lufs_meters[idx].process_block(ms)
