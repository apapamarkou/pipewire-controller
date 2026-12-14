# PipeWire Audio Control Center

[![CI](https://img.shields.io/github/actions/workflow/status/apapamarkou/pipewire-controller/ci.yml?style=for-the-badge&label=CI)](https://github.com/apapamarkou/pipewire-controller/actions)
[![License](https://img.shields.io/github/license/apapamarkou/pipewire-controller?style=for-the-badge)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge)](https://python.org)

A professional Linux desktop application for controlling and monitoring PipeWire,
designed specifically for DAW and audio-production workflows.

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
- **Named configurations** — save, load, edit, delete presets. Easy enable autoload on startup with a button on top of the panel
- **Dark studio UI** — professional compact audio-oriented appearance
- **Dark/Light tray icon** — easy toggle between dark/light icon to match your desktop theme.
- **Keyboard shortcuts** — Assign a shortcut in your desktop environment to the app and by calling it toggle open/close the panel.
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

Visit the latest release page and download a package for your Linux distro.

### One-command install

```bash
wget -qO /tmp/install.sh https://raw.githubusercontent.com/apapamarkou/pipewire-controller/main/install
bash /tmp/install.sh
```

Automatically detects your distribution and installs dependencies.

### From tarball

Download the latest `pipewire-controller-*-linux.tar.gz` from Releases, then:

```bash
tar -xzf pipewire-controller-*-linux.tar.gz
cd pipewire-controller-*-linux
bash install
```

### From source

```bash
git clone https://github.com/apapamarkou/pipewire-controller.git
cd pipewire-controller
pip install .
```

### Development

```bash
git clone https://github.com/apapamarkou/pipewire-controller.git
cd pipewire-controller
pip install -e ".[dev]"
```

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

## Running

```bash
pipewire-controller          # from PATH after installation
python -m pipewire_controller  # from source
make run                     # development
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

## Keyboard shortcuts

| Shortcut | Action |
|----------|--------|
| Ctrl+Shift+P | Show / hide panel |
| Escape | Hide panel |

For global shortcuts (accessible from any application), configure your
desktop environment or window manager to run:
```bash
pipewire-controller --toggle
```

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

## Development

### Project structure

```
pipewire-controller/
├── src/pipewire_controller/
│   ├── __init__.py          # version
│   ├── __main__.py          # entry point
│   ├── config.py            # named presets, persistence
│   ├── controller.py        # application controller (wires PW ↔ UI)
│   ├── controller_config.py # controller-side preset handling
│   ├── detection.py         # PipeWire/WirePlumber/JACK detection
│   ├── friendly_names.py    # device/channel renaming
│   ├── latency.py           # signal analysis (chirp, cross-correlation)
│   ├── log.py               # structured logging
│   ├── metering.py          # Peak/RMS/LUFS analysis engine
│   ├── shortcuts.py         # keyboard shortcut abstraction
│   ├── system_ops.py        # distro detection, package install helpers
│   ├── capture/
│   │   ├── manager.py       # CaptureManager: owns all pw-record streams
│   │   ├── pipeline.py      # block reading and numpy analysis
│   │   ├── plan.py          # Stream_Plan computation and diffing
│   │   └── stream.py        # one pw-record process + reader thread
│   ├── pipewire/
│   │   ├── model.py         # AudioNode, GraphSettings, PipeWireGraph
│   │   └── pw_client.py     # pw-dump/pw-metadata/wpctl interface
│   └── ui/
│       ├── accordion.py     # collapsible section widget
│       ├── panel.py         # ControlPanel (docked/floating)
│       ├── theme.py         # dark studio color constants + stylesheets
│       ├── tray.py          # system tray icon
│       ├── components/
│       │   ├── combo_box.py
│       │   ├── flat_button.py
│       │   ├── meter_bar.py     # vertical dBFS meter bar
│       │   └── stereo_widgets.py
│       ├── dialogs/
│       │   ├── about.py
│       │   ├── config_manager.py
│       │   ├── guide.py
│       │   ├── install.py
│       │   ├── latency_wizard.py
│       │   └── system_info.py
│       └── sections/
│           ├── devices.py       # Devices / I/O section
│           ├── samplerate.py    # Sample Rate / Quantum section
│           ├── latency.py       # Latency section
│           ├── meters.py        # Input/Output meter sections
│           ├── master_meter.py  # Master/Surround meter section
│           └── config_section.py # Configuration section
├── tests/                   # pytest test suite
├── docs/
│   ├── CONTRIBUTING.md
│   └── PipewireSetupGuide.md
├── packaging/
│   ├── scripts/             # build and test scripts (see Packaging)
│   └── specs/
│       ├── pipewire-controller.desktop
│       └── pipewire-controller.spec
├── resources/icons/
├── .github/workflows/ci.yml
├── install
├── uninstall
├── Makefile
└── pyproject.toml
```

See [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) for the development workflow and
[docs/PipewireSetupGuide.md](docs/PipewireSetupGuide.md) for PipeWire setup.

### Architecture

```
UI (Qt widgets)
    ↓ signals
AppController
    ↓ calls
PipeWire services (pw_client.py)      CaptureManager (capture/)
    ↓ subprocess                          ↓ one pw-record per node
pw-dump / pw-metadata / wpctl         reader threads
                                          ↓ numpy arrays
                                      ChannelMeter / LUFSMeter
                                          ↓ snapshots
                                      UI meter widgets
```

Capture: the `CaptureManager` runs exactly one `pw-record` stream per sink or
source node (not per channel). Each stream has a reader thread that reads
fixed-size blocks of whole frames and feeds them to numpy-based analysis in
`metering.py`. When the graph changes, only streams whose node, channel count
or target changed are restarted; the others keep running.

The UI thread never performs blocking PipeWire or audio-analysis operations.

### Running tests

```bash
make test           # run test suite
make lint           # check code style
make lint-fix       # auto-fix code style
make typecheck      # run mypy
make coverage       # tests with coverage
```

### Packaging

Scripts in `packaging/scripts`:

| Script | Purpose |
|--------|---------|
| `build-tarball.sh` | Build the `.tar.gz` |
| `build-appimage.sh` | Build the AppImage |
| `build-deb.sh` | Build `.deb` packages (Debian, Ubuntu) |
| `build-fedora-rpm.sh` | Build Fedora `.rpm` and `.src.rpm` |
| `build-opensuse-rpm.sh` | Build openSUSE `.rpm` and `.src.rpm` |
| `build-arch-pkgbuild.sh` | Generate the Arch Linux PKGBUILD |
| `packages.sh` | Build all package formats |
| `test-packages.sh` | Test all built packages |
| `test-tarball.sh` | Test the tarball without Docker |

Supported formats: tar.gz, AppImage, deb, rpm (Fedora, openSUSE), Arch PKGBUILD.

```bash
make package        # build tar.gz
make package-test   # test the package (no Docker required)
make packages       # build all formats
```

---

## License

GNU General Public License v3.0 or later (GPL-3.0-or-later) — see [LICENSE](LICENSE).

## Author

Andrianos Papamarkou — [GitHub](https://github.com/apapamarkou/pipewire-controller)
