{ config, lib, pkgs, modulesPath, utils, ... }@args:
let
  upstream = import (modulesPath + "/installer/cd-dvd/iso-image.nix") args;
  base = upstream.config;
  loader = import ./boot-efi.nix { inherit pkgs; };
  kernel = "${config.boot.kernelPackages.kernel}/${config.system.boot.loader.kernelFile}";
  initrd = "${config.system.build.initialRamdisk}/${config.system.boot.loader.initrdFile}";
  esp = pkgs.runCommand "playtronics-live-esp.img" {
    nativeBuildInputs = [ pkgs.dosfstools pkgs.mtools ];
  } ''
    mkdir -p tree/EFI/BOOT tree/loader/entries
    cp ${loader}/BOOTX64.EFI tree/EFI/BOOT/
    cp ${kernel} tree/linux
    cp ${initrd} tree/initrd
    printf 'timeout 5\neditor no\nauto-entries no\nauto-firmware no\n' >tree/loader/loader.conf
    cat >tree/loader/entries/playtronics.conf <<ENTRY
    title Start PLAYTRONICS Live
    linux /linux
    initrd /initrd
    options init=${config.system.build.toplevel}/init ${toString config.boot.kernelParams}
    ENTRY
    truncate -s "$(( $(du -sm tree | cut -f1) + 16 ))M" "$out"
    mkfs.fat --invariant -F 32 "$out"
    find tree -exec touch -d @946684800 {} +
    mcopy -spm -i "$out" tree/* ::/
  '';
in upstream // {
  # Preserve nixpkgs' hybrid USB and BIOS layout. Replace only its UEFI payload.
  config = lib.recursiveUpdate base {
    environment.systemPackages = lib.optional config.isoImage.makeBiosBootable pkgs.syslinux;
    system.extraDependencies = [];
    isoImage.contents = builtins.filter (item: !(lib.hasPrefix "/EFI" item.target)
      && item.target != "/boot/efi.img") base.isoImage.contents
      ++ [ { source = esp; target = "/boot/efi.img"; } ];
  };
}
