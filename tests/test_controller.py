"""AppController tests with a fake CaptureManager, offscreen Qt, no PipeWire."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PyQt6.QtWidgets import QApplication

from pipewire_controller import controller as ctl
from pipewire_controller.capture.pipeline import MeterPipeline
from pipewire_controller.pipewire.model import (
    AudioNode,
    GraphSettings,
    NodeDirection,
    PipeWireGraph,
)


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


class FakeCaptureManager:
    def __init__(self):
        self._pipeline = MeterPipeline()
        self.applied = []
        self.shutdowns = 0
        self.directions = None

    def apply(self, graph, directions):
        self.applied.append(graph)
        self.directions = directions

    def shutdown(self):
        self.shutdowns += 1


def make_node(node_id, kind, positions):
    sink = kind == "sink"
    return AudioNode(
        id=node_id,
        name=f"{kind}{node_id}",
        description=f"{kind.title()} {node_id}",
        media_class="Audio/Sink" if sink else "Audio/Source",
        direction=NodeDirection.OUTPUT if sink else NodeDirection.INPUT,
        channel_count=len(positions),
        channel_positions=positions,
        native_rates=[48000],
        rate_range=None,
        volume=1.0,
        muted=False,
        is_default=False,
        state="running",
        device_id=None,
        device_name="dev",
    )


def make_graph(nodes):
    settings = GraphSettings(48000, 256, [48000], 32, 8192, 0, 0)
    return PipeWireGraph(
        nodes=nodes, settings=settings, default_sink_id=None, default_source_id=None
    )


@pytest.fixture
def setup(app, monkeypatch):
    from pipewire_controller.ui.panel import ControlPanel

    state = {"graph": make_graph([make_node(1, "sink", ["FL", "FR"])])}
    monkeypatch.setattr(ctl.pw_client, "get_graph", lambda: state["graph"])
    monkeypatch.setattr(ctl.pw_client, "clear_force_rate", lambda: True)
    monkeypatch.setattr(ctl.pw_client, "clear_force_quantum", lambda: True)
    monkeypatch.setattr(ctl, "save_config", lambda config: True)
    fake = FakeCaptureManager()
    panel = ControlPanel({})
    controller = ctl.AppController(panel, {"window": {}}, capture_manager=fake)
    yield controller, fake, state
    controller.shutdown()
    panel.close()


def test_initial_refresh_sets_meter_channels_and_applies_graph(setup):
    controller, fake, _ = setup
    assert len(fake.applied) == 1
    assert [(m.node_name, m.name) for m in fake._pipeline.output_meters] == [
        ("Sink 1", "FL"),
        ("Sink 1", "FR"),
    ]
    assert fake._pipeline.input_meters == []


def test_graph_change_updates_channels_and_reapplies(setup):
    controller, fake, state = setup
    state["graph"] = make_graph(
        [
            make_node(1, "sink", ["FL", "FR"]),
            make_node(2, "sink", ["FL", "FR", "FC", "LFE"]),
            make_node(3, "source", ["MONO"]),
        ]
    )
    controller._refresh_graph()
    assert len(fake.applied) == 2
    assert fake.applied[-1] is state["graph"]
    assert len(fake._pipeline.output_meters) == 6
    assert [m.name for m in fake._pipeline.input_meters] == ["MONO"]


def test_unchanged_graph_keeps_meter_objects(setup):
    controller, fake, _ = setup
    before = list(fake._pipeline.output_meters)
    controller._refresh_graph()
    assert fake._pipeline.output_meters == before
    assert len(fake.applied) == 2


def test_unavailable_graph_skips_update(setup):
    controller, fake, state = setup
    state["graph"] = None
    controller._refresh_graph()
    assert len(fake.applied) == 1


def test_shutdown_stops_timers_and_manager(setup):
    controller, fake, _ = setup
    controller._panel.show()
    assert controller._refresh_timer.isActive()
    assert controller._meter_timer.isActive()
    controller.shutdown()
    assert not controller._refresh_timer.isActive()
    assert not controller._meter_timer.isActive()
    assert fake.shutdowns == 1


def test_hidden_panel_captures_nothing(setup):
    controller, fake, _ = setup
    assert fake.directions == frozenset()
    assert not controller._meter_timer.isActive()
    controller._panel.show()
    assert fake.directions == {"in", "out"}
    assert controller._meter_timer.isActive()
    controller._panel.hide()
    assert fake.directions == frozenset()
    assert not controller._meter_timer.isActive()


def test_capture_follows_expanded_sections(setup):
    controller, fake, _ = setup
    panel = controller._panel
    panel.show()

    def collapse_or_expand(key):
        panel.get_section(key)._toggle()

    collapse_or_expand("input_meters")
    assert fake.directions == {"out"}
    collapse_or_expand("master_meter")
    assert fake.directions == {"out"}
    assert not fake._pipeline.analyze_master
    collapse_or_expand("output_meters")
    assert fake.directions == frozenset()
    assert not controller._meter_timer.isActive()
    collapse_or_expand("master_meter")
    assert fake.directions == {"out"}
    assert fake._pipeline.analyze_master
    assert panel._config["window"]["accordion_state"] == {
        "input_meters": False,
        "output_meters": False,
        "master_meter": True,
    }
