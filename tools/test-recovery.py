#!/usr/bin/env python3
"""Exercise the diskless ISO's recovery path and a full guest reboot."""
import runpy
from pathlib import Path
import time

Guest = runpy.run_path(str(Path(__file__).with_name("test-vm.py")))["Guest"]
guest = Guest("live")
try:
    guest.wait("live@playtronics")
    guest.greeter()
    guest.key("ret")
    time.sleep(9)
    guest.check("pgrep -x starwm")
    guest.key("ctrl-alt-f2")
    time.sleep(3)
    guest.check("loginctl list-sessions --no-legend | grep tty2")
    guest.shot("recovery")
    guest.key("ctrl-alt-f1")
    time.sleep(2)
    guest.check("pkill -x -KILL starwm")
    time.sleep(4)
    guest.greeter("after-crash")
    guest.key("ret")
    time.sleep(8)
    guest.check("pgrep -x starwm")
    guest.shot("recovered")
    guest.check("touch ~/volatile-test")
    guest.key("ctrl-alt-f2")
    guest.key("ctrl-alt-delete")
    guest.wait("Welcome to Playtronics", 75)
    guest.wait("live@playtronics")
    guest.check("test ! -e ~/volatile-test")
    guest.monitor.sendall(b"system_powerdown\n")
    assert guest.process.wait(timeout=45) == 0
finally:
    guest.stop()
