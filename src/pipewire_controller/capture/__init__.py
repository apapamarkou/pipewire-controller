"""Audio capture planning and lifecycle."""

from __future__ import annotations

from typing import Any

from .plan import StreamPlan, StreamSpec, plan_streams, specs_from_graph

__all__ = [
    "CaptureManager",
    "StreamPlan",
    "StreamSpec",
    "plan_streams",
    "specs_from_graph",
]


def __getattr__(name: str) -> Any:
    if name == "CaptureManager":
        from .manager import CaptureManager

        return CaptureManager
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
