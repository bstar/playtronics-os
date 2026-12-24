#!/usr/bin/env python3
"""Exercise a newly created guest only. Never accepts a target device or VM path."""
import array
import os
from pathlib import Path
import re
import secrets
import socket
import subprocess
import time

os.chdir(Path(__file__).resolve().parents[1])


class Guest:
    def __init__(self, *args):
        self.process = subprocess.Popen(["tools/vm", *args], stdout=subprocess.PIPE,
                                        text=True, env=dict(os.environ, HEADLESS="1"))
        for line in self.process.stdout:
            print(line, end="", flush=True)
            if line.startswith("Guest "):
                self.path = Path(line.split()[1])
                break
        else:
            raise RuntimeError("runner failed")
        self.serial = self.connect("serial")
        self.monitor = self.connect("monitor")
        self.buffer = b""

    def connect(self, name):
        sock = socket.socket(socket.AF_UNIX)
        for _ in range(100):
            try:
                sock.connect(str(self.path / name))
                return sock
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(.1)
        raise TimeoutError(name)

    def wait(self, pattern, timeout=100):
        end = time.monotonic() + timeout
        while True:
            match = re.search(pattern.encode(), self.buffer, re.I)
            if match:
                self.buffer = self.buffer[match.end():]
                print("received", match.group().decode(), flush=True)
                return match.group()
            self.serial.settimeout(max(.1, end - time.monotonic()))
            chunk = self.serial.recv(65536)
            if not chunk or time.monotonic() > end:
                raise RuntimeError(pattern)
            self.buffer += chunk

    def send(self, line):
        self.serial.sendall(line.encode() + b"\r")

    def key(self, key):
        self.monitor.sendall(f"sendkey {key}\n".encode())
        time.sleep(1)

    def shot(self, name):
        self.monitor.sendall(f"screendump {name}.ppm\n".encode())
        time.sleep(.5)

    def boot_menu(self, name):
        deadline = time.monotonic() + 25
        while time.monotonic() < deadline:
            self.shot(name)
            frame = (self.path / (name + ".ppm")).read_bytes()
            colors = ("00ffff", "ff00ff", "ffff00", "00ff00", "0000ff", "ff0000")
            if frame.count(bytes.fromhex("980098")) > 500 and all(
                    frame.count(bytes.fromhex(c)) > 20 for c in colors):
                print("verified systemd-boot", name, flush=True)
                return
        raise RuntimeError("Missing systemd-boot wordmark")

    def branded_frame(self, name, surface, minimum):
        # Synchronize on the visible interface. The serial console starts
        # independently and can be ready before the graphical seat.
        inks = "6cd5ff ff8fbe ffd26c 74f1b9 b590ff ff9677 68eeef f590f7 cdf671 86a9ff ff7e8f".split()
        deadline = time.monotonic() + 35
        while time.monotonic() < deadline:
            self.shot(name)
            frame = (self.path / (name + ".ppm")).read_bytes()
            # The silver INDUSTRIES lettering is common to Plymouth and greetd.
            lettering = frame.count(bytes.fromhex("c3cbd8"))
            if lettering >= 100 and frame.count(bytes.fromhex(surface)) >= minimum and all(
                    frame.count(bytes.fromhex(ink)) > 40 for ink in inks):
                print("verified", name, flush=True)
                return
        raise RuntimeError(f"Missing branded frame for {name}")

    def greeter(self, name="greeter"):
        self.branded_frame(name, "191d24", 10000)

    def check(self, command, timeout=100):
        # Split marker keeps terminal echo from satisfying the assertion.
        self.send(f"({command}) && echo PT_''OK || echo PT_''FAILED")
        if self.wait("PT_OK|PT_FAILED", timeout) != b"PT_OK":
            raise RuntimeError(command)

    def stop(self):
        if self.process.poll() is None:
            self.process.terminate()
            self.process.wait(timeout=15)


