#!/usr/bin/env python3
"""Start each registered panel in a disposable live guest, without logging in."""
from pathlib import Path
import hashlib
import runpy
import time

Guest = runpy.run_path(str(Path(__file__).with_name("test-vm.py")))["Guest"]
vm = Guest("live")
try:
    vm.wait("live@playtronics", 150)
    digest = hashlib.sha256(Path("distro/fleet-version").read_bytes()).hexdigest()
    vm.check(f"echo '{digest}  /etc/playtronics/fleet-version' | sha256sum -c -")
    vm.greeter()
    vm.key("ret")
    vm.check("timeout 60 sh -c 'until starwm msg dock list --json > /tmp/panels; do sleep 1; done'")
    vm.check("for x in starconnections starsound starshot starvpn staramp-native; do command -v $x || exit 1; done")
    vm.check("cat /tmp/panels; ! grep -Eq '\"(shown|running)\":true' /tmp/panels")
    vm.shot("panels")
    failed = []
    for line in Path("distro/panel-defaults").read_text().splitlines():
        app = line.split()[0]
        vm.check(f"command -v {app} && starwm msg dock toggle {app}")
        try:
            vm.check(f"""timeout 26 sh -c 'until starwm msg dock list --json | grep -o "{{[^}}]*}}" | grep -F "{app}" | grep -F "\\"running\\":true"; do sleep 1; done'""", 40)
            print("Opened", app, flush=True)
            time.sleep(2)
            vm.shot(app)
        except RuntimeError:
            failed.append(app)
            vm.check("starwm msg dock list --json; sudo -n journalctl -t playtronics-desktop --no-pager -n 20; true")
        vm.send(f"starwm msg dock kill {app}")
        time.sleep(1)
    vm.monitor.sendall(b"system_powerdown\n")
    assert vm.process.wait(timeout=45) == 0
    assert not failed, failed
finally:
    vm.stop()
