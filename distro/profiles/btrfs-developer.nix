{ pkgs, devFleet, ... }:
{
  imports = [ ../installed.nix ];
  environment.etc."playtronics/profile".text = "btrfs-developer";
  fileSystems."/".fsType = "btrfs";
  fileSystems."/".options = [ "compress=zstd:1" ];
  environment.systemPackages = with pkgs; [ git gnumake gcc devFleet.starflux devFleet.starscreen ];
}
