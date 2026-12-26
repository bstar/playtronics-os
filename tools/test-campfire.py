#!/usr/bin/env python3
"""Exercise the optional reader in the 1280 × 800 live guest."""
from pathlib import Path
import json
import runpy
import time

Guest = runpy.run_path(str(Path(__file__).with_name("test-vm.py")))["Guest"]
vm = Guest("live")


def execute(command, **args):
    qmp.write(json.dumps(dict(execute=command, arguments=args)).encode() + b"\n")
    while True:
        reply = json.loads(qmp.readline())
        if "event" not in reply:
            assert "return" in reply, reply
            return


def click(x, y):
    execute("input-send-event", events=[
        dict(type="abs", data=dict(axis=axis, value=value))
        for axis, value in [("x", x * 32767 // 1280), ("y", y * 32767 // 800)]])
    time.sleep(.4)
    for down in (True, False):
        execute("input-send-event", events=[dict(type="btn", data=dict(button="left", down=down))])
        time.sleep(.3)
    time.sleep(.6)


def panel(name):
    vm.shot(name)
    frame = (vm.path / (name + ".ppm")).read_bytes().split(b"\n", 3)[3]
    return b"".join(frame[(1280*y+572)*3:(1280*y+708)*3] for y in range(36))


def disabled():
    vm.check("grep -Fx 'campfire = off' ~/.config/starwm/playtronics/config")



try:
    sock = vm.connect("qmp")
    sock.settimeout(10)
    qmp = sock.makefile("rwb", buffering=0)
    assert "QMP" in json.loads(qmp.readline())
    execute("qmp_capabilities")
    vm.wait("live@playtronics")
    vm.greeter()
    vm.key("ret")
    time.sleep(8)
    vm.send("export WAYLAND_DISPLAY=$(systemctl --user show-environment | sed -n 's/^WAYLAND_DISPLAY=//p')")
    disabled()
    version = next(line for line in Path("distro/fleet-version").read_text().splitlines()
                   if line.startswith("starwm "))
    vm.check(f"grep -Fx '{version}' /etc/playtronics/fleet-version")
    original = panel("default")
    click(1240, 18)
    vm.shot("modules")
    # Three time settings, four date formats and five display toggles precede Campfire.
    click(1160, 482)
    vm.key("esc")
    vm.check("grep -F ',0]' ~/.local/state/starwm/playtronics/panels-*.json")
    assert panel("enabled") != original
    click(640, 18)
    vm.shot("reader")
    vm.key("esc")
    click(1240, 18)
    click(1160, 482)
    vm.key("esc")
    vm.check("grep -F ',32]' ~/.local/state/starwm/playtronics/panels-*.json")
    disabled()
    assert panel("disabled") == original
    vm.monitor.sendall(b"system_powerdown\n")
    assert vm.process.wait(timeout=45) == 0
    print("Campfire opt-in and removal verified")
finally:
    vm.stop()
