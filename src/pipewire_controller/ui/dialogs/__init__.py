# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2024 Andrianos Papamarkou
"""Dialogs: About, System Info, Config Manager, Latency Wizard, Install."""

from .about import AboutDialog
from .config_manager import ConfigManagerDialog
from .install import InstallDialog
from .latency_wizard import LatencyWizardDialog
from .system_info import SystemInfoDialog

__all__ = [
    "AboutDialog",
    "ConfigManagerDialog",
    "InstallDialog",
    "LatencyWizardDialog",
    "SystemInfoDialog",
]
