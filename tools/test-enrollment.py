#!/usr/bin/env python3
"""Check native enrollment on a clean install of the current published build."""
from pathlib import Path
import os
import runpy
import threading
from http.server import ThreadingHTTPServer

suite = runpy.run_path(str(Path(__file__).with_name("test-update.py")))
suite["Cache"].tamper = False
os.environ.pop("PT_UPDATE_BASE", None)
with ThreadingHTTPServer(("127.0.0.1", 8790), suite["Cache"]) as server:
    threading.Thread(target=server.serve_forever, daemon=True).start()
    vm = suite["login"](suite["install"](current=True), "first-boot")
    try:
        fingerprint = suite["digest"]("trust")
        vm.check("playtronics status | grep -F 'Not enrolled'")
        vm.check("! playtronics enroll " + "0"*64)
        vm.check("test ! -e /var/lib/playtronics/updates/trust")
        vm.check("playtronics enroll " + fingerprint)
        vm.check("playtronics check | grep -F 'Already selected'")
        vm.check("touch /etc/nixos/local-change && playtronics update 2>&1 | grep -F 'Local configuration changed'")
        vm.check("rm /etc/nixos/local-change && playtronics update | grep -F 'Already selected'")
        suite["shutdown"](vm)
        print("Fresh enrollment and local configuration protection verified")
    finally:
        vm.stop()
