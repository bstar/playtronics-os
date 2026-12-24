"""Show stock NixOS GRUB generation entries directly on the first screen."""
import re
import subprocess
import sys
from pathlib import Path


def menu(text):
    # Only transform the flat, single-profile layout we ship. Keep all kernel
    # commands and entry options from nixpkgs, including initrd secrets.
    header = 'submenu "Playtronics - All configurations" --class submenu {\n'
    before, sep, rest = text.partition(header)
    if not sep or 'submenu "' in rest:
        return text
    entry = re.compile(r'^menuentry "Playtronics - Configuration (\d+) \((\d{4}-\d\d-\d\d) - [^"\n]*\)"([^\n]*\{\n(?:[^\n]*\n)*?^\}\n)\n?', re.M)
    rows = []
    while match := entry.match(rest):
        rows.append(match.groups())
        rest = rest[match.end():]
    if not rows or not rest.startswith("}\n"):
        return text
    current = re.search(r'^menuentry "Playtronics" [^\n]*\{\n.*?^\}\n', before, re.M | re.S)
    if not current:
        return text
    init = re.search(r' init=(/nix/store/[^ ]+/init) ', current[0])
    if not init:
        return text
    active = next((row for row in rows if init[0] in row[2]), None)
    if not active:
        return text
    title = f'PLAYTRONICS    /    Generation {active[0]}    /    Default'
    before = before.replace('menuentry "Playtronics" ', f'menuentry "{title}" ', 1)
    history = ''.join(f'menuentry "Generation {number}    /    {date}"{body}\n'
                      for number, date, body in rows if number != active[0])
    return before + history + rest[2:]


if __name__ == "__main__":
    path = Path("/boot/grub/grub.cfg")
    original = path.read_text()
    updated = menu(original)
    if updated != original:
        tmp = path.with_suffix(".new")
        tmp.write_text(updated)
        subprocess.run([sys.argv[1], tmp], check=True)
        tmp.replace(path)
    else:
        print("Playtronics: retaining the standard GRUB generation submenu", file=sys.stderr)
