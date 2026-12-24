#!/usr/bin/env python3
"""Upgrade an older disposable installation over the private HTTPS feed."""
from pathlib import Path
import runpy

suite = runpy.run_path(str(Path(__file__).with_name('test-update.py')))
if not Path('result-update-base').exists():
    raise SystemExit('Keep an older preview at result-update-base')
token = Path('.work/cf-admin/READ').read_text().strip()
origin = 'https://updates.playtronics.industries'
digest = suite['digest']
path = suite['install']()
vm = suite['login'](path)
try:
    vm.check('readlink -f /run/current-system >/root/first')
    vm.send(f'curl -qfsS -u playtronics {origin}/bootstrap -o /root/client')
    vm.wait('Enter host password')
    vm.send(token)
    vm.wait('root@playtronics')
    vm.check(f"echo '{digest('bootstrap')}  /root/client' | sha256sum -c -")
    vm.send(f"bash /root/client enroll {digest('trust')} {origin}")
    vm.wait('Development access token:')
    vm.send(token)
    vm.wait('Enrolled in Playtronics')
    vm.check('bash /root/client update', 600)
    vm.check('test "$(readlink -f /run/current-system)" = "$(cat /root/first)"')
    suite['shutdown'](vm)
finally:
    vm.stop()
vm = suite['login'](path)
try:
    vm.check('test "$(readlink -f /run/current-system)" != "$(cat /root/first)"')
    vm.check("playtronics check | grep -F 'Already selected'")
    vm.check('playtronics rollback')
    suite['shutdown'](vm)
finally:
    vm.stop()
vm = suite['login'](path)
try:
    vm.check('test "$(readlink -f /run/current-system)" = "$(cat /root/first)"')
    vm.check('rm -f /var/lib/playtronics/updates/netrc')
    suite['shutdown'](vm)
finally:
    vm.stop()
print('Private feed upgrade and rollback verified')