def desktop(vm):
    vm.check('. /etc/os-release && test "$NAME" = Playtronics && test "$ID" = playtronics')
    vm.check("pgrep -x starwm && find \"$XDG_RUNTIME_DIR\" -type s -name 'wayland-*' | grep wayland")
    vm.check("nmcli -t device | grep ':connected:' && ip route | grep default")
    vm.check("pactl info && timeout 25 sh -c 'until pactl list short sinks | grep alsa_output; do sleep 1; done'")
    vm.check("speaker-test -D default -c 2 -l 1 -t sine >/dev/null")
    vm.check("test $(grep -c ' floating Arcade neutral graphite Solid 40 rainbow glow131111$' ~/.local/state/starwm/playtronics/workspace-themes) = 160")
    vm.check("grep -Fx 'campfire = off' ~/.config/starwm/playtronics/config")
    vm.shot("desktop")
    vm.key("meta_l-ret")
    time.sleep(5)
    vm.check("pgrep -a -f '^.*bin/[.]?starport'")
    vm.shot("terminal")
    vm.check("getent hosts example.com && test -n \"$(ip route show default)\"")
    vm.check("touch ~/chosen.txt")
    for key, expected in [("ctrl-ret", "chosen.txt"), ("esc", "ua{sv} 1")]:
        vm.send("busctl --user --timeout=40 call org.freedesktop.impl.portal.desktop.termfilechooser "
                "/org/freedesktop/portal/desktop org.freedesktop.impl.portal.FileChooser "
                "OpenFile osssa{sv} /org/freedesktop/portal/desktop/request/1_1/test "
                "test '' Choose 0 > /tmp/picker-result 2>&1 &")
        vm.check("timeout 24 sh -c 'until pgrep -f \"^/nix/store/[^ ]*/bin/.*[s]tarfold.*--graphical-server\"; do sleep 1; done'")
        time.sleep(6)
        vm.shot("picker")
        vm.key(key)
        vm.check(f"timeout 15 sh -c 'until test -s /tmp/picker-result; do sleep 1; done' && "
                 f"cat /tmp/picker-result && grep -F '{expected}' /tmp/picker-result")
    vm.send("export WAYLAND_DISPLAY=$(systemctl --user show-environment | sed -n 's/^WAYLAND_DISPLAY=//p')")
    vm.check('test -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY"')
    vm.send("starfold >/tmp/fold.log 2>&1 &")
    vm.check("""timeout 25 sh -c 'until pgrep -af "^/nix/store/[^ ]*/bin/.*[s]tarfold.*--graphical-server"; do sleep 1; done' """)
    time.sleep(5)
    vm.shot("fold")
    vm.send("staramp >/tmp/amp.log 2>&1 &")
    time.sleep(8)
    vm.check("""pgrep -af "^/nix/store/[^ ]*/bin/.*[s]taramp.* native" || { cat /tmp/amp.log; exit 1; }""")
    vm.shot("amp")


def shutdown(vm, label):
    vm.monitor.sendall(b"system_powerdown\n")
    if vm.process.wait(timeout=60) != 0:
        raise RuntimeError("QEMU shutdown failed")
    pcm = array.array("h", (vm.path / "audio.wav").read_bytes()[44:])
    if max(pcm, default=0) < 500:
        raise RuntimeError("silent output")
    for pattern in ("*.ppm", "audio.wav", "serial.log"):
        for path in vm.path.glob(pattern):
            if not path.name.startswith("live-"):
                path.rename(vm.path / (label + "-" + path.name))
    print(label, "shutdown and sound verified", flush=True)


def main():
    password = secrets.token_hex(12)
    vm = Guest("install")
    try:
        vm.wait(r"live@playtronics|\$ ")
        vm.check("test -f /etc/playtronics-live && test -b /dev/vda")
        vm.greeter()
        vm.key("ret")
        time.sleep(8)
        desktop(vm)
        vm.send("sudo -n playtronics-install")
        vm.wait("Enter to cancel")
        vm.send("vda")
        vm.wait("to confirm")
        vm.send("INSTALL vda")
        if vm.wait("new password:|live@playtronics", 600).lower() != b"new password:":
            raise RuntimeError("installer exited before password setup")
        vm.send(password)
        vm.wait("retype.*password:")
        vm.send(password)
        vm.wait("Installation complete")
        shutdown(vm, "live")
    finally:
        vm.stop()
    vm = Guest("boot", str(vm.path))
    try:
        vm.wait("login:")
        vm.send("owner")
        vm.wait("password:")
        vm.send(password)
        vm.wait(r"owner@playtronics|\$ ")
        vm.check("test ! -e /etc/playtronics-live && findmnt -n / | grep vda2")
        vm.greeter("sign-in")
        for char in password:
            vm.monitor.sendall(f"sendkey {char} 30\n".encode())
            time.sleep(.12)
        vm.key("ret")
        time.sleep(8)
        desktop(vm)
        shutdown(vm, "installed")
    finally:
        vm.stop()


if __name__ == "__main__":
    main()
