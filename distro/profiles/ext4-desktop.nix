{ pkgs, ... }:
{
  imports = [ ../installed.nix ];
  environment.etc."playtronics/profile".text = "ext4-desktop";
  fileSystems."/".fsType = "ext4";
}
