#!/usr/bin/env python3
"""Migrate the old demo ISO via the loopback publisher, then roll back."""
import os
import runpy
from pathlib import Path

s = runpy.run_path(str(Path(__file__).with_name('test-update.py')))
assert Path('result-demo-base').exists()
os.environ['PT_DEMO_BASE'] = '1'
path = s['install'](current=True)
vm = s['login'](path)
try:
    vm.check('readlink -f /run/current-system >/root/first')
    vm.check("playtronics enroll " + s['digest']('trust'))
    vm.check("playtronics update", 300)
    vm.check("cmp /boot/EFI/BOOT/BOOTX64.EFI /boot/EFI/systemd/systemd-bootx64.efi")
    s['shutdown'](vm)
finally:
    vm.stop()
for rollback in (False, True):
    vm = s['login'](path, 'rolled-back' if rollback else 'generations')
    try:
        vm.check('bootctl status --no-pager | grep -i "Product: systemd-boot"')
        if rollback:
            vm.check('test "$(readlink -f /run/current-system)" = "$(cat /root/first)"')
        else:
            vm.check('test "$(readlink -f /run/current-system)" != "$(cat /root/first)"')
            vm.check("playtronics rollback")
        s['shutdown'](vm)
    finally:
        vm.stop()
