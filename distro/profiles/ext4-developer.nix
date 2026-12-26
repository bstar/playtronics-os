{ pkgs, devFleet, ... }:
{
  imports = [ ../installed.nix ];
  environment.etc."playtronics/profile".text = "ext4-developer";
  fileSystems."/".fsType = "ext4";
  environment.systemPackages = with pkgs; [ git gnumake gcc devFleet.starflux devFleet.starscreen ];
}
