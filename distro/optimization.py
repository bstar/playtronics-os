"""PLAYTRONICS Optimization. Game preferences are local to the login."""
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import threading

HOME = Path.home()
SETTINGS = Path(os.environ.get("XDG_CONFIG_HOME") or HOME / ".config") / "playtronics/gaming.json"
DEFAULT = {"gamemode": False, "hud": False, "limit": 0, "scale": "Native",
           "size": "1920x1080", "fullscreen": False}
CHOICES = {"limit": (0, 30, 40, 60, 90, 120, 144, 165, 240),
           "scale": ("Native", "FSR", "NIS", "Integer"),
           "size": ("1280x720", "1920x1080", "2560x1440", "3840x2160")}
CHANNELS = {"stable": ("Stable", "Default • everyday use"),
            "zen": ("Performance", "Linux Zen • desktop and gaming"),
            "lts": ("LTS", "Older long-term branch • check hardware support"),
            "latest": ("Experimental", "Latest upstream kernel in this release")}


def load():
    try:
        values = json.loads(SETTINGS.read_text())
        if not isinstance(values, dict):
            return DEFAULT.copy()
    except (ValueError, OSError):
        return DEFAULT.copy()
    result = DEFAULT.copy()
    for key, default in DEFAULT.items():
        value = values.get(key)
        if type(value) is type(default) and (key not in CHOICES or value in CHOICES[key]):
            result[key] = value
    return result


def save(settings):
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=SETTINGS.parent, delete=False) as f:
        json.dump(settings, f)
    os.replace(f.name, SETTINGS)


def launch(settings, args):
    if not args:
        raise ValueError("Usage: pt-game PROGRAM [ARGUMENTS...]")
    cmd = list(args)
    env = os.environ.copy()
    scale = settings["scale"]
    nested = scale != "Native" or settings["fullscreen"]
    if settings["hud"] or settings["limit"]:
        env["MANGOHUD_CONFIG"] = ",".join([
            "fps,frametime,frame_timing,gpu_stats,cpu_stats" if settings["hud"] else "no_display",
            "fps_limit=" + str(settings["limit"])])
        if not nested:
            cmd = ["mangohud", *cmd]
    if nested:
        w, h = map(int, settings["size"].split("x"))
        divisor = 2 if scale == "Integer" else 1.5 if scale != "Native" else 1
        cmd = ["gamescope", "--expose-wayland",
               *(["--mangoapp"] if settings["hud"] else []),
               *(["-r", str(settings["limit"])] if settings["limit"] else []),
               "-W", str(w), "-H", str(h), "-w", str(int(w/divisor)),
               "-h", str(int(h/divisor)), *(["-f"] if settings["fullscreen"] else []),
               *(["-S", "integer", "-F", "nearest"] if scale == "Integer" else
                 ["-F", scale.lower()] if scale != "Native" else []), "--", *cmd]
    if settings["gamemode"]:
        cmd.insert(0, "gamemoderun")
    return cmd, env


def probe(args, pattern):
    try:
        p = subprocess.run(args, capture_output=True, text=True, errors="replace", timeout=12)
        found = re.findall(pattern, p.stdout, re.M)
        return " • ".join(dict.fromkeys(item.strip() for item in found)) or "Unavailable"
    except (OSError, subprocess.TimeoutExpired):
        return "Unavailable"


def graphics():
    gl = probe(["glxinfo", "-B"], r"^OpenGL renderer string: (.+)$")
    if gl == "Unavailable":
        gl = probe(["eglinfo", "-B"], r"^OpenGL core profile renderer: (.+)$")
    vk = probe(["vulkaninfo", "--summary"], r"^\s*deviceName\s*= (.+)$")
    return gl, vk


if __name__ == "__main__" and sys.argv[1:2] == ["--game"]:
    try:
        cmd, env = launch(load(), sys.argv[2:])
        os.execvpe(cmd[0], cmd, env)
    except (ValueError, OSError) as error:
        sys.exit(str(error))

if __name__ == "__main__" and sys.argv[1:] == ["--diagnose"]:
    print(json.dumps(dict(zip(("OpenGL", "Vulkan"), graphics()))))
    sys.exit()

if __name__ == "__main__":
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, Gtk, GLib
    GLib.set_prgname("playtronics-optimization")
    Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
    css = Gtk.CssProvider()
    css.load_from_data(b"""
    window { background:#171b21; color:white; }
    label { color:#edf1f6; font:15px Sans; }
    .title { font:bold 26px Sans; }
    .caption { font:bold 12px Sans; letter-spacing:2px; color:#ff92d6; }
    .hint { color:#b4becb; font:14px Sans; }
    .card { background:#222831; border-radius:12px; padding:15px; }
    button, entry { background:#2b323d; border:1px solid #434b58; padding:7px 12px; border-radius:8px; }
    button:hover, button:checked { background:#51334b; border-color:#ff92d6; }
    button:focus, entry:focus { border-color:#ff92d6; }
    .primary, switch:checked { background:#ff92d6; }
    .primary label { color:#15191f; font-weight:bold; }
    button:disabled label { color:#818a99; }
    """)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, 600)


