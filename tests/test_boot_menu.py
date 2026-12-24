import runpy
import unittest

menu = runpy.run_path("distro/brand/boot-menu.py")["menu"]


def entry(name, kernel):
    return (f'menuentry "{name}" --class os {{\n'
            f'  linux /vmlinuz init=/nix/store/{kernel}/init quiet\n'
            f'  initrd /{kernel}.img\n}}\n\n')


def config(default):
    return (entry("Playtronics", default) +
            'submenu "Playtronics - All configurations" --class submenu {\n' +
            entry("Playtronics - Configuration 2 (2026-12-23 - version)", "new") +
            entry("Playtronics - Configuration 1 (2026-12-22 - version)", "old") +
            '}\n')


class GenerationMenu(unittest.TestCase):
    def test_current_first_including_after_rollback(self):
        for kernel, number in [("old", 1), ("new", 2)]:
            output = menu(config(kernel))
            self.assertNotIn("submenu", output)
            self.assertIn(f"Generation {number}    /    Default", output.splitlines()[0])
            self.assertIn(f"Generation {3-number}    /    2026", output)
            for k in ("old", "new"):
                self.assertEqual(output.count(f"init=/nix/store/{k}/init"), 1)
                self.assertEqual(output.count(f"initrd /{k}.img"), 1)

    def test_unknown_layout_is_unchanged(self):
        for text in (config("unlisted"), config("old").replace("Configuration", "Unknown"),
                     config("old") + 'submenu "Extra" {\n}\n'):
            self.assertEqual(menu(text), text)
