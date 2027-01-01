# Release Notes

## v2.1.0 — Lower CPU use

### Changes

- **Meters run only when you can see them.** Audio is captured only while the panel is open and the matching meter section is expanded. With the panel closed, no meter capture processes run. Before, all meters ran continuously, which one user measured at 20% of a CPU thread (Intel i7-10870H).
- **Less processing with Master Meter collapsed.** LUFS and stereo analysis run only while Master Meter is expanded.
- **Section state is saved immediately.** Expanded and collapsed sections are written to the configuration on each click, not only when you quit.

### Behaviour to be aware of

While a meter is not running it records nothing. Clips and peaks during that time are not detected, and LUFS-I does not include that audio.

### Packages included

Every package installs the same application, with `PyQt6` (>= 6.4) and `numpy` (>= 1.24) as Python dependencies. PipeWire and WirePlumber must be present on the system. Python 3.10 or newer is required.

| Package | File | Target |
|---------|------|--------|
| Debian | `pipewire-controller_2.1.0_all~13.deb` | Debian 13 |
| Ubuntu | `pipewire-controller_2.1.0_all~26.04.deb` | Ubuntu 26.04 (24.04 is also configured as a build target) |
| Fedora RPM | `pipewire-controller-2.1.0-1.fc44.noarch.rpm`, `...fc45.noarch.rpm`, and matching `.src.rpm` | Fedora 44 and 45 |
| openSUSE RPM | `pipewire-controller-2.1.0-1.opensusetumbleweed.noarch.rpm` and `.src.rpm` | openSUSE Tumbleweed |
| AppImage | `PipeWireController-2.1.0-x86_64.AppImage` | Any x86_64 distribution, no installation needed |
| Tarball | `pipewire-controller-2.1.0-linux.tar.gz` | Manual or generic installation |
| Python wheel / sdist | built with `hatchling` | `pip` installs, which provide the `pipewire-controller` command |

### Upgrading from v2.0.0

Install the new package or re-run the one-command installer. Your configuration is kept.

---

## v2.0.0 — Complete Makeover

v2.0.0 is a ground-up rewrite of PipeWire Controller. The codebase was restructured, the UI was rebuilt, and the project now ships native packages for several distributions.

### Highlights

- **New architecture.** The v1.0.0 layout (`core/`, `engine.py`, `ui/dialogs.py`, `utils/`) was replaced with focused modules: `pipewire/` (client and model), `capture/` (metering pipeline), `ui/` (panel, accordion, sections, components, dialogs), plus `controller`, `latency`, `metering`, `detection`, `friendly_names` and `shortcuts`.
- **New panel UI.** A dark studio theme with a docked or floating panel, accordion sections and tooltips. The panel layout and accordion state are saved.
- **Device / I/O management.** Discover inputs and outputs, set defaults, and control volume and mute. Devices and channels can have friendly names.
- **Sample rate and quantum control.** Force or Auto mode via `clock.force-rate` and `clock.force-quantum`. Each device shows ✓ Native, ⚠ Resampling or ? Unknown.
- **Latency tools.** Shows configured period, estimated graph latency and measured round-trip latency. A software round-trip measurement uses cross-correlation, with a latency wizard dialog.
- **Metering.**
  - Input and output Peak/RMS meters with peak hold, over detection and clear.
  - Master/surround meter for Mono, Stereo, 2.1, Quadro, 5.1, 7.1 and Custom layouts.
  - LUFS-M, LUFS-S and LUFS-I per ITU-R BS.1770-4.
  - Stereo phase correlation meter and goniometer.
- **Named configurations.** Save, load, edit and delete presets, and enable autoload on startup from a button at the top of the panel. Presets now also store channel renames, master channel mapping and more panel elements.
- **System Status utility.** Shows the state of the audio system and can install and configure missing components automatically.
- **Desktop integration.** Single-instance behaviour, `pipewire-controller --toggle` to show or hide the panel from a keyboard shortcut, autostart, and a dark/light tray icon toggle.
- **Installers.** A one-command installer that detects your distribution, plus an `uninstall` script (`--wipe` also removes configuration).
- **Tooling.** Tests for the logic and a UI smoke test, stricter CI (lint, types, tests), a publish workflow, and the oversized modules split up. Dead code was removed, exception handling was improved, and the old documentation was deleted.

### Fixes since v1.0.0

- Meter display and force/auto behaviour.
- Buttons and indicators.
- Panel and node bugs.
- `pw-record` invocation.
- Information shown in System Status.
- The System dialog blocking on XFCE.
- Ubuntu and Fedora installation, including the Fedora package name.
- Local install launcher and the dark/light icon switch.
- Icon packaging and the AppImage build on Ubuntu.

### Packages included

Every package installs the same application, with `PyQt6` (>= 6.4) and `numpy` (>= 1.24) as Python dependencies. PipeWire and WirePlumber must be present on the system. Python 3.10 or newer is required.

| Package | File | Target |
|---------|------|--------|
| Debian | `pipewire-controller_2.0.0_all~13.deb` | Debian 13 |
| Ubuntu | `pipewire-controller_2.0.0_all~26.04.deb` | Ubuntu 26.04 (24.04 is also configured as a build target) |
| Fedora RPM | `pipewire-controller-2.0.0-1.fc44.noarch.rpm`, `...fc45.noarch.rpm`, and matching `.src.rpm` | Fedora 44 and 45 |
| openSUSE RPM | `pipewire-controller-2.0.0-1.opensusetumbleweed.noarch.rpm` and `.src.rpm` | openSUSE Tumbleweed |
| AppImage | `PipeWireController-2.0.0-x86_64.AppImage` | Any x86_64 distribution, no installation needed |
| Tarball | `pipewire-controller-2.0.0-linux.tar.gz` | Manual or generic installation |
| Python wheel / sdist | built with `hatchling` | `pip` installs, which provide the `pipewire-controller` command |

### Upgrading from v1.0.0

- Install a package for your distribution, or re-run the one-command installer.
- Configuration is stored in `~/.config/pipewire-controller/config.json`.
- The internal Python module layout changed. Code that imported v1.0.0 modules such as `engine` or `core.pipewire` must be updated.

---

## v1.0.0

Initial public release: system tray application with basic PipeWire control (`core/`, `engine.py`, `ui/`, `utils/`).
