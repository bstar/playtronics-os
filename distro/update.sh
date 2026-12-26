# Installed as playtronics and also used by the verified preview bootstrap.
set -euo pipefail
die() { echo "Playtronics: $*" >&2; exit 1; }
[[ -e /etc/playtronics/fleet-version && ! -e /etc/playtronics-live ]] || die "Run inside an installed Playtronics system."
[[ $EUID == 0 ]] || exec /run/wrappers/bin/sudo "$0" "$@"
umask 077
state=/var/lib/playtronics/updates
profile=/nix/var/nix/profiles/system
install -d -m 700 "$state"
exec 9>"$state/lock"
flock -n 9 || die "Another update is in progress."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
variant=$(sed -nE 's@^\{ imports = \[ ./profiles/((ext4|btrfs)-(desktop|developer))\.nix \]; \}$@\1@p' /etc/nixos/configuration.nix)
[[ -n $variant && $(wc -l </etc/nixos/configuration.nix) == 1 ]] || die "Only stock installer profiles are supported."
[[ $(findmnt -nro FSTYPE /) == "${variant%%-*}" ]] || die "Filesystem mismatch."
current=$(readlink -f "$profile")
gateway=https://updates.playtronics.industries
netrc=$state/netrc
get() {
    local auth=()
    if [[ $base == "$gateway" ]]; then auth=(--netrc-file "$netrc"); fi
    curl -qfsS "${auth[@]}" --connect-timeout 8 --max-time 30 --max-filesize 16384 "$base/$1" -o "$tmp/$2"
}
case ${1:-} in
    enroll)
        [[ ! -f /etc/playtronics/profile || $(cat /etc/playtronics/profile) == "$variant" ]] || die "Installed profile mismatch."
        [[ ( $# == 2 || $# == 3 ) && $2 =~ ^[a-f0-9]{64}$ ]] || die "Provide the publisher's trust file SHA-256."
        base=${3:-http://10.0.2.2:8790}
        [[ $base == http://10.0.2.2:8790 || $base =~ ^https://[a-zA-Z0-9.-]+(:[0-9]+)?(/[a-zA-Z0-9._-]+)*$ ]] || die "Use an HTTPS server URL without a trailing slash."
        if [[ $base == "$gateway" ]]; then
            read -rs -p "Development access token: " token
            echo
            [[ $token =~ ^[a-f0-9]{64}$ ]] || die "Invalid token format."
            netrc=$tmp/netrc
            printf 'machine updates.playtronics.industries login playtronics password %s\n' "$token" >"$netrc"
            unset token
        fi
        get trust trust
        echo "$2  $tmp/trust" | sha256sum -c - >/dev/null || die "Publisher fingerprint mismatch."
        if [[ -e $state/trust ]]; then
            cmp -s "$state/trust" "$tmp/trust" || die "Already enrolled with another publisher."
        else
            nix hash path /etc/nixos >"$state/config-hash"
            install -m600 "$tmp/trust" "$state/trust"
        fi
        if [[ $base == "$gateway" ]]; then install -m600 "$netrc" "$state/netrc"; fi
        echo "$base" >"$state/server.new"
        mv "$state/server.new" "$state/server"
        echo "Enrolled in Playtronics development for $variant."
        exit ;;
    status)
        echo "Profile $variant"
        echo "Running $(readlink -f /run/current-system)"
        echo "Next boot $current"
        if [[ -e $state/trust ]]; then echo "Channel development"; else echo "Not enrolled"; fi
        nix-env --profile "$profile" --list-generations
        exit ;;
    kernel)
        [[ $# == 2 && $2 =~ ^(stable|zen|lts|latest)$ ]] || die "Choose stable, zen, lts or latest."
        ;;
    update|check|rollback) ;;
    *) die "Use playtronics enroll SHA256, status, check, kernel CHANNEL, update or rollback." ;;
esac
mountpoint -q /boot || die "EFI partition is not mounted."
[[ -f $state/trust ]] || die "Enroll with your development publisher first."
[[ $(nix hash path /etc/nixos) == "$(cat "$state/config-hash")" ]] || die "Local configuration changed. Review it before using prebuilt updates."
# Restore the previous profile and regenerate the boot menu on staging errors.
previous=$(readlink "$profile")
previous=${previous#system-}
previous=${previous%-link}
[[ $previous =~ ^[0-9]+$ ]] || die "Unknown system profile layout."
configure_boot() {
    # Keep systemd-boot when selecting a generation built for the previous loader.
    if [[ ! -x $1/etc/playtronics/boot-installer ]]; then
        "$current/etc/playtronics/boot-installer" "$1"
    else
        "$1/bin/switch-to-configuration" boot
    fi
}
stage() {
    local next
    next=$(readlink -f "$profile")
    if ! configure_boot "$next"; then
        nix-env --profile "$profile" --switch-generation "$previous"
        "$current/bin/switch-to-configuration" boot
        die "Staging failed. Restored previous boot selection."
    fi
    echo "Staged for next boot. Restart when ready."
}
if [[ $1 == rollback ]]; then
    nix-env --profile "$profile" --rollback
    stage
    exit
fi
mapfile -t trust <"$state/trust"
base=http://10.0.2.2:8790
if [[ -f $state/server ]]; then base=$(cat "$state/server"); fi
echo "publisher ${trust[0]}" >"$tmp/signers"
channel=stable
if [[ -f $current/etc/playtronics/kernel ]]; then channel=$(cat "$current/etc/playtronics/kernel"); fi
if [[ $1 == kernel ]]; then channel=$2; fi
release=$variant
if [[ $channel != stable ]]; then release=$variant-$channel; fi
get "development/$release" release
sed -n '1p' "$tmp/release" >"$tmp/message"
tail -n +2 "$tmp/release" >"$tmp/sig"
ssh-keygen -Y verify -f "$tmp/signers" -I publisher -n playtronics-development -s "$tmp/sig" <"$tmp/message" || die "Invalid release signature."
read -r version target system extra <"$tmp/message"
[[ $target == "$release" && -z $extra && $version =~ ^[0-9]{10}$ && $system =~ ^/nix/store/[a-z0-9]{32}-nixos-system-playtronics-[a-zA-Z0-9._+-]+$ ]] || die "Wrong profile or invalid release."
now=$(date +%s)
(( version <= now + 300 && version >= now - 604800 )) || die "Expired release or incorrect clock."
accepted=$state/accepted
if [[ $channel != stable ]]; then accepted=$accepted-$channel; fi
if [[ -f $accepted ]]; then
    read -r last old <"$accepted"
    (( version > last )) || [[ $version == "$last" && $old == "$system" ]] || die "Older release refused."
fi
echo "Development $version for $release"
if [[ $system == "$current" ]]; then echo "Already selected for next boot."; exit; fi
echo "Available $system"
if [[ $1 == check ]]; then exit; fi
[[ $(readlink -f /run/current-system) == "$current" ]] || die "Pending boot change. Restart first."
auth=()
if [[ $base == "$gateway" ]]; then auth=(--option netrc-file "$netrc"); fi
nix copy "${auth[@]}" --option require-sigs true --option trusted-public-keys "${trust[1]}" --from "$base/cache" "$system"
[[ -x $system/bin/switch-to-configuration && $(cat "$system/etc/playtronics/profile") == "$variant" ]] || die "Invalid system closure."
actual=stable
if [[ -f $system/etc/playtronics/kernel ]]; then actual=$(cat "$system/etc/playtronics/kernel"); fi
[[ $actual == "$channel" ]] || die "Kernel channel mismatch."
if [[ -f /etc/playtronics-account ]]; then
    account=$(cat /etc/playtronics-account)
    reserved=$system/etc/playtronics/reserved-users
    [[ -s $reserved ]] || die "This generation predates local account support."
    if grep -Fxq "$account" "$reserved"; then die "The update reserves your username. Keep the current generation."; fi
fi
nix-env --profile "$profile" --set "$system"
stage
echo "$version $system" >"$accepted.new"
mv "$accepted.new" "$accepted"
