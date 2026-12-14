"""One pw-record process plus its reader thread."""

from __future__ import annotations

import dataclasses
import json
import subprocess
import threading
from collections.abc import Callable
from typing import Any

import numpy as np

from ..log import get_logger
from .plan import StreamSpec

log = get_logger("capture.stream")

CAPTURE_RATE = 48000
_SAMPLE_BYTES = 4  # f32

OnBlock = Callable[[StreamSpec, Any], None]
Launcher = Callable[[StreamSpec], "subprocess.Popen[bytes]"]


def launch_pw_record(spec: StreamSpec) -> subprocess.Popen[bytes]:
    """Start pw-record for a spec. Raises FileNotFoundError if it is missing."""
    name = f"pipewire-controller-{spec.direction}-{spec.node_id}"
    props = {"node.name": name, "media.name": name, "node.passive": "true"}
    if spec.direction == "out":
        props.update({"stream.capture.sink": "true", "node.dont-reconnect": "true"})
    return subprocess.Popen(
        [
            "pw-record",
            "--target",
            spec.target,
            "--channels",
            str(spec.channels),
            "--rate",
            str(CAPTURE_RATE),
            "--format",
            "f32",
            "--container",
            "raw",
            "--latency",
            "512",
            "-P",
            json.dumps(props),
            "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )


class CaptureStream:
    def __init__(
        self,
        spec: StreamSpec,
        on_block: OnBlock,
        launcher: Launcher = launch_pw_record,
        block_frames: int = 512,
    ) -> None:
        self.spec = spec
        self._on_block = on_block
        self._launcher = launcher
        self._block_frames = block_frames
        self._offset = spec.meter_offset
        self._lock = threading.Lock()
        self._proc: subprocess.Popen[bytes] | None = None
        self._thread: threading.Thread | None = None
        self._running = False
        self._stopping = False

    @property
    def running(self) -> bool:
        return self._running

    def set_offset(self, offset: int) -> None:
        with self._lock:
            self._offset = offset

    def start(self) -> bool:
        try:
            proc = self._launcher(self.spec)
        except FileNotFoundError:
            log.warning("pw-record not found — meters disabled")
            return False
        self._proc = proc
        self._stopping = False
        self._running = True
        self._thread = threading.Thread(target=self._read_loop, args=(proc,), daemon=True)
        self._thread.start()
        return True

    def stop(self, timeout: float = 2.0) -> None:
        self._stopping = True
        proc = self._proc
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=timeout)
                    except subprocess.TimeoutExpired:
                        log.warning("pw-record did not exit in %.1fs; killing", timeout)
                        proc.kill()
                        proc.wait()
            except Exception:
                log.exception("Failed to stop pw-record for node %s", self.spec.node_id)
        thread = self._thread
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=timeout)
        self._running = False

    def _read_loop(self, proc: subprocess.Popen[bytes]) -> None:
        channels = self.spec.channels
        frame_bytes = channels * _SAMPLE_BYTES
        block_bytes = self._block_frames * frame_bytes
        stdout = proc.stdout
        try:
            while stdout is not None:
                data = stdout.read(block_bytes)
                if not data:
                    break
                usable = len(data) - len(data) % frame_bytes
                if usable == 0:
                    continue
                samples = np.frombuffer(data[:usable], dtype=np.float32).reshape(-1, channels)
                with self._lock:
                    snapshot = dataclasses.replace(self.spec, meter_offset=self._offset)
                self._on_block(snapshot, samples)
        except Exception:
            if not self._stopping:
                log.exception("Capture reader failed for node %s", self.spec.node_id)
        finally:
            self._running = False
            if not self._stopping:
                code: int | None
                try:
                    code = proc.wait(timeout=0.5)
                except Exception:
                    log.debug("wait() failed for node %s", self.spec.node_id, exc_info=True)
                    code = proc.poll()
                log.warning(
                    "pw-record for node %s exited unexpectedly (code %s)",
                    self.spec.node_id,
                    code,
                )
