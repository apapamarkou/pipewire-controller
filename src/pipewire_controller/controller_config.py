# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2024 Andrianos Papamarkou
"""Preset and configuration handling for AppController."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .config import active_preset, save, save_preset
from .log import get_logger
from .pipewire import pw_client

if TYPE_CHECKING:
    from .pipewire.model import PipeWireGraph
    from .ui.panel import ControlPanel
    from .ui.sections.config_section import ConfigSection

log = get_logger("controller")


class ConfigMixin:
    """Preset/config methods mixed into AppController."""

    if TYPE_CHECKING:
        # State and hooks provided by AppController.
        _config: dict
        _panel: ControlPanel
        _graph: PipeWireGraph | None
        _config_section: ConfigSection | None
        _user_force_rate: int | None
        _user_force_quantum: int | None

        def _restore_meter_modes(self) -> None: ...
        def _refresh_graph(self) -> None: ...

    def _apply_auto_load(self) -> None:
        """Apply active preset force settings on startup if auto_load is enabled."""
        preset = active_preset(self._config)
        # Always restore master meter mode + channel map from preset
        w = self._config.setdefault("window", {})
        w.setdefault("master_mode", preset.get("master_mode", "Stereo"))
        w.setdefault("master_channel_map", preset.get("master_channel_map", {}))
        self._restore_meter_modes()
        if not self._config.get("window", {}).get("auto_load", False):
            return
        if preset.get("force_rate"):
            rate: int = preset.get("samplerate", 0)
            self._user_force_rate = rate
            pw_client.set_force_rate(rate)
        else:
            pw_client.clear_force_rate()
        if preset.get("force_quantum"):
            quantum: int = preset.get("quantum", 0)
            self._user_force_quantum = quantum
            pw_client.set_force_quantum(quantum)
        else:
            pw_client.clear_force_quantum()

    def _populate_config_section(self) -> None:
        presets = list(self._config.get("presets", {}).keys())
        active = self._config.get("active_preset", "Default")
        if self._config_section is None:
            return
        self._config_section.populate_presets(presets, active)
        preset = active_preset(self._config)
        self._config_section.set_description(preset.get("description", ""))

    def _on_save_config(self) -> None:
        preset = active_preset(self._config)
        if self._graph:
            s = self._graph.settings
            preset["samplerate"] = self._user_force_rate or s.rate
            preset["quantum"] = self._user_force_quantum or s.quantum
            preset["force_rate"] = self._user_force_rate is not None
            preset["force_quantum"] = self._user_force_quantum is not None
        preset["panel_width"] = self._panel.width()
        # Persist master meter state into preset
        w = self._config.get("window", {})
        preset["master_mode"] = w.get("master_mode", "Stereo")
        preset["master_channel_map"] = w.get("master_channel_map", {})
        save_preset(self._config, preset)
        save(self._config)
        log.info("Configuration saved: %s", preset.get("name"))

    def _on_manage_config(self) -> None:
        from .ui.dialogs import ConfigManagerDialog

        dlg = ConfigManagerDialog(self._config, self._panel)
        dlg.config_loaded.connect(self._on_config_loaded)
        dlg.exec()
        self._populate_config_section()

    def _on_preset_selected(self, name: str) -> None:
        """Auto-load the selected preset immediately."""
        self._on_config_loaded(name)

    def _on_config_loaded(self, name: str) -> None:
        self._config["active_preset"] = name
        save(self._config)
        self._populate_config_section()
        preset = active_preset(self._config)
        if preset.get("force_rate"):
            rate: int = preset.get("samplerate", 0)
            self._user_force_rate = rate
            pw_client.set_force_rate(rate)
        else:
            self._user_force_rate = None
            pw_client.clear_force_rate()
        if preset.get("force_quantum"):
            quantum: int = preset.get("quantum", 0)
            self._user_force_quantum = quantum
            pw_client.set_force_quantum(quantum)
        else:
            self._user_force_quantum = None
            pw_client.clear_force_quantum()
        # Restore master meter mode + channel map from preset into window state
        w = self._config.setdefault("window", {})
        w["master_mode"] = preset.get("master_mode", "Stereo")
        w["master_channel_map"] = preset.get("master_channel_map", {})
        self._refresh_graph()
        self._restore_meter_modes()
        log.info("Loaded configuration: %s", name)
