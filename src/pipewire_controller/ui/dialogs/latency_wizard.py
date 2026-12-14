# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2024 Andrianos Papamarkou
"""Latency measurement wizard dialog."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout, QWidget

from ..theme import PANEL_STYLE, TEXT_PRIMARY, TEXT_SECONDARY


class LatencyWizardDialog(QDialog):
    """
    Latency measurement wizard.

    Phase 6 will implement the actual measurement engine.
    This dialog provides the UI shell and will be wired to the
    latency measurement subsystem when that phase is complete.
    """

    measurement_complete = pyqtSignal(float, object)  # sw_ms, hw_ms (or None)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Latency Measurement")
        self.setMinimumWidth(400)
        self.setStyleSheet(PANEL_STYLE)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        title = QLabel("Latency Measurement")
        title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 13px; font-weight: bold; background: transparent;"
        )
        layout.addWidget(title)

        info = QLabel(
            "Latency measurement requires audio loopback.\n\n"
            "Connect your audio output to your audio input (hardware loopback),\n"
            "then click Measure to perform a software round-trip measurement.\n\n"
            "Full automatic measurement will be available in a future update."
        )
        info.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        info.setWordWrap(True)
        layout.addWidget(info)

        layout.addStretch()

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
