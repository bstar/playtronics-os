"""Live-only Wayland installer. Only the fixed helper runs with privileges."""
import re
import secrets
import unicodedata
from pathlib import Path
import subprocess
import threading
import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gdk, GdkPixbuf, Gio, GLib, Gtk

HELPER = ["/run/wrappers/bin/sudo", "-n", "/run/current-system/sw/bin/playtronics-install"]
CSS = """
window, .panel { background: #191d24; color: #f1f3f6; }
label { color: #f1f3f6; font: 15px Sans; }
 .rail { background: #12151a url("file://ART/arcade.png") repeat; border-right: 1px solid #303844; }
.caption { font: bold 11px Monospace; letter-spacing: 2px; color: #94a3b8; }
.step, .active, .done { padding: 11px 12px; border-radius: 7px; font: bold 14px Sans; }
.step { color: #94a3b8; }
.active { color: #ff92d6; background: #3e283c; }
.done { color: #74f1b9; }
progressbar trough { background: #101318; border: none; min-height: 6px; }
progressbar progress { background: #ff92d6; min-height: 6px; border: none; }
entry { background: #11151a; }

.title { font: bold 26px Sans; }
.hint { color: #b8c2cf; font: 14px Sans; }
.warn { color: #ffb477; }
button, entry, combobox button { background: #272d37; color: #f4f5f8;
  border: 1px solid #414955; border-radius: 7px; padding: 7px 12px; box-shadow: none; text-shadow: none; }
button:hover { background: #394350; }
.primary:hover, .primary:focus { background: #ffb5e3; border-color: #ffe1f4; }
button:focus, entry:focus, combobox button:focus { border-color: #ff92d6; }
.primary { background: #ff92d6; border-color: #ff92d6; }
.primary label { color: #15191f; font-weight: bold; }
menu, menuitem { background: #272d37; color: white; }
menuitem:hover { background: #414955; }
""".replace("ART/", ART + "/").encode()


def label(text, style=None):
    item = Gtk.Label(label=text, xalign=0)
    item.set_line_wrap(True)
    item.set_max_width_chars(52)
    if style:
        item.get_style_context().add_class(style)
    return item


def button(text, action, primary=False):
    item = Gtk.Button(label=text)
    item.connect("clicked", lambda _: action())
    if primary:
        item.get_style_context().add_class("primary")
    return item


def combo(items):
    item = Gtk.ComboBoxText()
    for key, title in items:
        item.append(key, title)
    item.set_active(0)
    return item


