{ config, pkgs, ... }:
let loader = import ./boot-efi.nix { inherit pkgs; };
in {
  imports = [ ./machine.nix ];
  # Legacy clients check this path before delegating to the target generation.
  environment.etc."playtronics/grub-installer".text = "systemd-boot transition marker";
  environment.etc."playtronics/boot-installer".source = config.system.build.installBootLoader;
  environment.systemPackages = [ (import ./update-demo.nix { inherit pkgs; version = "1.1.0"; }) pkgs.nixos-rebuild (pkgs.writeShellScriptBin "playtronics" (builtins.readFile ./update.sh)) ];
  fileSystems."/".device = "/dev/disk/by-label/PTROOT";
  nix.settings.experimental-features = [ "nix-command" "flakes" ];
  fileSystems."/boot" = {
    device = "/dev/disk/by-label/PTESP";
    fsType = "vfat";
    options = [ "umask=0077" ];
  };
  system.disableInstallerTools = true;
  boot.loader.timeout = 5;
  boot.loader.grub.enable = false;
  boot.loader.systemd-boot = {
    enable = true;
    configurationLimit = 5;
    editor = false;
    extraInstallCommands = ''
      mkdir -p /boot/EFI/{BOOT,systemd}
      for dest in /boot/EFI/systemd/systemd-bootx64.efi /boot/EFI/BOOT/BOOTX64.EFI; do
        if ! cmp -s ${loader}/BOOTX64.EFI "$dest"; then
          cp ${loader}/BOOTX64.EFI "$dest.new"
          mv -f "$dest.new" "$dest"
        fi
      done
    '';
  };
  boot.loader.efi.canTouchEfiVariables = false;
}
