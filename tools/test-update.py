#!/usr/bin/env python3
"""Fresh guest, signed development upgrade and rollback. Run with port 8790 free."""
from pathlib import Path
import hashlib
import os
import http.server
import runpy
import secrets
import threading
import time

Guest = runpy.run_path(str(Path(__file__).with_name("test-vm.py")))["Guest"]
public = Path(".work/updates/public").resolve()
password = secrets.token_hex(12)


def install(current=False):
    if not current and Path("result-update-base").exists():
        os.environ["PT_UPDATE_BASE"] = "1"
    vm = Guest("install")
    try:
        vm.wait("live@playtronics")
        vm.send("sudo -n playtronics-install")
        vm.wait("Enter to cancel")
        vm.send("vda")
        vm.wait("to confirm")
        vm.send("INSTALL vda")
        vm.wait("new password:", 600)
        vm.send(password)
        vm.wait("retype.*password:")
        vm.send(password)
        vm.wait("Installation complete")
        shutdown(vm)
        return vm.path
    finally:
        vm.stop()


def shutdown(vm):
    vm.monitor.sendall(b"system_powerdown\n")
    assert vm.process.wait(timeout=60) == 0


def login(path, menu=None, previous=False):
    vm = Guest("boot", str(path))
    try:
        if menu:
            vm.boot_menu(menu)
            if previous:
                vm.key("down")
                vm.shot("selected-previous")
                vm.key("ret")
        vm.wait("login:")
        vm.send("owner")
        vm.wait("password:")
        vm.send(password)
        vm.wait("owner@playtronics")
        vm.send("sudo -i")
        vm.wait("password for owner:")
        vm.send(password)
        vm.wait(r"root@playtronics|# ")
        vm.check("test $(id -u) = 0 && test ! -e /etc/playtronics-live")
        vm.check("timeout 30 sh -c 'until ip route | grep default; do sleep 1; done'")
        return vm
    except BaseException:
        vm.stop()
        raise


class Cache(http.server.SimpleHTTPRequestHandler):
    tamper = True

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=public, **kwargs)

    def do_GET(self):
        if self.tamper and self.path == "/development/ext4-desktop":
            data = (public / self.path[1:]).read_bytes().replace(b"ext4-desktop", b"ext4-developer")
            self.send_response(200)
            self.end_headers()
            self.wfile.write(data)
        else:
            super().do_GET()


def digest(name):
    return hashlib.sha256((public / name).read_bytes()).hexdigest()


def test(path):
    vm = login(path)
    try:
        vm.check("readlink -f /run/current-system >/root/first && touch /home/owner/kept")
        vm.check("curl -fsS http://10.0.2.2:8790/bootstrap -o /root/client")
        vm.check(f"echo '{digest('bootstrap')}  /root/client' | sha256sum -c -")
        vm.check(f"bash /root/client enroll {digest('trust')}")
        vm.check("bash /root/client update 2>&1 | grep -F 'Invalid release signature'")
        vm.check('test "$(readlink -f /nix/var/nix/profiles/system)" = "$(cat /root/first)"')
        Cache.tamper = False
        vm.check("bash /root/client update", 500)
        vm.check('test "$(readlink -f /run/current-system)" = "$(cat /root/first)"')
        vm.check('test "$(readlink -f /nix/var/nix/profiles/system)" != "$(cat /root/first)"')
        shutdown(vm)
    finally:
        vm.stop()
    vm = login(path, "generations", previous=True)
    try:
        vm.check('test "$(readlink -f /run/current-system)" = "$(cat /root/first)"')
        vm.check('test "$(readlink -f /nix/var/nix/profiles/system)" != "$(cat /root/first)"')
        shutdown(vm)
    finally:
        vm.stop()
    vm = login(path, "default-generation")
    try:
        vm.check('test "$(readlink -f /run/current-system)" != "$(cat /root/first)" && test -f /home/owner/kept')
        vm.check("playtronics update | grep -F 'Already selected'")
        vm.check("playtronics rollback")
        shutdown(vm)
    finally:
        vm.stop()
    vm = login(path, "rollback-default")
    try:
        vm.check('test "$(readlink -f /run/current-system)" = "$(cat /root/first)" && test -f /home/owner/kept')
        shutdown(vm)
    finally:
        vm.stop()
    print("Signed update, rejection, reboot and rollback verified")


if __name__ == "__main__":
    with http.server.ThreadingHTTPServer(("127.0.0.1", 8790), Cache) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        test(install())
