#!/usr/bin/env python3
"""Inspect the actual live guest without selecting an installation target."""
import hashlib
import runpy
import time
from pathlib import Path

Guest = runpy.run_path(str(Path(__file__).with_name("test-vm.py")))["Guest"]
vm = Guest("live")


def ribbon(name, bar=False):
    inks = ("ff7a1a", "9152dc", "40eee0")
    for _ in range(18):
        vm.shot(name)
        frame = (vm.path / (name + ".ppm")).read_bytes().split(b"\n", 3)
        width = int(frame[1].split()[0])
        pixels = frame[3]
        boundary = 36 * width * 3
        sample = pixels[:boundary] if bar else pixels[boundary:]
        if all(sample.count(bytes.fromhex(c)) >= 5 for c in inks):
            print("Ribbon verified", name, flush=True)
            return
        time.sleep(1)
    raise RuntimeError("Missing Ribbon in " + name)


try:
    vm.wait("live@playtronics", 150)
    manifest = Path("distro/fleet-version").read_bytes()
    digest = hashlib.sha256(manifest).hexdigest()
    vm.check(f"echo '{digest}  /etc/playtronics/fleet-version' | sha256sum -c -")
    print("Verified guest fleet", manifest.decode().splitlines()[0], flush=True)
    ribbon("greeter")
    vm.key("ret")
    vm.check("timeout 60 sh -c 'until pgrep -x starwm && systemctl --user show-environment | grep ^WAYLAND_DISPLAY=; do sleep 1; done'")
    ribbon("desktop", bar=True)
    vm.send("export WAYLAND_DISPLAY=$(systemctl --user show-environment | sed -n 's/^WAYLAND_DISPLAY=//p'); playtronics-setup >/tmp/setup.log 2>&1 &")
    vm.check("sleep 3; kill -0 $! || { cat /tmp/setup.log; false; }")
    ribbon("setup")
    vm.monitor.sendall(b"system_powerdown\n")
    assert vm.process.wait(timeout=45) == 0
finally:
    vm.stop()
