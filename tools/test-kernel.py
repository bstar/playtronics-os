#!/usr/bin/env python3
"""Exercise signed channel changes and rollback in a new local-feed VM."""
from pathlib import Path
import runpy

suite = runpy.run_path(str(Path(__file__).with_name("test-update.py")))
path = suite["install"](current=True)
steps = [("stable", "zen"), ("zen", "lts"), ("lts", "latest"),
         ("latest", "rollback"), ("lts", "stable"), ("stable", None)]
for index, (running, target) in enumerate(steps):
    vm = suite["login"](path)
    try:
        vm.check(f"grep -Fx {running} /etc/playtronics/kernel && uname -r")
        vm.check("test -d /run/current-system/kernel-modules/lib/modules/$(uname -r)")
        if index == 0:
            vm.check("playtronics enroll " + suite["digest"]("trust"))
            vm.check("! playtronics kernel unknown")
        else:
            vm.check("playtronics check | grep 'Already selected'")
        if target:
            if target == "rollback":
                vm.check("playtronics rollback")
            else:
                vm.check("playtronics kernel " + target, 450)
            vm.check(f"grep -Fx {steps[index+1][0]} /nix/var/nix/profiles/system/etc/playtronics/kernel")
            vm.check(f"grep -Fx {running} /run/current-system/etc/playtronics/kernel")
        suite["shutdown"](vm)
    finally:
        vm.stop()
    print("Verified", running, "then", target, flush=True)
