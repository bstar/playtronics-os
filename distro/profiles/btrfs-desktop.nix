{ pkgs, ... }:
{
  imports = [ ../installed.nix ];
  environment.etc."playtronics/profile".text = "btrfs-desktop";
  fileSystems."/".fsType = "btrfs";
  fileSystems."/".options = [ "compress=zstd:1" ];
}