def label(text, style=""):
    item = Gtk.Label(label=text, xalign=0)
    item.set_line_wrap(True)
    item.set_max_width_chars(65)
    if style:
        item.get_style_context().add_class(style)
    return item


def button(text, callback, primary=False):
    item = Gtk.Button(label=text)
    item.connect("clicked", lambda _: callback())
    if primary:
        item.get_style_context().add_class("primary")
    return item


def column(card=False):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    if card:
        box.get_style_context().add_class("card")
    return box


def row(parent, title, widget, detail=""):
    box = Gtk.Box(spacing=12)
    labels = column()
    labels.set_spacing(3)
    heading = label(title)
    labels.add(heading)
    if detail:
        labels.add(label(detail, "hint"))
    box.pack_start(labels, True, True, 0)
    widget.set_valign(Gtk.Align.CENTER)
    box.pack_end(widget, False, False, 0)
    parent.add(box)
    return heading


def read(path, fallback="stable"):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return fallback


class Optimization:
    def __init__(self):
        self.win = Gtk.Window(title="Optimization", decorated=False)
        self.win.set_default_size(764, 620)
        self.busy = False
        self.win.connect("delete-event", lambda *_: self.busy)
        self.win.connect("destroy", Gtk.main_quit)
        body = column()
        body.set_border_width(24)
        self.win.add(body)
        identity = Gtk.Box(spacing=6)
        identity.add(Gtk.Image.new_from_file("/etc/playtronics/ribbon.png"))
        identity.add(label("PLAYTRONICS    /    SYSTEM", "caption"))
        body.add(identity)
        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_homogeneous(False)
        tabs = Gtk.StackSwitcher(stack=self.stack)
        row(body, "Optimization", tabs).get_style_context().add_class("title")

        self.status = label("", "hint")
        self.status.set_lines(2)
        self.settings = load()
        for name, build in (("Gaming", self.gaming), ("Kernel", self.kernel), ("Graphics", self.gpu)):
            panel = column()
            build(panel)
            self.stack.add_titled(panel, name, name)
        body.pack_start(self.stack, True, True, 0)
        body.add(self.status)
        self.win.show_all()
        if len(sys.argv) == 2 and sys.argv[1] in ("--kernel", "--graphics"):
            self.stack.set_visible_child_name(sys.argv[1][2:].title())
        self.refresh()

    def gaming(self, panel):
        panel.add(label("Only games launched through pt-game use these settings.", "hint"))
        card = column(True)
        panel.add(card)
        self.inputs = {}
        for key, title, hint in [
            ("gamemode", "GameMode", "Request performance tuning while the game runs."),
            ("hud", "Performance overlay", "Show FPS, frame times and GPU / CPU usage."),
            ("limit", "Frame limit", "MangoHud • supported OpenGL and Vulkan games"),
            ("scale", "Upscaling", "Gamescope • FSR and NIS render at two-thirds resolution."),
            ("size", "Gamescope output", "Used for upscaling or a fullscreen session."),
            ("fullscreen", "Fullscreen session", "Run the game inside Gamescope.")]:
            if key in CHOICES:
                control = Gtk.ComboBoxText()
                for value in CHOICES[key]:
                    control.append(str(value), ("Off" if not value else str(value) + " FPS") if key == "limit" else value)
                control.set_active_id(str(self.settings[key]))
            else:
                control = Gtk.Switch(active=self.settings[key])
            self.inputs[key] = control
            row(card, title, control, hint)
        bar = Gtk.Box(spacing=10)
        bar.add(button("Reset", self.reset))
        bar.add(button("Copy Steam launch option", self.copy))
        bar.pack_end(button("Save settings", self.apply, True), False, False, 0)
        panel.add(bar)

    def reset(self):
        for key, value in DEFAULT.items():
            control = self.inputs[key]
            if key in CHOICES:
                control.set_active_id(str(value))
            else:
                control.set_active(value)
        self.apply()

    def copy(self):
        Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text("pt-game %command%", -1)
        self.status.set_text("Copied pt-game %command% for the game's launch options.")

    def apply(self):
        values = {}
        for key, control in self.inputs.items():
            values[key] = control.get_active_id() if key in CHOICES else control.get_active()
        values["limit"] = int(values["limit"])
        try:
            save(values)
            self.status.set_text("Saved for your next launch with pt-game.")
        except OSError as e:
            self.status.set_text(str(e))

    def kernel(self, panel):
        active = read("/run/current-system/etc/playtronics/kernel")
        pending = read("/nix/var/nix/profiles/system/etc/playtronics/kernel", active)
        versions = json.loads(read("/etc/playtronics/kernels.json", "{}"))
        self.running = label(f"Running   {platform.release()}   /   {active}       Next boot   {pending}")
        panel.add(self.running)
        group = None
        card = column(True)
        panel.add(card)
        self.radios = {}
        for key, (title, detail) in CHANNELS.items():
            radio = Gtk.RadioButton.new_from_widget(group)
            group = radio
            radio.set_active(key == pending)
            self.radios[key] = radio
            row(card, title + "   " + versions.get(key, ""), radio, detail)
        live = Path("/etc/playtronics-live").exists()
        panel.add(label("Kernel changes require an installed system." if live else
                        "Enroll in development updates first. Changes take effect on restart. The boot menu retains previous generations.", "hint"))
        actions = Gtk.Box(spacing=10)
        self.rollback = button("Roll back system", lambda: self.authorize("rollback"))
        self.stage = button("Stage kernel", lambda: self.authorize("kernel"), True)
        actions.add(self.rollback)
        actions.pack_end(self.stage, False, False, 0)
        actions.set_sensitive(not live)
        self.actions = actions
        panel.add(actions)

    def authorize(self, action):
        channel = next(k for k, radio in self.radios.items() if radio.get_active())
        dialog = Gtk.Dialog(title="Administrator approval", transient_for=self.win, modal=True)
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Confirm", Gtk.ResponseType.OK)
        box = dialog.get_content_area()
        box.set_border_width(18)
        box.set_spacing(12)
        box.add(label("Restore the entire previous system generation?" if action == "rollback" else
                      f"Stage the signed {CHANNELS[channel][0]} system for next boot?"))
        secret = Gtk.Entry(visibility=False, placeholder_text="Administrator password")
        box.add(secret)
        dialog.set_default_response(Gtk.ResponseType.OK)
        secret.set_activates_default(True)
        dialog.show_all()
        ok = dialog.run() == Gtk.ResponseType.OK
        password = secret.get_text()
        secret.set_text("")
        dialog.destroy()
        if not ok:
            return
        self.busy = True
        self.actions.set_sensitive(False)
        self.status.set_text("Verifying and staging the system…")
        command = ["/run/wrappers/bin/sudo", "-k", "-S", "-p", "", "--", "/run/current-system/sw/bin/playtronics", action]
        if action == "kernel":
            command.append(channel)

        def run():
            try:
                proc = subprocess.run(command, input=password + "\n", text=True, stdout=subprocess.PIPE,
                                      stderr=subprocess.STDOUT, errors="replace")
                message = (proc.stdout.strip().splitlines() or ["Operation failed."])[-1]
                GLib.idle_add(self.finished, proc.returncode, message)
            except OSError as e:
                GLib.idle_add(self.finished, 1, str(e))
        threading.Thread(target=run, daemon=True).start()

    def finished(self, failed, message):
        self.busy = False
        self.actions.set_sensitive(True)
        if not failed:
            next_kernel = read("/nix/var/nix/profiles/system/etc/playtronics/kernel")
            self.running.set_text(f"Running   {platform.release()}       Next boot   {next_kernel}")
            self.radios[next_kernel].set_active(True)
        self.status.set_text(message[:220])

    def gpu(self, panel):
        box = column(True)
        self.gl = label("Checking…", "hint")
        self.vk = label("Checking…", "hint")
        for title, value in [("OpenGL renderer", self.gl), ("Vulkan devices", self.vk)]:
            box.add(label(title))
            box.add(value)
        panel.add(box)
        panel.add(label("VirGL shares host OpenGL. Venus exposes Vulkan to supported guests. A software renderer such as llvmpipe uses the CPU.", "hint"))
        panel.add(button("Refresh devices", self.refresh))
        panel.add(button("Test Vulkan • 300 frames", self.cube))
        panel.add(label(f"System disk   {shutil.disk_usage('/').free / 2**30:.1f} GiB free", "hint"))

    def refresh(self):
        def work():
            gl, vk = graphics()
            GLib.idle_add(self.gl.set_text, gl)
            GLib.idle_add(self.vk.set_text, vk)
        threading.Thread(target=work, daemon=True).start()

    def cube(self):
        def run():
            try:
                p = subprocess.run(["pt-game", "vkcube", "--wsi", "wayland", "--c", "300"], timeout=90)
                message = "Vulkan test completed." if not p.returncode else "Vulkan test failed. Check device support and gaming settings."
            except (OSError, subprocess.TimeoutExpired) as e:
                message = str(e)
            GLib.idle_add(self.status.set_text, message)
        threading.Thread(target=run, daemon=True).start()


if __name__ == "__main__":
    Optimization()
    Gtk.main()
