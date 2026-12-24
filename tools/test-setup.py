#!/usr/bin/env python3
"""Exercise the live wizard through guest keyboard events on a new QEMU disk."""
from pathlib import Path
import runpy
import secrets
import time

Guest = runpy.run_path(str(Path(__file__).with_name("test-vm.py")))["Guest"]
password = secrets.token_hex(10)
vm = Guest("install")


def type_text(text):
    for char in text:
        key = "spc" if char == " " else ("shift-" + char.lower() if char.isupper() else char)
        vm.monitor.sendall(f"sendkey {key} 30\n".encode())
        time.sleep(.12)


try:
    vm.wait("live@playtronics")
    vm.greeter()
    vm.key("ret")
    time.sleep(9)
    vm.check("sudo -n playtronics-install --list | grep '^vda '")
    vm.send("export WAYLAND_DISPLAY=$(systemctl --user show-environment | sed -n 's/^WAYLAND_DISPLAY=//p')")
    vm.check("""starwm msg status --json | grep -F '"palette":"plum"' """)
    vm.check("starwm msg pattern | head -1 | grep -Fx '* Arcade'")
    vm.check("starwm msg pattern Survey && starwm msg pattern | grep -Fx '* Survey'")
    vm.check("starwm msg pattern Arcade")
    vm.check("test $(grep -c ' floating Arcade neutral graphite Solid 40 rainbow glow131111$' ~/.local/state/starwm/playtronics/workspace-themes) = 160")
    for accent in ("graphite", "tangelo"):
        vm.check(f"starwm msg palette {accent}")
        vm.check("""starwm msg status --json | grep -F '"palette":"tangelo"' | grep -F '"variant":"graphite"' """)
    vm.check("starwm msg palette plum")
    vm.send("playtronics-setup >/tmp/setup.log 2>&1 &")
    vm.check("""timeout 45 sh -c 'until starwm msg win list --json | grep -q "Install Playtronics"; do sleep 1; done' """)
    time.sleep(2)
    vm.check("pgrep -f '[p]ython.*playtronics-setup' || { cat /tmp/setup.log; exit 1; }")
    vm.check("""starwm msg win list --json | grep -o '{[^}]*}' | grep -F '"app":"org.playtronics.Setup"' | grep -F '"header":true' """)
    vm.check("command -v staramp-native && grep -Fx 'dock INSTALL = playtronics-setup' ~/.config/starwm/playtronics/config && ! grep -q '^dock AMP ' ~/.config/starwm/playtronics/config")
    vm.shot("setup")
    vm.key("ret")
    vm.shot("account")
    type_text("Alex Tester")
    vm.key("tab")
    vm.key("tab")
    vm.key("ctrl-a")
    type_text("arcade")
    vm.key("tab")
    type_text(password)
    vm.key("tab")
    type_text(password)
    vm.key("ret")
    vm.shot("storage")
    for key in ("down", "tab", "tab", "tab", "ret"):
        vm.key(key)
    vm.shot("experience")
    for key in ("down", "tab", "spc", "tab", "ret"):
        vm.key(key)
    vm.shot("review")
    vm.key("tab")
    vm.key("ret")
    vm.shot("back")
    for key in ("tab", "tab", "ret", "ret"):
        vm.key(key)
    vm.shot("invalid")
    vm.check("test ! -b /dev/vda1")
    type_text("INSTALL vda")
    vm.key("ret")
    time.sleep(5)
    vm.shot("progress")
    vm.check("test -b /dev/vda2 || { cat /tmp/setup.log; exit 1; }")
    vm.check("timeout 540 sh -c 'while pgrep -f \"^/nix/store/[^ ]*/bin/bash .*playtronics-install --wizard\"; do sleep 1; done'", timeout=560)
    time.sleep(3)
    vm.shot("finished")
    vm.check("test -z \"$(sudo -n playtronics-install --list)\" && ! findmnt -S /dev/vda2")
    vm.monitor.sendall(b"system_powerdown\n")
    assert vm.process.wait(timeout=45) == 0
finally:
    vm.stop()

vm = Guest("boot", str(vm.path))
try:
    vm.boot_menu("installed-menu")
    vm.wait("login:")
    vm.send("alex")
    vm.wait("password:")
    vm.send(password)
    vm.wait("alex@arcade")
    vm.check("id -nG | grep wheel && getent passwd alex | grep 'Alex Tester' && ! id owner")
    vm.check("findmnt -no FSTYPE / | grep btrfs && git --version && gcc --version")
    vm.check("command -v nixos-rebuild && grep btrfs-developer /etc/nixos/configuration.nix && test -s /etc/nixos/flake.lock")
    vm.check("! command -v playtronics-setup && ! command -v playtronics-install")
    vm.greeter("installed-greeter")
    for char in password:
        vm.monitor.sendall(f"sendkey {char} 30\n".encode())
        time.sleep(.12)
    vm.key("ret")
    time.sleep(8)
    vm.check("pgrep -x starwm && grep -Fx 'campfire = on' ~/.config/starwm/playtronics/config")
    vm.check("test $(grep -c ' floating Arcade neutral graphite Solid 40 rainbow glow131111$' ~/.local/state/starwm/playtronics/workspace-themes) = 160")
    vm.check("grep -Fx 'dock AMP = staramp-native' ~/.config/starwm/playtronics/config && ! grep -q '^dock INSTALL ' ~/.config/starwm/playtronics/config")
    vm.shot("installed-defaults")
    vm.monitor.sendall(b"system_powerdown\n")
    assert vm.process.wait(timeout=45) == 0
finally:
    vm.stop()
