#!/usr/bin/env python3
"""Probe the live guest's rendering stack; never assume gl=on means hardware."""
import os
from pathlib import Path
import runpy
import time

Guest = runpy.run_path(str(Path(__file__).with_name("test-vm.py")))["Guest"]
vm = Guest("live")
try:
    vm.wait("live@playtronics", 150)
    time.sleep(5)
    vm.key("ret")
    vm.check("timeout 60 sh -c 'until pgrep -x starwm && systemctl --user show-environment | grep ^WAYLAND_DISPLAY=; do sleep 1; done'")
    vm.send("export WAYLAND_DISPLAY=$(systemctl --user show-environment | sed -n 's/^WAYLAND_DISPLAY=//p')")
    vm.send("export DISPLAY=$(ls /tmp/.X11-unix 2>/dev/null | head -1 | sed 's/^X/:/')")
    vm.check("playtronics-optimization --diagnose | tee /tmp/renderer")
    vm.send("playtronics-optimization >/tmp/opt.log 2>&1 &")
    time.sleep(4)
    vm.check("starwm msg win list --json | grep Optimization || { cat /tmp/opt.log; exit 1; }")
    if os.environ.get("PT_GPU", "basic") == "basic":
        vm.shot("optimization")
        vm.check("""starwm msg win list --json | grep -o '{[^}]*}' | grep Optimization | grep -F '"header":true' """)
    vm.check("pt-game sh -c 'test \"$1\" = \"a b\"' _ 'a b'")
    vm.check("mkdir -p ~/.config/playtronics; echo '{\"gamemode\":true,\"hud\":true,\"limit\":60}' >~/.config/playtronics/gaming.json")
    vm.check("pt-game sh -c 'echo \"$MANGOHUD_CONFIG\"; test \"$MANGOHUD_CONFIG\" != \"\"'")
    mode = os.environ.get("PT_GPU", "basic")
    if mode != "basic":
        vm.check("grep -i virgl /tmp/renderer")
    if mode == "venus":
        vm.check("grep -iE 'Vulkan.*(AMD|RADV|Radeon)' /tmp/renderer")
        vm.check("timeout 35 pt-game vkcube --wsi wayland --c 60")
        if os.environ.get("PT_TEST_GAMESCOPE"):
            vm.check("""echo '{"scale":"FSR","size":"1280x720"}' >~/.config/playtronics/gaming.json""")
            vm.check("timeout 35 pt-game vkcube --wsi xcb --c 60")
    vm.monitor.sendall(b"system_powerdown\n")
    assert vm.process.wait(timeout=45) == 0, "QEMU failed at shutdown"
    print("Clean shutdown")
finally:
    vm.stop()
