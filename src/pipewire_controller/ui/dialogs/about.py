# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2024 Andrianos Papamarkou
"""About dialog."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QVBoxLayout, QWidget

from ... import __version__
from ..theme import PANEL_STYLE, TEXT_PRIMARY, TEXT_SECONDARY


class AboutDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About PipeWire Audio Control Center")
        self.setFixedSize(420, 260)
        self.setStyleSheet(PANEL_STYLE)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        title = QLabel("PipeWire Audio Control Center")
        title.setStyleSheet(
            f"color: {TEXT_PRIMARY}; font-size: 15px; font-weight: bold; background: transparent;"
        )
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle = QLabel("DAW Companion")
        subtitle.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 12px; background: transparent;"
        )
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        version = QLabel(f"Version {__version__}")
        version.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)

        author = QLabel("Andrianos Papamarkou")
        author.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        author.setAlignment(Qt.AlignmentFlag.AlignCenter)

        link = QLabel(
            '<a href="https://github.com/apapamarkou/pipewire-controller" '
            'style="color: #5c7cfa;">GitHub Repository</a>'
        )
        link.setOpenExternalLinks(True)
        link.setAlignment(Qt.AlignmentFlag.AlignCenter)

        license_lbl = QLabel("GNU General Public License v3.0")
        license_lbl.setStyleSheet(
            f"color: {TEXT_SECONDARY}; font-size: 10px; background: transparent;"
        )
        license_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok)
        buttons.accepted.connect(self.accept)

        for w in (title, subtitle, version, author, link, license_lbl):
            layout.addWidget(w)
        layout.addStretch()
        layout.addWidget(buttons)
