#!/usr/bin/env python3
"""Check the actual firmware-to-desktop transition on disposable UEFI media."""
from pathlib import Path
import runpy
import threading

Guest = runpy.run_path(str(Path(__file__).with_name("test-vm.py")))["Guest"]


def drain(console):
    # Prevent a full serial buffer from stalling firmware while sampling video.
    while console.recv(65536):
        pass


vm = Guest("live")
try:
    threading.Thread(target=drain, args=(vm.serial,), daemon=True).start()
    vm.boot_menu("boot")
    vm.branded_frame("splash", "ff92d6", 60)
    vm.greeter()
    vm.monitor.sendall(b"system_powerdown\n")
    if vm.process.wait(timeout=45):
        raise RuntimeError("Shutdown failed")
finally:
    vm.stop()
