{ pkgs, lib, ... }:
let
  src = ./sources/starwm;
  python = pkgs.python3.withPackages (p: [ p.pygobject3 p.pycairo p.dbus-python ]);
  panels = pkgs.runCommand "playtronics-panels" {
    nativeBuildInputs = [ pkgs.makeWrapper pkgs.gobject-introspection ];
    buildInputs = with pkgs; [ gtk3 gtk4 webkitgtk_4_1 libsoup_3 libsecret networkmanager ];
  } ''
    mkdir -p $out/{bin,share,fonts}
    cp ${src}/fonts/IBMPlex*.ttf $out/fonts/
    cp -r ${src}/share/{starmail,starweather,applemusic,startwitter,whatsapp} $out/share/
    for app in starmail starweather starconnections starvpn; do
      substitute ${src}/bin/$app $out/bin/$app --replace-fail /usr/bin/python3 ${python}/bin/python3
      chmod +x $out/bin/$app
      wrapProgram $out/bin/$app --prefix GI_TYPELIB_PATH : "$GI_TYPELIB_PATH" \
        --prefix GIO_EXTRA_MODULES : ${pkgs.glib-networking}/lib/gio/modules \
        --prefix LD_LIBRARY_PATH : ${lib.makeLibraryPath [ pkgs.fontconfig ]} \
        --prefix XDG_DATA_DIRS : "$GSETTINGS_SCHEMAS_PATH"
    done
    # Resolve the VPN transfer backend from this release, even offline.
    sed -i '/^                "nix",$/,/^                "-c",$/c\                "${pkgs.coreutils}/bin/env", "PATH=${lib.makeBinPath [ pkgs.wireguard-tools pkgs.transmission_4 pkgs.iproute2 pkgs.util-linux pkgs.coreutils ]}:/run/current-system/sw/bin",' $out/bin/.starvpn-wrapped
    ! grep -F 'nixpkgs#' $out/bin/.starvpn-wrapped
    cp ${src}/bin/{applemusic,startwitter,whatsapp,starshot} $out/bin/
    for app in applemusic startwitter whatsapp; do
      wrapProgram $out/bin/$app --prefix PATH : ${lib.makeBinPath [ pkgs.chromium ]}
    done
  '';
in {
  services.gnome.gnome-keyring.enable = true;
  security.pam.services.greetd.enableGnomeKeyring = true;
  hardware.bluetooth.enable = true;
  environment.systemPackages = [ panels pkgs.openssh pkgs.bluez ];
}
