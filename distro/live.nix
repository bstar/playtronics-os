{ pkgs, lib, modulesPath, targets, source, ... }:
let
  brand = import ./brand { inherit pkgs; };
  install = pkgs.writeShellScriptBin "playtronics-install" ''
    export PATH=${lib.makeBinPath (with pkgs; [ coreutils curl util-linux gptfdisk dosfstools e2fsprogs btrfs-progs systemd gnugrep gawk ])}:/run/current-system/sw/bin
    export SOURCE=${source}
    select_target() {
      case "$1" in
        ${lib.concatStringsSep "\n" (lib.mapAttrsToList (key: path: "${key}) TARGET=${path} ;;") targets)}
        *) exit 2 ;;
      esac
    }
    ${builtins.readFile ./install.sh}
  '';
in {
  imports = [ ./iso-boot.nix ];
  isoImage = {
    grubTheme = null;
    splashImage = brand.bios;
    syslinuxTheme = ''
      MENU RESOLUTION 800 600
      MENU CLEAR
      MENU ROWS 7
      MENU MARGIN 18
      MENU VSHIFT 11
      MENU COLOR BORDER 30;44 #00000000 #00000000 none
      MENU COLOR SCREEN 37;40 #ffe2e8ff #00000000 none
      MENU COLOR UNSEL 37;40 #ffbdc8d9 #00000000 none
      MENU COLOR SEL 1;37;40 #ffff92d6 #ff3e283c none
      MENU COLOR TIMEOUT 37;40 #ffff92d6 #00000000 none
      MENU COLOR TIMEOUT_MSG 37;40 #ffbdc8d9 #00000000 none
    '';
    prependToMenuLabel = "Start ";
    appendToMenuLabel = "";
    makeEfiBootable = true;
    makeUsbBootable = true;
    volumeID = "PTLIVE";
    squashfsCompression = "zstd -Xcompression-level 6";
    storeContents = builtins.attrValues targets;
  };
  system.nixos.label = "Live";
  image.baseName = lib.mkForce "playtronics-amd64-preview";
  boot.loader.timeout = lib.mkForce 3;
  boot.supportedFilesystems = [ "ext4" "vfat" "btrfs" ];
  users.users.live.extraGroups = [ "systemd-journal" ];
  security.pam.services.login.allowNullPassword = true;
  services.getty.autologinUser = "live";
  environment.etc."playtronics-live".text = "preview";
  environment.etc."playtronics-reserved-users".source = "${targets.ext4-desktop}/etc/playtronics/reserved-users";
  environment.systemPackages = [
    install
    (pkgs.callPackage ./setup.nix { inherit brand; })
    (pkgs.makeDesktopItem {
      name = "org.playtronics.Setup";
      desktopName = "Install Playtronics";
      exec = "playtronics-setup";
      icon = "drive-harddisk";
    })
  ];
  security.sudo.extraRules = [{
    users = [ "live" ];
    commands = [{
      command = "/run/current-system/sw/bin/playtronics-install";
      options = [ "NOPASSWD" ];
    }];
  }];
}
