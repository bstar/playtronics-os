# Included in the immutable live-only installer. No caller supplied commands.
set -euo pipefail
die() { echo "$*" >&2; exit 1; }
[[ $EUID == 0 && -f /etc/playtronics-live && -d /sys/firmware/efi ]] ||
  die "Run from the Playtronics live console in UEFI mode."
cd /
exec 9>/run/playtronics-install.lock
flock -n 9 || die "Installation already running"
check_disk() {
  [[ $name =~ ^(nvme[0-9]+n[0-9]+|sd[a-z]+|vd[a-z]+)$ ]] || die "Invalid drive"
  [[ -b $disk && ! -L $disk ]] || die "Missing drive"
  [[ $(lsblk -dnro TYPE "$disk") == disk ]] || die "Whole disk required"
  [[ $(lsblk -nrpo NAME "$disk") == "$disk" ]] || die "Drive has partitions or holders"
  [[ $(lsblk -dnro TRAN "$disk") != usb && $(cat "/sys/block/$name/removable") == 0 ]] || die "External drive"
  [[ $(blockdev --getro "$disk") == 0 ]] || die "Read only"
  [[ $(blockdev --getsize64 "$disk") -ge 21474836480 ]] || die "20 GiB minimum"
  signatures=$(wipefs -n --noheadings --output TYPE "$disk") || die "Cannot inspect drive"
  [[ -z $signatures ]] || die "Drive contains data signatures"
  [[ ! -e /dev/disk/by-label/PTROOT && ! -e /dev/disk/by-label/PTESP ]] || die "Existing Playtronics volumes detected"
}
account=owner
display=
computer=playtronics
language=en_US
layout=us
zone=UTC
campfire=off
token=
gateway=https://updates.playtronics.industries
case "$#:${1-}" in
  1:--list)
    while read -r name; do
      disk=/dev/$name
      if (check_disk) 2>/dev/null; then
        printf '%s %s %s\n' "$name" "$(cat "/sys/block/$name/diskseq")" "$(lsblk -dno SIZE,MODEL,SERIAL "$disk")"
      fi
    done < <(lsblk -dnro NAME)
    exit 0 ;;
  1:--wizard)
    read -r name identity variant || die "Incomplete setup"
    IFS= read -r answer || die "Missing confirmation"
    IFS= read -r password || die "Missing password"
    [[ ${#password} -ge 10 && ${#password} -le 128 && $password != *$'\r'* ]] || die "Invalid password"
    IFS= read -r token || die "Missing update selection"
    IFS= read -r account || die "Missing username"
    IFS= read -r display || die "Missing full name"
    IFS= read -r computer || die "Missing computer name"
    IFS= read -r language || die "Missing locale"
    IFS= read -r layout || die "Missing keyboard layout"
    IFS= read -r zone || die "Missing time zone"
    IFS= read -r campfire || die "Missing Campfire preference"
    if [[ -n $token ]]; then
      [[ $token =~ ^[0-9a-f]{64}$ ]] || die "Invalid token format"
      echo "STEP Checking development access"
      fingerprint=$(printf 'machine updates.playtronics.industries login playtronics password %s\n' "$token" |
        curl -qfsS --netrc-file /dev/stdin --max-time 20 --max-filesize 16384 "$gateway/trust" | sha256sum) ||
        die "Cannot verify development access. Check the token and network or install offline."
      [[ ${fingerprint%% *} == ee8590e42ba62033bb7a3d9e4c62ad3e2e62007d29386bac9055e90be288445b ]] || die "Publisher mismatch"
    fi
    disk=/dev/$name ;;
  0:)
    [[ -t 0 ]] || die "Console required"
    echo "Desktop / ext4 / blank internal drive only"
    lsblk -d -o NAME,SIZE,MODEL,SERIAL,TRAN,TYPE
    read -r -p "Drive name or Enter to cancel: " name
    disk=/dev/$name
    check_disk
    identity=$(cat "/sys/block/$name/diskseq")
    variant=ext4-desktop
    lsblk -d -o PATH,SIZE,MODEL,SERIAL "$disk"
    echo "WARNING: creating a new partition table destroys access to prior data."
    read -r -p "Type INSTALL $name to confirm: " answer ;;
  *) die "Invalid invocation" ;;
esac
select_target "$variant"
[[ -x $TARGET/bin/switch-to-configuration && $answer == "INSTALL $name" ]] || die "Cancelled"
[[ $account =~ ^[a-z][a-z0-9_-]{0,30}$ && $account != live && $account != root ]] || die "Invalid username"
[[ -s $TARGET/etc/playtronics/reserved-users ]] || die "Missing account policy"
if grep -Fxq "$account" "$TARGET/etc/playtronics/reserved-users"; then die "Reserved username"; fi
[[ ${#display} -le 80 && ! $display =~ [,:[:cntrl:]] ]] || die "Invalid full name"
[[ $computer =~ ^[a-z]([a-z0-9-]{0,61}[a-z0-9])?$ && $computer != localhost ]] || die "Invalid computer name"
[[ $language =~ ^(en_US|en_GB|de_DE|es_ES|fr_FR|it_IT|pt_BR)$ ]] || die "Unsupported locale"
case "$layout" in
  us|it|es) keymap=$layout ;;
  gb) keymap=uk ;;
  de) keymap=de-latin1 ;;
  fr) keymap=fr-latin9 ;;
  br) keymap=br-abnt2 ;;
  *) die "Unsupported keyboard layout" ;;
