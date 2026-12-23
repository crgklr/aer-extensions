%global extdir %{_datadir}/nautilus-python/extensions

Name:           aer-extensions
Version:        %{app_version}
Release:        1%{?dist}
Summary:        Column view and split view for GNOME Files
License:        GPL-3.0-or-later
URL:            https://github.com/aersuite/aer-extensions
BuildArch:      noarch

%description
Column view and split view for GNOME Files.

%package -n nautilus-aer-engine
Summary:        Shared engine of Nautilus Pillars and Nautilus Split
# Works from inside Files, so it asks for the release it was tested with or newer.
Requires:       nautilus >= 50
Requires:       nautilus-python
Requires:       python3-gobject-base
Requires:       gtk4
Requires:       libadwaita

%description -n nautilus-aer-engine
The code that Nautilus Pillars and Nautilus Split share. It does nothing on
its own.

%package -n nautilus-pillars
Summary:        Column view with a preview for GNOME Files
Requires:       nautilus-aer-engine = %{version}-%{release}
# Photo, PDF and media details in the preview.
Recommends:     libgexiv2
Recommends:     poppler-glib
Recommends:     gstreamer1-plugins-base

%description -n nautilus-pillars
Adds a column view to GNOME Files. Each folder opens in the next column, and a
selected file shows a preview with its details. Press Ctrl+3 or use the toolbar
button. Restart Files after installing: nautilus -q

%package -n nautilus-split
Summary:        Split view for GNOME Files
Requires:       nautilus-aer-engine = %{version}-%{release}

%description -n nautilus-split
Shows two folders side by side in one GNOME Files window. Press F3 or use the
toolbar button. Restart Files after installing: nautilus -q

%install
install -d %{buildroot}%{extdir}
install -pm 644 %{source_dir}/nautilus_aer_engine.py %{source_dir}/nautilus_pillars.py \
    %{source_dir}/nautilus_split.py %{buildroot}%{extdir}/
install -Dpm 644 %{source_dir}/LICENSE %{buildroot}%{_licensedir}/nautilus-aer-engine/LICENSE

%files -n nautilus-aer-engine
%license %{_licensedir}/nautilus-aer-engine/LICENSE
%{extdir}/nautilus_aer_engine.py

%files -n nautilus-pillars
%{extdir}/nautilus_pillars.py

%files -n nautilus-split
%{extdir}/nautilus_split.py