class Setup(Gtk.ApplicationWindow):
    busy = False

    def __init__(self, application):
        super().__init__(application=application, title="Install Playtronics", decorated=False)
        self.set_show_menubar(False)
        self.connect("delete-event", lambda *_: self.busy)
        self.set_default_size(818, 500)
        self.language = combo([("en_US", "English (US)"), ("en_GB", "English (UK)"),
                               ("de_DE", "Deutsch"), ("es_ES", "Español"), ("fr_FR", "Français"),
                               ("it_IT", "Italiano"), ("pt_BR", "Português (Brasil)")])
        self.layout = combo([("us", "US"), ("gb", "UK"), ("de", "German"), ("es", "Spanish"),
                             ("fr", "French"), ("it", "Italian"), ("br", "Brazilian")])
        zones = sorted(line.split("\t")[2] for line in Path("/etc/zoneinfo/zone.tab").read_text().splitlines()
                       if line and not line.startswith("#"))
        self.zone = combo([(z, z.replace("_", " ")) for z in ["UTC", *zones]])
        self.zone.set_popup_fixed_width(True)
        local = str(Path("/etc/localtime").resolve()).partition("/zoneinfo/")[2]
        # Use only existing local network information. Never query a location service.
        if local not in zones:
            try:
                dhcp = subprocess.run(["nmcli", "-t", "-f", "DHCP4.OPTION,DHCP6.OPTION",
                                       "device", "show"], capture_output=True, text=True, timeout=2)
                for line in dhcp.stdout.splitlines():
                    key, _, value = line.partition(" = ")
                    if key.endswith(("tzdb_timezone", "tzdb-timezone")) and value in zones:
                        local = value
                        break
            except (OSError, subprocess.TimeoutExpired):
                pass
        if local in zones:
            self.zone.set_active_id(local)
        self.display_name = Gtk.Entry(max_length=80, placeholder_text="Optional")
        self.account = Gtk.Entry(max_length=31, placeholder_text="Your sign-in name")
        self.suggestion = ""
        self.display_name.connect("changed", self.suggest)
        self.reserved = {"live", "root", *Path("/etc/playtronics-reserved-users").read_text().split()}
        self.computer = Gtk.Entry(max_length=63)
        self.computer.set_text("playtronics-" + secrets.token_hex(3))
        self.campfire = Gtk.Switch(halign=Gtk.Align.START)
        self.drive = Gtk.ComboBoxText()
        self.fs = combo([("ext4", "ext4   ·   Recommended"), ("btrfs", "Btrfs   ·   Transparent compression")])
        self.profile = combo([("desktop", "Desktop   ·   STAR essentials"),
                              ("developer", "Developer   ·   FLUX, SCREEN, Git, Make and GCC")])
        self.password, self.repeat = [Gtk.Entry(visibility=False, max_length=128) for _ in range(2)]
        self.password.set_placeholder_text("At least 10 characters")
        self.repeat.set_placeholder_text("Enter it again")
        self.token = Gtk.Entry(visibility=False)
        self.token.set_placeholder_text("Optional read token")
        self.token.connect("activate", lambda _: self.review())
        self.repeat.connect("activate", lambda _: self.storage())
        self.refresh()
        self.region()

    def refresh(self):
        self.drive.remove_all()
        result = subprocess.run(HELPER + ["--list"], capture_output=True, text=True)
        for line in result.stdout.splitlines():
            name, seq, description = line.split(maxsplit=2)
            self.drive.append(name + " " + seq, f"/dev/{name}   ·   {description}")
        self.drive.set_active(0)
        self.problem = result.stderr.strip() or "No eligible drive. Connect a blank internal drive of at least 20 GiB."

    def page(self, step, title):
        # Keep the editable widgets alive across review and Back. GTK destroys
        # children left inside a removed page, including their combo models.
        for field in (self.drive, self.fs, self.profile, self.password, self.repeat, self.token,
                      self.account, self.display_name, self.computer, self.language, self.layout,
                      self.zone, self.campfire):
            if field.get_parent():
                field.get_parent().remove(field)
        if self.get_child():
            self.remove(self.get_child())
        layout = Gtk.Box()
        self.add(layout)
        rail = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        rail.get_style_context().add_class("rail")
        layout.add(rail)
        navigation = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        navigation.set_border_width(22)
        rail.pack_start(navigation, True, True, 0)
        logo = GdkPixbuf.Pixbuf.new_from_file_at_scale(ART + "/wordmark.png", 185, -1, True)
        mark = Gtk.Image.new_from_pixbuf(logo)
        mark.set_margin_bottom(42)
        navigation.add(mark)
        for index, name in enumerate(("Welcome", "Account", "Storage", "Experience", "Review", "Install", "Finish"), 1):
            state = "active" if index == step else "done" if index < step else "step"
            text = "✓" if index < step else f"{index:02d}"
            item = label(f"{text}     {name}", state)
            item.set_line_wrap(False)
            navigation.add(item)
        navigation.pack_end(label("LIVE SESSION", "caption"), False, False, 0)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_border_width(24)
        layout.pack_start(box, True, True, 0)
        box.add(label(title, "title"))
        self.body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.pack_start(self.body, True, True, 0)
        self.message = label("", "warn")
        box.add(self.message)
        self.actions = Gtk.Box(spacing=10)
        box.add(self.actions)

    def form(self, fields):
        grid = Gtk.Grid(column_spacing=18, row_spacing=9)
        for n, (title, field) in enumerate(fields):
            grid.attach(label(title), 0, n, 1, 1)
            field.set_hexpand(True)
            grid.attach(field, 1, n, 1, 1)
        self.body.add(grid)

    def next_page(self, action, back=None, focus=None, title="Continue"):
        if back:
            self.actions.add(button("Back", back))
        forward = button(title, action, True)
        self.actions.pack_end(forward, False, False, 0)
        self.show_all()
        (focus or forward).grab_focus()

    def region(self):
        self.page(1, "Welcome to Playtronics")
        self.body.add(label("Choose the defaults for your installed system.", "hint"))
        self.form([("Language", self.language), ("Keyboard", self.layout), ("Time zone", self.zone)])
        self.body.add(label("Setup uses the live keyboard. Your selected layout takes effect at sign-in. Apps use the selected language where available.", "hint"))
        self.next_page(self.identity)

    def suggest(self, field):
        if self.account.get_text() in ("", self.suggestion):
            letters = unicodedata.normalize("NFKD", field.get_text()).encode("ascii", "ignore").decode().lower()
            self.suggestion = re.sub("[^a-z]", "", letters.split(" ")[0])[:31]
            self.account.set_text(self.suggestion)

    def identity(self):
        self.page(2, "Your computer")
        self.form([("Full name", self.display_name), ("Username", self.account),
                   ("Computer name", self.computer), ("Password", self.password),
                   ("Confirm password", self.repeat)])
        self.body.add(label("This local account can administer your computer. No online account is required.", "hint"))
        self.next_page(self.storage, self.region, self.display_name)

    def storage(self):
        name = self.account.get_text()
        if not re.fullmatch("[a-z][a-z0-9_-]{0,30}", name) or name in self.reserved:
            return self.message.set_text("Choose an available username starting with a lowercase letter. Use lowercase letters, digits, - or _.")
        if re.search(r"[:,\x00-\x1f\x7f]", self.display_name.get_text()):
            return self.message.set_text("Remove commas, colons and control characters from your name.")
        host = self.computer.get_text()
        if not re.fullmatch("[a-z]([a-z0-9-]{0,61}[a-z0-9])?", host) or host == "localhost":
            return self.message.set_text("Choose a computer name starting with a letter. Use lowercase letters, numbers and internal hyphens.")
        if len(self.password.get_text()) < 10:
            return self.message.set_text("Use at least 10 characters for your password.")
        if self.password.get_text() != self.repeat.get_text():
            return self.message.set_text("The passwords differ. Please enter them again.")
        self.page(3, "Choose a drive")
        self.body.add(label("Setup uses an entire blank internal drive."))
        self.form([("Install on", self.drive), ("File system", self.fs)])
        self.body.add(label("A 1 GiB EFI partition holds the boot menu. The rest is for your system and personal files. Disk encryption is unavailable in this preview.", "hint"))
        self.actions.add(button("Refresh drives", self.reload))
        if not self.drive.get_active_id():
            self.message.set_text(self.problem)
        self.next_page(self.experience, self.identity, self.fs)

    def reload(self):
        self.refresh()
        self.message.set_text("" if self.drive.get_active_id() else self.problem)

    def experience(self):
        if not self.drive.get_active_id():
            return self.message.set_text(self.problem)
        self.page(4, "Make it yours")
        self.form([("Software", self.profile), ("Campfire", self.campfire)])
        self.body.add(label("Both profiles include STAR/WM, PORT, FOLD and AMP. Campfire adds a reader to the panel.", "hint"))
        self.form([("Development updates", self.token)])
        self.body.add(label("Enter a private read token to check the publisher before installation. Leave it blank to enroll later.", "hint"))
        self.next_page(self.review, self.storage, self.profile, "Review installation")

    def review(self):
        if self.token.get_text() and not re.fullmatch("[a-f0-9]{64}", self.token.get_text()):
            return self.message.set_text("Enter the 64-character development read token or leave it blank.")
        self.name = self.drive.get_active_id().split()[0]
        self.page(5, "Review your installation")
        self.form([("Computer", label(self.account.get_text() + "  /  " + self.computer.get_text())),
                   ("Region", label(self.language.get_active_id() + "  ·  " + self.layout.get_active_id().upper() + "  ·  " + self.zone.get_active_id())),
                   ("Drive", label(self.drive.get_active_text())),
                   ("Storage", label(self.fs.get_active_id() + "  ·  Unencrypted")),
                   ("Software", label(self.profile.get_active_id().title() + (" + Campfire" if self.campfire.get_active() else ""))),
                   ("Updates", label("Private development feed" if self.token.get_text() else "Enroll later"))])
        self.body.add(label("This erases the selected drive. Check your backup first.", "warn"))
        self.confirm = Gtk.Entry()
        self.confirm.connect("activate", lambda _: self.start())
        self.form([(f"Type INSTALL {self.name}", self.confirm)])
        self.next_page(self.start, self.experience, self.confirm, "Install system")

    def start(self):
        if self.busy:
            return
        if self.confirm.get_text() != "INSTALL " + self.name:
            return self.message.set_text("Type the exact confirmation shown next to the field.")
        self.busy = True
        variant = self.fs.get_active_id() + "-" + self.profile.get_active_id()
        data = f"{self.drive.get_active_id()} {variant}\n{self.confirm.get_text()}\n{self.password.get_text()}\n"
        data += self.token.get_text() + "\n"
        fields = [self.account.get_text(), self.display_name.get_text(), self.computer.get_text(),
                  self.language.get_active_id(), self.layout.get_active_id(), self.zone.get_active_id(),
                  "on" if self.campfire.get_active() else "off"]
        data += "\n".join(fields) + "\n"
        self.token.set_text("")
        self.password.set_text("")
        self.repeat.set_text("")
        self.page(6, "Installing Playtronics")
        self.body.add(label(self.drive.get_active_text(), "hint"))
        self.status = label("Checking the drive")
        self.body.add(self.status)
        self.bar = Gtk.ProgressBar()
        self.body.add(self.bar)
        self.body.add(label("Keep this computer powered on until setup finishes.", "hint"))
        self.show_all()
        GLib.timeout_add(120, self.pulse)
        threading.Thread(target=self.install, args=(data,), daemon=True).start()

    def pulse(self):
        if self.busy:
            self.bar.pulse()
        return self.busy

    def install(self, data):
        last = ""
        try:
            with subprocess.Popen(HELPER + ["--wizard"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.STDOUT, text=True, errors="replace") as proc:
                proc.stdin.write(data)
                proc.stdin.close()
                for line in proc.stdout:
                    if line.startswith("STEP "):
                        GLib.idle_add(self.status.set_text, line[5:].strip())
                    if line.strip():
                        last = line.strip()
                ok = proc.wait() == 0
        except OSError as exc:
            ok, last = False, str(exc)
        GLib.idle_add(self.finish, ok, last)

    def finish(self, ok, last):
        self.busy = False
        self.page(7 if ok else 6, "Playtronics is ready" if ok else "Installation stopped")
        if ok:
            self.body.add(label("Shut down, remove the installation media and start your computer. Sign in as " + self.account.get_text() + "."))
            self.actions.pack_end(button("Shut down", lambda: subprocess.Popen(["systemctl", "poweroff"]), True), False, False, 0)
        else:
            self.body.add(label(last[:350], "warn"))
            self.body.add(label("Check the drive before retrying. A partial installation may have left partitions."))
        self.actions.add(button("Return to desktop", self.destroy))
        self.show_all()


if __name__ == "__main__":
    Gtk.Settings.get_default().set_property("gtk-application-prefer-dark-theme", True)
    css = Gtk.CssProvider()
    css.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    GLib.set_prgname("org.playtronics.Setup")
    app = Gtk.Application(application_id="org.playtronics.Setup", flags=Gio.ApplicationFlags.NON_UNIQUE)
    app.connect("activate", lambda application: Setup(application).present())
    raise SystemExit(app.run([]))
