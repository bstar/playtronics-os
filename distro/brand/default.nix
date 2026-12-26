{ pkgs }:
let
  art = pkgs.runCommand "playtronics-art" { nativeBuildInputs = [ pkgs.librsvg ]; } ''
    mkdir -p $out
    bash ${./lockup.sh} ${./ribbon.svg} ${./wordmark.svg} > $out/lockup.svg
    rsvg-convert -w 360 -o $out/logo.png $out/lockup.svg
    rsvg-convert -w 40 -o $out/ribbon.png ${./ribbon.svg}
    rsvg-convert -o $out/wordmark.png $out/lockup.svg
    rsvg-convert -o $out/arcade.png ${./arcade.svg}
    echo '<svg xmlns="http://www.w3.org/2000/svg" width="34" height="4"><rect width="34" height="4" rx="2" fill="#ff92d6"/></svg>' | rsvg-convert -o $out/light.png
  '';
in rec {
  inherit art;
  bios = pkgs.runCommand "playtronics-bios.png" { nativeBuildInputs = [ pkgs.librsvg ]; } ''
    {
      echo '<svg xmlns="http://www.w3.org/2000/svg" width="800" height="600"><rect width="800" height="600" fill="#12151a"/>'
      sed 's/width="1200" height="212"/x="220" y="80" width="360" height="64"/' ${art}/lockup.svg
      echo '</svg>'
    } | rsvg-convert -o "$out"
  '';
  grub = pkgs.runCommand "playtronics-grub" { nativeBuildInputs = [ pkgs.grub2_efi pkgs.librsvg ]; } ''
    mkdir -p $out
    cp ${art}/logo.png $out/
    grub-mkfont -s 23 -r 0x20-0x7e -o "$out/plex.pf2" ${../sources/starwm/fonts/IBMPlexSans-Medium.ttf}
    cp ${../sources/starwm/fonts/IBMPlex-OFL.txt} "$out/OFL.txt"
    echo '<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12"><rect width="12" height="12" fill="#3e283c"/></svg>' | rsvg-convert -o "$out/active_c.png"
    cp ${./theme.txt} $out/theme.txt
  '';
  installedGrub = pkgs.runCommand "playtronics-installed-grub" {} ''
    mkdir -p $out
    cp ${grub}/* $out/
    cp -f ${./installed-theme.txt} "$out/theme.txt"
  '';
  plymouth = pkgs.runCommand "playtronics-plymouth" {} ''
    dir=$out/share/plymouth/themes/playtronics
    mkdir -p "$dir"
    cp ${art}/{logo,light}.png "$dir/"
    cp ${./splash.script} "$dir/splash.script"
    cat >"$dir/playtronics.plymouth" <<EOF
    [Plymouth Theme]
    Name=Playtronics
    Description=Playtronics startup and shutdown
    ModuleName=script

    [script]
    ImageDir=$dir
    ScriptFile=$dir/splash.script
    EOF
  '';
}
