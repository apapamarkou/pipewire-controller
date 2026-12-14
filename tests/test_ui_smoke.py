"""Offscreen pytest-qt smoke tests: construct each dialog and ControlPanel."""

import pytest

from pipewire_controller.system_ops import InstallRecipe
from pipewire_controller.ui.dialogs.about import AboutDialog
from pipewire_controller.ui.dialogs.config_manager import ConfigManagerDialog
from pipewire_controller.ui.dialogs.install import InstallDialog
from pipewire_controller.ui.dialogs.latency_wizard import LatencyWizardDialog
from pipewire_controller.ui.dialogs.system_info import SystemInfoDialog
from pipewire_controller.ui.panel import ControlPanel


def _recipe() -> InstallRecipe:
    return InstallRecipe(distro_id="arch", component="pipewire", commands=[["SUDO", "true"]])


def test_about_dialog(qtbot):
    dlg = AboutDialog()
    qtbot.addWidget(dlg)
    assert dlg.windowTitle()


def test_config_manager_dialog(qtbot):
    dlg = ConfigManagerDialog({"configs": {}})
    qtbot.addWidget(dlg)
    assert dlg.windowTitle() == "Configuration Manager"


def test_install_dialog(qtbot):
    dlg = InstallDialog("pipewire", _recipe())
    qtbot.addWidget(dlg)
    assert "pipewire" in dlg.windowTitle()


def test_latency_wizard_dialog(qtbot):
    dlg = LatencyWizardDialog()
    qtbot.addWidget(dlg)
    assert dlg.windowTitle() == "Latency Measurement"


def test_system_info_dialog(qtbot):
    dlg = SystemInfoDialog()
    qtbot.addWidget(dlg)
    assert dlg.windowTitle() == "System Status"


def test_control_panel(qtbot):
    panel = ControlPanel({"window": {}})
    qtbot.addWidget(panel)
    section = panel.add_section("demo", "Demo")
    assert section is not None
