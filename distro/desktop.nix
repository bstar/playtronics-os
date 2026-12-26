{ config, pkgs, lib, fleet, live, ... }:
let
  brand = import ./brand { inherit pkgs; };
  welcome = pkgs.callPackage ./setup.nix { inherit brand; greeter = true; };
  localSettings = lib.optionalString (!live) ''
    if [ -r /etc/vconsole.conf ]; then
      layout=$(${pkgs.gnused}/bin/sed -n 's/^XKBLAYOUT=\([a-z][a-z]\)$/\1/p' /etc/vconsole.conf)
      if [ -n "$layout" ]; then export XKB_DEFAULT_LAYOUT="$layout"; fi
    fi
    if [ -r /etc/locale.conf ]; then
      lang=$(${pkgs.gnused}/bin/sed -n 's/^LANG=\([a-zA-Z0-9_.-]*\)$/\1/p' /etc/locale.conf)
      if [ -n "$lang" ]; then export LANG="$lang"; fi
    fi
  '';
  login = pkgs.writeShellScript "start-greeter" ''
    ${localSettings}
    export XKB_CONFIG_ROOT=${pkgs.xkeyboard_config}/share/X11/xkb
    export WLR_RENDERER=pixman LIBSEAT_BACKEND=logind GTK_THEME=Adwaita:dark
    account=${if live then "live" else "owner"}
    ${lib.optionalString (!live) ''
      if [ -r /etc/playtronics-account ]; then read -r account </etc/playtronics-account; fi
    ''}
    exec ${pkgs.systemd}/bin/systemd-cat -t playtronics-greeter -- ${pkgs.cage}/bin/cage -s -- ${welcome}/bin/playtronics-greeter ${session} "$account"
  '';
  # PORT stays open on a disconnected relay. Only picker windows should
  # close when their private FOLD controller finishes.
  relay = pkgs.writeShellScriptBin "starfold" ''
    echo "$$" > "$PT_PICKER_DIR/relay"
    exec ${fleet.starfold}/bin/starfold "$@"
  '';
  picker = pkgs.writeShellScript "fold-picker" (''
    export PATH=${relay}/bin:/run/current-system/sw/bin
  '' + builtins.readFile ./picker.sh);
  ampNative = pkgs.writeShellScriptBin "staramp-native" ''
    exec ${fleet.staramp}/bin/staramp native "$@"
  '';
  amp = lib.hiPrio (pkgs.writeShellScriptBin "staramp" ''
    if [[ -n "$WAYLAND_DISPLAY" && $# == 0 ]]; then
      exec ${ampNative}/bin/staramp-native
    fi
    exec ${fleet.staramp}/bin/staramp "$@"
  '');
  fold = lib.hiPrio (pkgs.writeShellScriptBin "starfold" ''
    if [[ -n "$WAYLAND_DISPLAY" ]] && { [[ $# == 0 ]] || [[ $# == 1 && -d "$1" ]]; }; then
      exec ${fleet.starport}/bin/starport fold --standalone "$@"
    fi
    exec ${fleet.starfold}/bin/starfold "$@"
  '');
  session = pkgs.writeShellScript "playtronics-session" ''
    export XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=Playtronics
    export TERMINAL=starport LIBSEAT_BACKEND=logind
    export PATH=/run/wrappers/bin:/run/current-system/sw/bin:$PATH
    ${localSettings}
    export XKB_CONFIG_ROOT=${pkgs.xkeyboard_config}/share/X11/xkb
    export XCURSOR_PATH=/run/current-system/sw/share/icons
    mkdir -p ~/.config/starwm/playtronics ~/.local/state/starwm
    test -e ~/.local/state/starwm/scheme || echo playtronics > ~/.local/state/starwm/scheme
    test -e ~/.config/starwm/playtronics/config || install -m 0644 ${pkgs.writeText "desktop-defaults" ''
      palette = plum
      campfire = ${if config.playtronics.modules.campfire.enable then "on" else "off"}
      terminal = starport
      dock TERM = starport
      dock FOLD = starport fold --standalone
      ${lib.optionalString (!live) "dock AMP = staramp-native"}
      ${lib.optionalString live "dock INSTALL = playtronics-setup"}
    ''} ~/.config/starwm/playtronics/config
    if [ -f /etc/playtronics-campfire ] && [ ! -e ~/.config/starwm/playtronics/.initialized ]; then
      sed -i 's/^campfire = off$/campfire = on/' ~/.config/starwm/playtronics/config
      touch ~/.config/starwm/playtronics/.initialized
    fi
    mkdir -p ~/.local/state/starwm/playtronics
    docks=~/.local/state/starwm/playtronics/docks
    if [ ! -e "$docks" ]; then
      install -m 0600 ${./panel-defaults} "$docks"
      ${lib.optionalString (!live) "printf 'staramp\\tright\\t730\\t0\\thidden\\tstaramp-native --dock\\n' >> \"$docks\""}
    fi
    # STAR/WM stores ten workspace themes for each of sixteen outputs.
    # glow131111 enables Full chart and retains the four default timing and intensity controls.
    test -e ~/.local/state/starwm/playtronics/workspace-themes || install -m 0644 ${pkgs.writeText "workspace-themes" ("0\n" + lib.concatStrings
      (lib.replicate 160 "playtronics - floating Arcade neutral graphite Solid 40 rainbow glow131111\n"))} ~/.local/state/starwm/playtronics/workspace-themes
    mkdir -p ~/.config/xdg-desktop-portal-termfilechooser
    cp -n ${pkgs.writeText "picker-config" ''
      [filechooser]
      cmd=${picker}
      default_dir=$HOME
      open_mode=suggested
      save_mode=suggested
      create_help_file=0
    ''} ~/.config/xdg-desktop-portal-termfilechooser/config
    export LD_LIBRARY_PATH=${pkgs.libglvnd}/lib
    exec ${pkgs.systemd}/bin/systemd-cat -t playtronics-desktop -- ${fleet.starwm}/bin/starwm session --screen
  '';
  soundPython = pkgs.python3.withPackages (p: [ p.pyside6 ]);
  sound = pkgs.runCommand "starsound" {
    nativeBuildInputs = [ pkgs.qt6.wrapQtAppsHook ];
    buildInputs = [ pkgs.qt6.qtwayland ];
  } ''
    mkdir -p $out/bin
    cp -r ${./sources/starwm/sound} $out/sound
    chmod u+w $out/sound/audio.py
    substituteInPlace $out/sound/audio.py --replace-fail /usr/bin/pipewire ${pkgs.pipewire}/bin/pipewire
    substitute ${./sources/starwm/bin/starsound} $out/bin/starsound \
      --replace-fail /usr/bin/python3 ${soundPython}/bin/python3
    chmod +x $out/bin/starsound
    patchShebangs $out/bin
    wrapQtApp $out/bin/starsound
  '';
  entry = name: title: exec: mimeTypes: lib.hiPrio (pkgs.makeDesktopItem {
    inherit name exec mimeTypes;
    desktopName = title;
    icon = name;
  });
in {
  imports = [ ./campfire.nix ./optimization.nix ./panels.nix ];
  environment.etc."playtronics/fleet-version".source = ./fleet-version;
  environment.etc."playtronics/newsprint.toml".source = ./sources/starwm/share/playtronics/newsprint.toml;
  system.stateVersion = "26.11";
  system.nixos = { distroName = "Playtronics"; distroId = "playtronics"; };
  services.getty.helpLine = lib.mkForce "Playtronics   /   Ctrl+Alt+F1 returns to the desktop";
  networking.hostName = lib.mkIf live "playtronics";
  networking.networkmanager.enable = true;
  networking.firewall.enable = true;
  hardware.enableRedistributableFirmware = true;
  hardware.cpu.amd.updateMicrocode = true;
  hardware.graphics.enable = true;
  # The live installer and every installed profile support X11 on first login.
  hardware.graphics.enable32Bit = true;
  systemd.tmpfiles.rules = [ "d /tmp/.X11-unix 1777 root root -" ];
  boot.initrd.availableKernelModules = [ "amdgpu" "virtio_gpu" "virtio_pci" "virtio_blk" "virtio_scsi" "nvme" "ahci" "xhci_pci" "usbhid" "usb_storage" "sd_mod" "sr_mod" ];
  boot.plymouth = {
    enable = true;
    theme = "playtronics";
    themePackages = [ brand.plymouth ];
    logo = "${brand.art}/logo.png";
  };
  boot.initrd.kernelModules = [ "virtio_gpu" "amdgpu" ];
  boot.consoleLogLevel = 3;
  boot.kernelParams = [
    "console=ttyS0,115200" "console=tty0" "quiet" "plymouth.ignore-serial-consoles"
    "rd.systemd.show_status=auto" "systemd.show_status=auto" "udev.log_level=3"
  ];
  security.rtkit.enable = true;
  security.polkit.enable = true;
  services.pipewire = { enable = true; alsa.enable = true; pulse.enable = true; wireplumber.enable = true; };
  services.dbus.enable = true;
  services.udisks2.enable = true;
  services.greetd = {
    enable = true;
    useTextGreeter = false;
    settings.default_session = {
      user = "greeter";
      command = "${login}";
    };
  };
  users.users.live = lib.mkIf live {
    isNormalUser = true;
    extraGroups = [ "networkmanager" ];
    initialHashedPassword = "";
  };
  fonts.packages = with pkgs; [ dejavu_fonts noto-fonts-color-emoji ];
  environment.systemPackages = (builtins.attrValues fleet) ++ (with pkgs; [
    xwayland xwayland-satellite
    ampNative amp fold sound pipewire pulseaudio dbus wl-clipboard xdg-utils shared-mime-info
    adwaita-icon-theme alsa-utils wayland-utils
    (entry "starport" "STAR/PORT" "starport" [])
    (entry "starfold" "STAR/FOLD" "starport fold --standalone %f" [ "inode/directory" ])
    (entry "staramp" "STAR/AMP" "staramp-native" [])
  ]);
  environment.pathsToLink = [ "/share/icons" "/share/applications" ];
  xdg.portal = {
    enable = true;
    extraPortals = [ (pkgs.xdg-desktop-portal-termfilechooser.overrideAttrs (old: {
      patches = (old.patches or []) ++ [ ./portal.patch ];
    })) ];
    config.common."org.freedesktop.impl.portal.FileChooser" = [ "termfilechooser" ];
  };
  xdg.mime.enable = true;
  xdg.mime.defaultApplications."inode/directory" = "starfold.desktop";
  documentation.enable = false;
  programs.command-not-found.enable = false;
}
