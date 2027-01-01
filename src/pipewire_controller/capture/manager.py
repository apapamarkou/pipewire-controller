"""Owns the set of running capture streams and applies plan diffs."""

from __future__ import annotations

import dataclasses
import threading
from typing import Any

from ..log import get_logger
from .pipeline import MeterPipeline
from .plan import Direction, StreamSpec, plan_streams, specs_from_graph
from .stream import CaptureStream, Launcher, launch_pw_record

log = get_logger("capture.manager")

_Key = tuple[Direction, int]


class CaptureManager:
    def __init__(self, pipeline: MeterPipeline, launcher: Launcher = launch_pw_record) -> None:
        self._pipeline = pipeline
        self._launcher = launcher
        self._lock = threading.Lock()
        self._streams: dict[_Key, CaptureStream] = {}
        self._specs: dict[_Key, StreamSpec] = {}  # current spec incl. live offset
        self._closed = False
        self.disabled = False

    def apply(
        self, graph: Any, directions: frozenset[Direction] = frozenset({"in", "out"})
    ) -> None:
        """Run streams for ``graph`` in ``directions`` only; stop all others."""
        with self._lock:
            if self.disabled or self._closed:
                return
            wanted = [s for s in specs_from_graph(graph) if s.direction in directions]
            running = dict(enumerate(self._specs.values()))
            plan = plan_streams(running, wanted)

            for spec in plan.stop_specs:
                self._stop_key((spec.direction, spec.node_id))
            for key, offset in plan.reoffset_specs.items():
                stream = self._streams.get(key)
                if stream is not None:
                    stream.set_offset(offset)
                    self._specs[key] = dataclasses.replace(self._specs[key], meter_offset=offset)
            for spec in plan.start:
                stream = CaptureStream(spec, self._pipeline.process, self._launcher)
                if not stream.start():
                    # CaptureStream.start() returns False when pw-record is missing.
                    log.warning("pw-record not found; meters disabled")
                    self.disabled = True
                    self._pipeline.reset_slice(spec.meter_offset, spec.channels, spec.direction)
                    return
                self._streams[(spec.direction, spec.node_id)] = stream
                self._specs[(spec.direction, spec.node_id)] = spec

    def shutdown(self) -> None:
        with self._lock:
            self._closed = True
            for key in list(self._streams):
                self._stop_key(key)

    def _stop_key(self, key: _Key) -> None:
        stream = self._streams.pop(key, None)
        if stream is None:
            return
        stream.stop()
        spec = self._specs.pop(key)
        self._pipeline.reset_slice(spec.meter_offset, spec.channels, spec.direction)
