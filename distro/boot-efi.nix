{ pkgs }:
# Build only the boot manager with upstream EFI palette options.
pkgs.systemd.overrideAttrs (old: {
  pname = "playtronics-systemd-boot";
  patches = (old.patches or []) ++ [ ./wordmark.patch ];
  mesonFlags = old.mesonFlags ++ [
    "-Defi-color-normal=lightmagenta,black"
    "-Defi-color-entry=lightgray,black"
    "-Defi-color-highlight=white,magenta"
  ];
  buildPhase = "ninja -j$NIX_BUILD_CORES src/boot/systemd-bootx64.efi";
  installPhase = ''
    install -Dm644 src/boot/systemd-bootx64.efi "$out/BOOTX64.EFI"
    mkdir -p "$debug"
    for output in ${builtins.concatStringsSep " " old.outputs}; do mkdir -p "''${!output}"; done
  '';
  doCheck = false;
  doInstallCheck = false;
  dontFixup = true;
})
