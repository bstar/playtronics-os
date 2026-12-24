{ config, pkgs, lib, ... }:
{
  # NixOS still manages service identities. The installer creates the human
  # account in the target's mutable account database.
  users.mutableUsers = true;
  environment.etc."playtronics/reserved-users".text =
    lib.concatStringsSep "\n" (builtins.attrNames config.users.users) + "\n";
  system.activationScripts.preservePreviewOwner = {
    deps = [ "specialfs" ];
    text = ''
      declared=/var/lib/nixos/declarative-users
      if [ -f "$declared" ] && grep -qw owner "$declared" && grep -q '^owner:' /etc/passwd; then
        # The pinned update-users-groups.pl deletes previously declared users
        # and their supplementary group memberships unless released first.
        ${pkgs.gnused}/bin/sed -i -E 's/(^| )owner( |$)/ /g' "$declared"
      fi
    '';
  };
  system.activationScripts.users.deps = [ "preservePreviewOwner" ];
  networking.hostName = "";
  system.name = "playtronics";
  time.timeZone = null;
  i18n.imperativeLocale = true;
  i18n.extraLocales = map (name: name + ".UTF-8/UTF-8")
    [ "en_GB" "de_DE" "es_ES" "fr_FR" "it_IT" "pt_BR" ];
}
