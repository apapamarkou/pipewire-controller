# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2024 Andrianos Papamarkou
"""Install progress dialog."""

from __future__ import annotations

import threading

from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ...system_ops import render_commands, run_recipe
from ..theme import BG_SECTION, BORDER, C_ERROR, C_OK, PANEL_STYLE, TEXT_PRIMARY, TEXT_SECONDARY


class _InstallSignals(QObject):
    line_received = pyqtSignal(str)
    finished = pyqtSignal(bool, str)  # success, full_output


class InstallDialog(QDialog):
    """Two-phase install dialog: preview → progress → result."""

    def __init__(self, component: str, recipe, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._component = component
        self._recipe = recipe
        self._signals = _InstallSignals()
        self.setWindowTitle(f"Install {component}")
        self.setMinimumSize(500, 360)
        self.setStyleSheet(PANEL_STYLE)
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        # Preview label
        self._phase_lbl = QLabel(
            f"The following commands will be executed to install <b>{self._component}</b>:"
        )
        self._phase_lbl.setStyleSheet(f"color: {TEXT_PRIMARY}; background: transparent;")
        self._phase_lbl.setWordWrap(True)
        layout.addWidget(self._phase_lbl)

        # Scrollable command / output box
        self._output = QTextEdit()
        self._output.setReadOnly(True)
        self._output.setStyleSheet(
            f"background: {BG_SECTION}; color: {TEXT_PRIMARY}; "
            f"font-family: monospace; font-size: 11px; border: 1px solid {BORDER};"
        )
        scroll = QScrollArea()
        scroll.setWidget(self._output)
        scroll.setWidgetResizable(True)
        scroll.setMinimumHeight(200)
        layout.addWidget(scroll)

        # Spinner row (hidden until running)
        self._spinner_row = QWidget()
        sr = QHBoxLayout(self._spinner_row)
        sr.setContentsMargins(0, 0, 0, 0)
        self._spinner_lbl = QLabel("")
        self._spinner_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; background: transparent;")
        self._status_lbl = QLabel("")
        self._status_lbl.setStyleSheet(f"color: {TEXT_SECONDARY}; background: transparent;")
        sr.addWidget(self._spinner_lbl)
        sr.addWidget(self._status_lbl)
        sr.addStretch()
        self._spinner_row.setVisible(False)
        layout.addWidget(self._spinner_row)

        # Buttons
        self._btn_box = QDialogButtonBox()
        self._allow_btn = self._btn_box.addButton("Install", QDialogButtonBox.ButtonRole.AcceptRole)
        self._cancel_btn = self._btn_box.addButton("Cancel", QDialogButtonBox.ButtonRole.RejectRole)
        self._allow_btn.clicked.connect(self._on_allow)
        self._cancel_btn.clicked.connect(self.reject)
        layout.addWidget(self._btn_box)

        # Populate preview
        cmds = render_commands(self._recipe)
        self._output.setPlainText("\n".join(cmds))

        # Spinner animation timer
        self._spinner_frames = ["|", "/", "-", "\\"]
        self._spinner_idx = 0
        self._spinner_timer = QTimer(self)
        self._spinner_timer.timeout.connect(self._tick_spinner)

        # Wire signals
        self._signals.line_received.connect(self._on_line)
        self._signals.finished.connect(self._on_finished)

    def _on_allow(self) -> None:
        self._allow_btn.setEnabled(False)
        self._cancel_btn.setEnabled(False)
        self._output.clear()
        self._phase_lbl.setText(f"Installing <b>{self._component}</b>…")
        self._spinner_row.setVisible(True)
        self._status_lbl.setText("Running…")
        self._spinner_timer.start(120)

        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        success, output = run_recipe(
            self._recipe,
            stdout_cb=lambda line: self._signals.line_received.emit(line),
        )
        self._signals.finished.emit(success, output)

    def _tick_spinner(self) -> None:
        self._spinner_lbl.setText(self._spinner_frames[self._spinner_idx % 4])
        self._spinner_idx += 1

    def _on_line(self, line: str) -> None:
        self._output.moveCursor(self._output.textCursor().MoveOperation.End)
        self._output.insertPlainText(line)
        self._output.moveCursor(self._output.textCursor().MoveOperation.End)

    def _on_finished(self, success: bool, _output: str) -> None:
        self._spinner_timer.stop()
        self._spinner_lbl.setText("")
        if success:
            self._status_lbl.setText(f"\u2713 {self._component} installed successfully.")
            self._status_lbl.setStyleSheet(f"color: {C_OK}; background: transparent;")
        else:
            self._status_lbl.setText("\u2717 Installation failed. See output above.")
            self._status_lbl.setStyleSheet(f"color: {C_ERROR}; background: transparent;")
        self._cancel_btn.setText("Close")
        self._cancel_btn.setEnabled(True)
        # Signal the parent to refresh status
        self.setProperty("install_success", success)
