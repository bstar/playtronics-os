# Run only in the freshly installed target. Read values as data, never shell code.
set -eu
IFS= read -r account
IFS= read -r display
IFS= read -r password
useradd -m -g users -G wheel,networkmanager -s /run/current-system/sw/bin/bash -c "$display" "$account"
printf '%s:%s\n' "$account" "$password" | chpasswd
