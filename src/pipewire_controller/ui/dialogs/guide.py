# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2024 Andrianos Papamarkou
"""Setup guide loading helpers for the dialogs."""

from __future__ import annotations

import importlib.resources
import logging
import urllib.error
import urllib.request
from pathlib import Path

from ...system_ops import detect_distro

log = logging.getLogger(__name__)


# Local fallback - look in package data first, then docs for development
try:
    with importlib.resources.files("pipewire_controller") as pkg_dir:
        _GUIDE_LOCAL = pkg_dir / "text" / "PipewireSetupGuide.md"
except (ModuleNotFoundError, OSError, AttributeError, TypeError):
    _GUIDE_LOCAL = Path(__file__).parent.parent.parent.parent / "docs" / "PipewireSetupGuide.md"

# GitHub raw URL for fallback
_GUIDE_URL = (
    "https://raw.githubusercontent.com/apapamarkou/pipewire-controller"
    "/main/docs/PipewireSetupGuide.md"
)


def _load_guide() -> str:
    """Load the setup guide — local file first, then GitHub."""
    # Try package data first
    try:
        with importlib.resources.files("pipewire_controller") as pkg_dir:
            guide_path = pkg_dir / "text" / "PipewireSetupGuide.md"
            if guide_path.exists():
                return _extract_distro_section(guide_path.read_text())
    except (ModuleNotFoundError, OSError, UnicodeDecodeError, AttributeError, TypeError):
        log.debug("Packaged setup guide unavailable", exc_info=True)
    except Exception:
        log.warning("Unexpected error loading packaged setup guide", exc_info=True)

    # Fall back to local file for development
    if _GUIDE_LOCAL.exists():
        return _extract_distro_section(_GUIDE_LOCAL.read_text())

    # Try GitHub as last resort
    try:
        with urllib.request.urlopen(_GUIDE_URL, timeout=5) as r:
            return _extract_distro_section(r.read().decode())
    except (urllib.error.URLError, OSError, UnicodeDecodeError, ValueError):
        log.warning("Could not fetch setup guide from %s", _GUIDE_URL, exc_info=True)
        return "Could not load setup guide."
    except Exception:
        log.warning("Unexpected error loading setup guide", exc_info=True)
        return "Could not load setup guide."


def _extract_distro_section(content: str) -> str:
    """Extract the section for the detected distro from the guide content."""
    distro_id, _ = detect_distro()

    # Map distro IDs to section headers (e.g., "fedora" -> "# Fedora")
    distro_map = {
        "arch": "# Arch",
        "debian": "# Debian",
        "fedora": "# Fedora",
        "ubuntu": "# Ubuntu",
    }

    target_prefix = distro_map.get(distro_id, "")
    if not target_prefix:
        # If distro not found, return entire content
        return content

    lines = content.split("\n")
    result_lines = []
    in_target_section = False

    for line in lines:
        # Check if we hit a new top-level section (starts with #)
        stripped = line.lstrip()
        if stripped.startswith("#") and not stripped.startswith("##"):
            # If we've already passed the target section, stop
            if in_target_section:
                break
            # Check if this is our target section
            if stripped.startswith(target_prefix):
                in_target_section = True
                result_lines.append(line)
                continue

        # If we're in the target section, collect lines
        if in_target_section:
            result_lines.append(line)

    return "\n".join(result_lines).strip()
