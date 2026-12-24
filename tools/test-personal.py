#!/usr/bin/env python3
"""Use the setup helper in a disposable guest, then check local state across generations."""
from pathlib import Path
import runpy
import os
s = runpy.run_path(str(Path(__file__).with_name("test-update.py")))
if not Path("result-personal-base").exists():
    raise SystemExit("Keep a previous local-account ISO at result-personal-base")
os.environ["PT_PERSONAL_BASE"] = "1"
vm = s["Guest"]("install")
path = vm.path
try:
    vm.wait("live@playtronics")
    vm.check("sudo -n playtronics-install --list | grep '^vda '")
    vm.send("""read -rs -p 'Test ''password> ' pw && printf 'vda %s ext4-desktop\\nINSTALL vda\\n%s\\n\\nriver\\nRiver King\\norchid\\nen_GB\\ngb\\nEurope/London\\noff\\n' "$(cat /sys/block/vda/diskseq)" "$pw" | sudo -n playtronics-install --wizard; unset pw""")
    vm.wait("Test password> ")
    vm.send(s["password"])
    vm.wait("Installation complete", 300)
    vm.check("! findmnt -S /dev/vda2")
    s["shutdown"](vm)
finally:
    vm.stop()

for stage in ["update", "rollback", "verify"]:
    vm = s["Guest"]("boot", str(path))
    try:
        vm.wait("login:")
        vm.send("river")
        vm.wait("password:")
        vm.send(s["password"])
        vm.wait("river@orchid")
        vm.check("test \"$LANG\" = en_GB.UTF-8 && grep -Fx XKBLAYOUT=gb /etc/vconsole.conf && test \"$(readlink /etc/localtime)\" = /etc/zoneinfo/Europe/London")
        vm.check("getent passwd river | grep 'River King' && id -nG | grep networkmanager && ! id owner")
        vm.send("sudo -i")
        vm.wait("password for river:")
        vm.send(s["password"])
        vm.wait("root@orchid")
        if stage == "update":
            vm.check('readlink -f /run/current-system >/root/first')
            vm.check('playtronics enroll ' + s['digest']('trust'))
            vm.check('playtronics update', 240)
        elif stage == "rollback":
            vm.check('test "$(readlink -f /run/current-system)" != "$(cat /root/first)"')
            vm.check('playtronics rollback')
        else:
            vm.check('test "$(readlink -f /run/current-system)" = "$(cat /root/first)"')
        s["shutdown"](vm)
    finally:
        vm.stop()
