{ pkgs, version }:
let
  python = pkgs.python3.withPackages (ps: [ ps.pygobject3 ]);
in pkgs.stdenvNoCC.mkDerivation {
  pname = "playtronics-update-demo";
  inherit version;
  dontUnpack = true;
  nativeBuildInputs = [ pkgs.gobject-introspection pkgs.wrapGAppsHook3 ];
  buildInputs = [ pkgs.gtk3 ];
  installPhase = ''
    mkdir -p $out/bin $out/share/applications
    cat >$out/bin/playtronics-demo <<'PY'
#!${python}/bin/python3
import sys
version = "${version}"
if sys.argv[1:] == ["--version"]:
    print(version)
    sys.exit()
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk
window = Gtk.Window(title="PLAYTRONICS • Update Demo")
window.set_default_size(460, 240)
window.connect("destroy", Gtk.main_quit)
css = Gtk.CssProvider()
accent = "#ff92d6" if version == "1.0.0" else "#74f1b9"
css.load_from_data(("window { background: #191d24; } label { color: " + accent + "; }").encode())
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 600)
label = Gtk.Label()
label.set_justify(Gtk.Justification.CENTER)
label.set_markup('<b>PLAYTRONICS    /    UPDATE DEMO</b>\n\n<span size="36000"><b>' + version + '</b></span>\n\n' + ("Original installation" if version == "1.0.0" else "Updated application"))
window.add(label)
window.show_all()
Gtk.main()
PY
    chmod +x $out/bin/playtronics-demo
    cat >$out/share/applications/playtronics-demo.desktop <<EOF2
[Desktop Entry]
Type=Application
Name=Playtronics Update Demo
Exec=playtronics-demo
Icon=system-software-update
Categories=Utility;
EOF2
  '';
}
