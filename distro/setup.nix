{ stdenvNoCC, python3, gtk3, gobject-introspection, wrapGAppsHook3, brand, greeter ? false }:
let
  python = python3.withPackages (ps: [ ps.pygobject3 ]);
  name = if greeter then "playtronics-greeter" else "playtronics-setup";
in stdenvNoCC.mkDerivation {
  inherit name;
  dontUnpack = true;
  nativeBuildInputs = [ gobject-introspection wrapGAppsHook3 ];
  buildInputs = [ gtk3 ];
  installPhase = ''
    mkdir -p $out/bin
    echo '#!${python}/bin/python3' > $out/bin/${name}
    echo 'ART = "${brand.art}"' >> $out/bin/${name}
    cat ${if greeter then ./greeter.py else ./setup.py} >> $out/bin/${name}
    chmod +x $out/bin/${name}
  '';
}
