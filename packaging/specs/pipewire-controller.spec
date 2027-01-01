Name:           pipewire-controller
Version:        2.1.0
Release:        1%{?dist}
Summary:        PipeWire Audio Control Center — DAW Companion for Linux

License:        GPL-3.0-or-later
URL:            https://github.com/apapamarkou/pipewire-controller
Source0:        %{name}-%{version}.tar.gz

BuildArch:      noarch
BuildRequires:  python3-pip
Requires:       python3 >= 3.10
Requires:       python3-pyqt6 >= 6.4
Requires:       python3-numpy >= 1.24
Requires:       pipewire
Requires:       wireplumber

%description
PipeWire Audio Control Center is a professional Linux desktop application
for controlling and monitoring PipeWire, designed for DAW and audio-production
workflows. Features include device management, sample rate and quantum control,
real-time level metering, LUFS metering, latency measurement, and named
configuration presets.

%prep
%autosetup

%build
# wheel is pre-built and injected via /wheels/ by the build script

%install
python3 -m pip install --no-build-isolation --root=%{buildroot} --prefix=%{_prefix} .
install -Dm644 resources/icons/pipewire-controller.png \
    %{buildroot}%{_datadir}/icons/hicolor/512x512/apps/pipewire-controller.png
install -Dm644 resources/icons/pipewire-controller.dark.png \
    %{buildroot}%{_datadir}/icons/hicolor/128x128/apps/pipewire-controller.dark.png
install -Dm644 resources/icons/pipewire-controller.light.png \
    %{buildroot}%{_datadir}/icons/hicolor/128x128/apps/pipewire-controller.light.png
install -Dm644 packaging/specs/pipewire-controller.desktop \
    %{buildroot}%{_datadir}/applications/pipewire-controller.desktop
install -Dm644 LICENSE \
    %{buildroot}%{_datadir}/licenses/%{name}/LICENSE

%post
update-desktop-database %{_datadir}/applications &>/dev/null || :
gtk-update-icon-cache -f -t %{_datadir}/icons/hicolor &>/dev/null || :

%postun
update-desktop-database %{_datadir}/applications &>/dev/null || :
gtk-update-icon-cache -f -t %{_datadir}/icons/hicolor &>/dev/null || :

%files
%license LICENSE
%doc README.md
%{_bindir}/pipewire-controller
%{python3_sitelib}/pipewire_controller/
%{python3_sitelib}/pipewire_controller-*.dist-info/
%{_datadir}/icons/hicolor/512x512/apps/pipewire-controller.png
%{_datadir}/icons/hicolor/128x128/apps/pipewire-controller.dark.png
%{_datadir}/icons/hicolor/128x128/apps/pipewire-controller.light.png
%{_datadir}/applications/pipewire-controller.desktop

%changelog
* Fri Jan 01 2027 Andrianos Papamarkou <andrianos@example.com> - 2.1.0-1
- Capture meters only while the panel is open and their section is expanded
- Save section expanded/collapsed state as soon as it changes

* Wed Jan 01 2025 Andrianos Papamarkou <andrianos@example.com> - 2.0.0-1
- Initial RPM release
