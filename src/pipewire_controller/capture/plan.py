"""Pure planning of pw-record streams: which to start, stop, or re-offset."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Direction = Literal["in", "out"]


@dataclass(frozen=True)
class StreamSpec:
    node_id: int
    direction: Direction
    channels: int
    target: str  # node id or object.serial
    meter_offset: int  # start index in the flat meter list


@dataclass(frozen=True)
class StreamPlan:
    start: list[StreamSpec] = field(default_factory=list)
    stop: list[int] = field(default_factory=list)  # node ids
    reoffset: dict[int, int] = field(default_factory=dict)  # node_id -> new meter_offset
    # Direction-aware equivalents of ``stop``/``reoffset`` (node ids alone can collide).
    stop_specs: list[StreamSpec] = field(default_factory=list)
    reoffset_specs: dict[tuple[Direction, int], int] = field(default_factory=dict)


def node_channel_names(node: Any) -> list[str]:
    """Channel labels for a node; their count is the stream's channel count."""
    positions = list(node.channel_positions or [])
    if positions:
        return positions
    count = node.channel_count or 2
    return [("L", "R")[i] if i < 2 else str(i + 1) for i in range(count)]


def specs_from_graph(graph: Any) -> list[StreamSpec]:
    """Build one spec per sink and per source, with per-direction meter offsets."""
    specs: list[StreamSpec] = []
    groups: list[tuple[Direction, Any]] = [("out", graph.sinks), ("in", graph.sources)]
    for direction, nodes in groups:
        offset = 0
        for node in nodes:
            channels = len(node_channel_names(node))
            if direction == "in":
                target = str(node.props.get("object.serial") or node.id)
            else:
                target = str(node.id)
            specs.append(StreamSpec(node.id, direction, channels, target, offset))
            offset += channels
    return specs


def plan_streams(running: dict[int, StreamSpec], wanted: list[StreamSpec]) -> StreamPlan:
    """Diff running streams against wanted ones.

    Keyed by (direction, node id). A stream whose channels or target changed is
    stopped and started again; one whose only change is meter_offset is re-offset.
    """
    running_by_key = {(s.direction, s.node_id): s for s in running.values()}
    wanted_by_key = {(s.direction, s.node_id): s for s in wanted}

    plan = StreamPlan()
    for key, old in running_by_key.items():
        kept = wanted_by_key.get(key)
        if kept is None or (kept.channels, kept.target) != (old.channels, old.target):
            plan.stop.append(old.node_id)
            plan.stop_specs.append(old)
    for key, new in wanted_by_key.items():
        prev = running_by_key.get(key)
        if prev is None or (new.channels, new.target) != (prev.channels, prev.target):
            plan.start.append(new)
        elif new.meter_offset != prev.meter_offset:
            plan.reoffset[new.node_id] = new.meter_offset
            plan.reoffset_specs[key] = new.meter_offset
    return plan
