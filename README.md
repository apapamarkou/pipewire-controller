# PipeWire Audio Control Center

[![CI](https://img.shields.io/github/actions/workflow/status/apapamarkou/pipewire-controller/ci.yml?style=for-the-badge&label=CI)](https://github.com/apapamarkou/pipewire-controller/actions)
[![License](https://img.shields.io/github/license/apapamarkou/pipewire-controller?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge)](https://python.org)

**Unleash the power of Linux audio.** Configure PipeWire on the fly, with no config files and no restarts. Whether you're a professional in the studio or just listening to your music, monitor your sound like a pro without opening a DAW or loading a single mastering plugin.

|Video|Screenshot|
|----|----|
|https://github.com/user-attachments/assets/bc332a18-836e-4654-a017-32683d4c160a|<img width="1920" height="1080" alt="Screenshot_20261214_190530" src="https://github.com/user-attachments/assets/dd91fdd4-e497-4ca9-9ffb-62ddcc0d4cac" />|
|Video|Screenshot|
|<img width="1920" height="1080" alt="Screenshot_20261214_190550" src="https://github.com/user-attachments/assets/b2fa319b-27d2-43d3-8056-3e09ca125240" />|<img width="1920" height="1080" alt="Screenshot_20261214_190624" src="https://github.com/user-attachments/assets/f0c825af-452f-4bdf-af2e-35f948d56771" />|
---

## Features

- **System tray application** — always accessible, minimal footprint
- **Docked / floating panel** — dock to screen edge or float freely
- **Device / I/O management** — discover inputs and outputs, set defaults, control volume and mute
- **Sample rate control** — Force or Auto mode with `clock.force-rate`
- **Quantum / buffer control** — Force or Auto mode with `clock.force-quantum`
- **Native rate detection** — shows ✓ Native / ⚠ Resampling / ? Unknown per device
- **Latency display** — configured period, estimated graph latency, measured RTL
- **Latency measurement** — cross-correlation-based software round-trip measurement
- **Input / output meters** — Peak and RMS with peak hold, over detection, clear
- **Master / surround meter** — Mono, Stereo, 2.1, Quadro, 5.1, 7.1, Custom
- **LUFS metering** — LUFS-M, LUFS-S, LUFS-I per ITU-R BS.1770-4
- **Correlation Meter/Goniometer** - Mastering stereo phase meter.
- **Low idle CPU use** — meters run only while the panel is open and their section is expanded
- **Named configurations** — save, load, edit, delete presets. Easy enable autoload on startup with a button on top of the panel
- **Dark studio UI** — professional compact audio-oriented appearance
- **Dark/Light tray icon** — easy toggle between dark/light icon to match your desktop theme.
- **Toggle shortcut** — bind `pipewire-controller --toggle` to a key in your desktop environment to show/hide the panel.
- **System Status utility** — View audio system status and auto-install auto-configure any missing software.

---

## Requirements

| Component | Minimum |
|-----------|---------|
| Python | 3.10 |
| PyQt6 | 6.4 |
| numpy | 1.24 |
| PipeWire | Any recent version with `pw-metadata`, `pw-dump` |
| WirePlumber | Recommended for device management |
| Linux | Any distribution with system tray support |

---

## Installation

### Distro specific packages

Visit the latest [release page](https://github.com/apapamarkou/pipewire-controller/releases) and download a package for your Linux distro.

### One-command install

```bash
wget -qO /tmp/install.sh https://raw.githubusercontent.com/apapamarkou/pipewire-controller/main/install
bash /tmp/install.sh
```

Automatically detects your distribution and installs dependencies.

---

## Distribution-specific dependencies

**Arch Linux / Manjaro:**
```bash
sudo pacman -S python-pyqt6 python-numpy pipewire wireplumber
```

**Fedora / RHEL:**
```bash
sudo dnf install python3-pyqt6 python3-numpy pipewire pipewire-utils wireplumber
```

**Debian / Ubuntu:**
```bash
sudo apt install python3-pyqt6 python3-numpy pipewire pipewire-bin wireplumber
```

**openSUSE Tumbleweed:**
```bash
sudo zypper install python3-qt6 python3-numpy pipewire pipewire-tools wireplumber
```

---

## Uninstall

```bash
bash uninstall          # remove application
bash uninstall --wipe   # also remove configuration
```

---

## Configuration

Settings are stored in `~/.config/pipewire-controller/config.json`.

Named configurations (presets) can be saved, loaded, edited and deleted
from the Configuration section in the panel.

Each preset stores:
- Sample rate and quantum settings
- Force/Auto state
- Panel geometry and accordion state
- Device friendly names and channel names
- Meter settings and master channel mapping

---

## Latency — important concepts

### Processing period

```
period = quantum / sample_rate
```

For example: 1024 frames at 48000 Hz = **21.33 ms**

This is the **processing period** — the time between audio processing callbacks.
It is **not** the total round-trip latency.

### Graph latency

The estimated graph latency includes the processing period plus any additional
buffering in the PipeWire graph. It depends on the number of processing nodes
in the signal path.

### Software round-trip latency (RTL)

The time from audio output to audio input through the software graph.
Measured by the latency wizard using cross-correlation of a test signal.

### Hardware round-trip latency

The time from DAC output through physical cables to ADC input.
Requires a hardware loopback connection (output → input).
Includes analog signal path, converter latency, and cable delay.

**`quantum / sample_rate` is NOT the total round-trip latency.**

---

## Sample rate support indicators

| Symbol | Meaning |
|--------|---------|
| ✓ Native | The device natively supports the current graph rate |
| ⚠ Resampling | PipeWire will resample — quality may be affected |
| ? Unknown | Cannot determine native rate support |

"Not advertised as native" does not mean "cannot operate" — PipeWire can
resample for most devices. The indicator shows whether resampling is occurring.

---

## Device / channel renaming

Friendly names are stored in the application configuration and displayed
in the panel. Where supported, `node.nick` is set via `pw-metadata` so
PipeWire-aware applications also see the friendly name.

**Limitations:**
- ALSA applications that access hardware directly will still see original names
- Not all applications respect `node.nick`
- `node.name` (the stable technical identifier) is never modified

---

## Troubleshooting

### Tray icon not showing

- **GNOME**: Install `gnome-shell-extension-appindicator`
- **KDE Plasma**: Built-in support
- **i3/Sway**: Use `waybar` or `i3status` with tray support

### PipeWire commands not found

```bash
which pw-metadata pw-dump wpctl
sudo pacman -S pipewire wireplumber  # Arch example
```

### Settings not persisting

```bash
ls -la ~/.config/pipewire-controller/
```

### Application shows "PipeWire unavailable"

Check that PipeWire is running:
```bash
systemctl --user status pipewire
systemctl --user status wireplumber
```

---

## License

GNU General Public License v3.0 or later (GPL-3.0-or-later) — see [LICENSE](LICENSE).

## Author

Andrianos Papamarkou — [GitHub](https://github.com/apapamarkou/pipewire-controller)
