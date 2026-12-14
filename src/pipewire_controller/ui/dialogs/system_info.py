# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2024 Andrianos Papamarkou
"""System Status dialog."""

from __future__ import annotations

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ...detection import detect_system
from ...system_ops import detect_distro, distro_supported, get_recipe
from ..theme import (
    BG_SECTION,
    BORDER,
    C_ERROR,
    C_OK,
    C_WARN,
    PANEL_STYLE,
    TEXT_DIM,
    TEXT_PRIMARY,
    TEXT_SECONDARY,
)
from .guide import _GUIDE_URL, _load_guide
from .install import InstallDialog


class SystemInfoDialog(QDialog):
    """
    System Status dialog.

    Shows per-component status rows with:
    - Colored indicator (green/yellow/red)
    - Spinner while installing
    - Fix button (enabled only if distro is supported and component is missing)
    - Info button (shows setup guide section)
    """

    _status_ready = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("System Status")
        self.setMinimumWidth(560)
        self.setStyleSheet(PANEL_STYLE)
        self._distro_id, _ = detect_distro()
        self._row_widgets: dict[str, dict] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(4)

        self._rows_layout = layout
        self._buttons_widget = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        self._buttons_widget.rejected.connect(self.accept)

        loading = QLabel("Detecting system components…")
        loading.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px; background: transparent;")
        layout.addWidget(loading)
        self._loading_lbl = loading

        layout.addStretch()
        layout.addSpacing(15)
        layout.addWidget(self._buttons_widget)

        self._status_ready.connect(self._populate)
        import threading

        threading.Thread(target=self._detect_bg, daemon=True).start()

    def _detect_bg(self) -> None:
        status = detect_system()
        self._status_ready.emit(status)

    def _populate(self, status) -> None:
        self._status = status
        # Clear everything except the buttons widget
        while self._rows_layout.count() > 0:
            item = self._rows_layout.takeAt(0)
            w = item.widget()
            if w is not None and w is not self._buttons_widget:
                w.deleteLater()
        # Re-add rows, stretch, spacing, then buttons
        rows = [
            (status.pipewire, "pipewire"),
            (status.wireplumber, "wireplumber"),
            (status.pipewire_jack, "pipewire-jack"),
            (status.qpwgraph, "qpwgraph"),
            (status.easyeffects, "easyeffects"),
        ]
        for comp, key in rows:
            self._add_row(self._rows_layout, comp, key)
        self._rows_layout.addStretch()
        self._rows_layout.addSpacing(15)
        self._rows_layout.addWidget(self._buttons_widget)

    def _add_row(self, layout: QVBoxLayout, comp, key: str) -> None:
        row = QWidget()
        hl = QHBoxLayout(row)
        hl.setContentsMargins(0, 3, 0, 3)
        hl.setSpacing(6)

        # Colored indicator
        color = self._comp_color(comp)
        symbol = QLabel(comp.symbol)
        symbol.setStyleSheet(f"color: {color}; font-size: 14px; background: transparent;")
        symbol.setFixedWidth(18)

        # Name
        name = QLabel(comp.name)
        name.setStyleSheet(f"color: {TEXT_PRIMARY}; background: transparent; font-size: 12px;")
        name.setFixedWidth(130)

        # Detail
        detail_parts = []
        if comp.installed:
            detail_parts.append("Installed")
        else:
            detail_parts.append("Not installed")
        if comp.running is True:
            detail_parts.append("Running")
        elif comp.running is False:
            detail_parts.append("Not running")
        if comp.version:
            detail_parts.append(comp.version.split("\n")[0][:30])
        if comp.note:
            detail_parts.append(comp.note)
        detail = QLabel(" · ".join(detail_parts))
        detail.setStyleSheet(f"color: {TEXT_SECONDARY}; font-size: 11px; background: transparent;")

        # Spinner label (hidden by default)
        spinner = QLabel("")
        spinner.setStyleSheet(f"color: {TEXT_SECONDARY}; background: transparent; width: 14px;")
        spinner.setFixedWidth(16)

        # Fix button
        fix_btn = QPushButton("Fix")
        fix_btn.setFixedWidth(40)
        fix_btn.setFixedHeight(20)
        fix_btn.setStyleSheet(
            f"QPushButton {{ background: #2a2a2a; color: {TEXT_PRIMARY}; "
            f"border: 1px solid {BORDER}; border-radius: 3px; font-size: 10px; }}"
            f"QPushButton:hover {{ background: #333; }}"
            f"QPushButton:disabled {{ color: {TEXT_DIM}; }}"
        )
        can_fix = (
            not comp.installed
            and distro_supported(self._distro_id)
            and get_recipe(self._distro_id, key) is not None
        )
        fix_btn.setEnabled(can_fix)
        fix_btn.clicked.connect(lambda checked, k=key, c=comp: self._on_fix(k, c))

        # Info button
        info_btn = QPushButton("Info")
        info_btn.setFixedSize(40, 20)
        info_btn.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {TEXT_SECONDARY}; "
            f"border: 1px solid {BORDER}; border-radius: 3px; font-size: 11px; }}"
            f"QPushButton:hover {{ color: {TEXT_PRIMARY}; background: #2a2a2a; }}"
        )
        info_btn.clicked.connect(lambda checked, k=key, c=comp: self._on_info(k, c))

        hl.addWidget(symbol)
        hl.addWidget(name)
        hl.addWidget(detail, 1)
        hl.addWidget(spinner)
        hl.addWidget(fix_btn)
        hl.addWidget(info_btn)
        layout.addWidget(row)

        self._row_widgets[key] = {
            "symbol": symbol,
            "fix_btn": fix_btn,
            "spinner": spinner,
            "detail": detail,
            "spinner_timer": None,
            "spinner_idx": 0,
        }

    @staticmethod
    def _comp_color(comp) -> str:
        if comp.ok:
            return C_OK
        if comp.installed and comp.running is False:
            return C_WARN
        return C_ERROR

    def _on_fix(self, key: str, comp) -> None:
        recipe = get_recipe(self._distro_id, key)
        if recipe is None:
            return
        dlg = InstallDialog(comp.name, recipe, self)
        dlg.exec()
        # Refresh row after install attempt
        self._refresh_row(key)

    def _refresh_row(self, key: str) -> None:
        """Re-run detection and update a single row."""
        new_status = detect_system()
        comp_map = {
            "pipewire": new_status.pipewire,
            "wireplumber": new_status.wireplumber,
            "pipewire-jack": new_status.pipewire_jack,
            "qpwgraph": new_status.qpwgraph,
            "easyeffects": new_status.easyeffects,
        }
        comp = comp_map.get(key)
        if comp is None or key not in self._row_widgets:
            return
        w = self._row_widgets[key]
        color = self._comp_color(comp)
        w["symbol"].setText(comp.symbol)
        w["symbol"].setStyleSheet(f"color: {color}; font-size: 14px; background: transparent;")
        can_fix = (
            not comp.installed
            and distro_supported(self._distro_id)
            and get_recipe(self._distro_id, key) is not None
        )
        w["fix_btn"].setEnabled(can_fix)

    def _on_info(self, key: str, comp) -> None:
        guide = _load_guide()
        # Find section for this component
        section_titles = {
            "pipewire": "Pipewire Setup",
            "pipewire-jack": "Pipewire Setup",
            "wireplumber": "Pipewire Setup",
            "qpwgraph": "Pipewire Patch Bay",
            "easyeffects": "Pipewire Easy Effects",
        }
        target = section_titles.get(key, "")
        section_text = self._extract_section(guide, target) if target else guide

        dlg = QDialog(self)
        dlg.setWindowTitle(f"Setup Instructions: {comp.name}")
        dlg.setMinimumSize(520, 400)
        dlg.setStyleSheet(PANEL_STYLE)
        v = QVBoxLayout(dlg)
        te = QTextEdit()
        te.setReadOnly(True)
        te.setPlainText(section_text)
        te.setStyleSheet(
            f"background: {BG_SECTION}; color: {TEXT_PRIMARY}; "
            f"font-family: monospace; font-size: 11px; border: 1px solid {BORDER};"
        )
        v.addWidget(te)
        link = QLabel(
            f'<a href="{_GUIDE_URL}" style="color:#5c7cfa;">View full guide on GitHub</a>'
        )
        link.setOpenExternalLinks(True)
        v.addWidget(link)
        btns = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        btns.rejected.connect(dlg.accept)
        v.addWidget(btns)
        dlg.exec()

    @staticmethod
    def _extract_section(guide: str, section_title: str) -> str:
        """Extract lines from a ## section matching section_title."""
        lines = guide.splitlines()
        collecting = False
        result = []
        for line in lines:
            if line.startswith("## ") and section_title.lower() in line.lower():
                collecting = True
            elif collecting and line.startswith("## "):
                break
            if collecting:
                result.append(line)
        return "\n".join(result) if result else guide
