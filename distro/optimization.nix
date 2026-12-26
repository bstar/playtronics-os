{ config, pkgs, lib, live, ... }:
let
  kernels = {
    stable = pkgs.linuxPackages;
    zen = pkgs.linuxPackages_zen;
    lts = pkgs.linuxPackages_6_12;
    latest = pkgs.linuxPackages_latest;
  };
  channel = config.playtronics.kernel;
  python = pkgs.python3.withPackages (ps: [ ps.pygobject3 ]);
  app = pkgs.stdenvNoCC.mkDerivation {
    name = "playtronics-optimization";
    dontUnpack = true;
    nativeBuildInputs = [ pkgs.gobject-introspection pkgs.wrapGAppsHook3 ];
    buildInputs = [ pkgs.gtk3 ];
    installPhase = ''
      mkdir -p $out/bin
      echo '#!${python}/bin/python3' >$out/bin/playtronics-optimization
      cat ${./optimization.py} >>$out/bin/playtronics-optimization
      chmod +x $out/bin/playtronics-optimization
      echo '#!${pkgs.runtimeShell}' >$out/bin/pt-game
      echo 'exec "${pkgs.python3}/bin/python3" "${./optimization.py}" --game "$@"' >>$out/bin/pt-game
      chmod +x $out/bin/pt-game
    '';
  };
in {
  options.playtronics.kernel = lib.mkOption {
    type = lib.types.enum (builtins.attrNames kernels);
    default = "stable";
  };
  config = {
    boot.kernelPackages = kernels.${channel};
    environment.etc."playtronics/ribbon.png".source = (import ./brand { inherit pkgs; }).art + "/ribbon.png";
    environment.etc."playtronics/kernel".text = channel;
    environment.etc."playtronics/kernels.json".text =
      builtins.toJSON (lib.mapAttrs (_: k: k.kernel.version) kernels);
    programs.gamemode.enable = true;
    # Only the active local administrator may request a temporary CPU policy.
    # Never grant direct GPU clock control or system-wide tuning permissions.
    security.polkit.extraConfig = lib.mkIf (!live) ''
      polkit.addRule(function(action, subject) {
        if (action.id == "com.feralinteractive.GameMode.governor-helper" &&
            subject.active && subject.local && subject.isInGroup("wheel"))
          return polkit.Result.YES;
      });
    '';
    programs.gamescope.enable = true;
    environment.systemPackages = with pkgs; [
      app mangohud vulkan-tools mesa-demos
      (makeDesktopItem {
        name = "playtronics-optimization";
        desktopName = "Optimization";
        exec = "playtronics-optimization";
        icon = "preferences-system";
        categories = [ "Settings" "Game" ];
      })
    ];
  };
}
