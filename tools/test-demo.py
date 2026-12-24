#!/usr/bin/env python3
"""Test the 1.0 ISO against a signed 1.1 development feed in a fresh guest."""
import runpy
import os
from pathlib import Path

suite = runpy.run_path(str(Path(__file__).with_name('test-update.py')))
os.environ["PT_DEMO_BASE"] = "1"
vm = suite['Guest']('install')
path = vm.path
try:
    vm.wait('live@playtronics')
    vm.check("timeout 30 sh -c 'until ip route | grep default; do sleep 1; done'")
    vm.check("sudo -n playtronics-install --list | grep '^vda '")
    vm.send("""read -rs -p 'Pass''word> ' pw && read -rs -p 'To''ken> ' token && printf 'vda %s ext4-desktop\\nINSTALL vda\\n%s\\n%s\\n' "$(cat /sys/block/vda/diskseq)" "$pw" "$token" | sudo -n playtronics-install --wizard; unset pw token""")
    vm.wait('Password> $')
    vm.send(suite['password'])
    vm.wait('Token> $')
    vm.send(Path('.work/cf-admin/READ').read_text().strip())
    vm.wait('Installation complete', 300)
    suite['shutdown'](vm)
finally:
    vm.stop()
for version, action in [('1.0.0', 'update'), ('1.1.0', 'rollback'), ('1.0.0', None)]:
    vm = suite['login'](path)
    try:
        vm.check(f'playtronics-demo --version | grep -Fx {version}')
        print('Verified', version, flush=True)
        if action:
            vm.check('playtronics check')
            vm.check('playtronics ' + action, 300)
        else:
            vm.check('rm -f /var/lib/playtronics/updates/netrc')
        suite['shutdown'](vm)
    finally:
        vm.stop()
