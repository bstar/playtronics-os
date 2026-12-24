{ lib, ... }:
{
  options.playtronics.modules.campfire.enable =
    lib.mkEnableOption "the bundled Campfire reader on the panel for new profiles";
}