esac
[[ $zone == UTC ]] || cut -f3 /etc/zoneinfo/zone.tab | grep -Fx -- "$zone" >/dev/null || die "Unknown time zone"
[[ $campfire == on || $campfire == off ]] || die "Invalid Campfire preference"
check_disk
[[ $(cat "/sys/block/$name/diskseq") == "$identity" ]] || die "Drive changed"
echo "STEP Preparing the drive"
root=$(mktemp -d /run/pt-target.XXXXXXXX)
trap 'mountpoint -q "$root" && umount -R "$root"; rmdir "$root"' EXIT
sgdisk -o -n 1:0:+1G -t 1:ef00 -n 2:0:0 -t 2:8300 "$disk"
udevadm settle
part=$disk
if [[ $name == nvme* ]]; then part+=p; fi
for n in 1 2; do
  [[ $(lsblk -dnro PKNAME "$part$n") == "$name" ]] || die "Partition mismatch"
done
mkfs.fat -F32 -n PTESP "${part}1"
fs=${variant%%-*}
case "$fs" in
  ext4) mkfs.ext4 -L PTROOT "${part}2" ;;
  btrfs) mkfs.btrfs -L PTROOT "${part}2" ;;
esac
udevadm settle
mount -t "$fs" "${part}2" "$root"
mkdir "$root/boot"
mount -t vfat -o umask=0077 "${part}1" "$root/boot"
echo "STEP Installing Playtronics"
nixos-install --root "$root" --system "$TARGET" --no-root-passwd --no-channel-copy
echo "STEP Saving system settings"
mkdir -p "$root/etc/nixos"
cp -r "$SOURCE/." "$root/etc/nixos/"
chmod -R u+w "$root/etc/nixos"
printf '{ imports = [ ./profiles/%s.nix ]; }\n' "$variant" > "$root/etc/nixos/configuration.nix"
printf '%s\n' "$account" >"$root/etc/playtronics-account"
printf '%s\n' "$computer" >"$root/etc/hostname"
printf 'LANG=%s.UTF-8\n' "$language" >"$root/etc/locale.conf"
printf 'KEYMAP=%s\nXKBLAYOUT=%s\n' "$keymap" "$layout" >"$root/etc/vconsole.conf"
ln -sfn "/etc/zoneinfo/$zone" "$root/etc/localtime"
if [[ $campfire == on ]]; then touch "$root/etc/playtronics-campfire"; fi
if [[ $# == 1 ]]; then
  printf '%s\n' "$account" "$display" "$password" |
    nixos-enter --root "$root" -c '/run/current-system/sw/bin/bash /etc/nixos/create-account.sh'
  unset password
else
  echo "Choose a password for owner"
  nixos-enter --root "$root" -c 'useradd -m -g users -G wheel,networkmanager -s /run/current-system/sw/bin/bash owner && passwd owner'
fi
if [[ -n $token ]]; then
  echo "STEP Enrolling in development updates"
  state=$root/var/lib/playtronics/updates
  install -d -m700 "$state"
  (
    umask 077
    printf 'machine updates.playtronics.industries login playtronics password %s\n' "$token" >"$state/netrc"
    cp "$SOURCE/development.pub" "$state/trust"
    echo "$gateway" >"$state/server"
    nix --extra-experimental-features nix-command hash path "$root/etc/nixos" >"$state/config-hash"
  )
  unset token
fi
test -s "$root/boot/EFI/BOOT/BOOTX64.EFI"
sync
echo "Installation complete. Shut down, remove the ISO and boot the internal drive."
