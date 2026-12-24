"""Playtronics Wayland greeter. Authentication stays in greetd/PAM."""
import json
import os
import socket
import struct
import sys


def exchange(stream, **request):
    data = json.dumps(request).encode()
    stream.write(struct.pack("=I", len(data)) + data)
    stream.flush()
    size, = struct.unpack("=I", stream.read(4))
    if size > 1048576:
        raise ValueError("oversized greetd message")
    return json.loads(stream.read(size))


def login(stream, session, user, password=None):
    reply = exchange(stream, type="create_session", username=user)
    while reply["type"] == "auth_message":
        kind = reply["auth_message_type"]
        answer = None
        if kind == "secret":
            if password is None:
                return False
            answer, password = password, None
        elif kind == "visible":
            answer = user
        reply = exchange(stream, type="post_auth_message_response", response=answer)
    if reply["type"] != "success":
        return False
    return exchange(stream, type="start_session", cmd=[session],
                    env=["XDG_SESSION_TYPE=wayland"])["type"] == "success"


def welcome(session, user):
    import gi
    gi.require_version("Gtk", "3.0")
    gi.require_version("Gdk", "3.0")
    from gi.repository import Gdk, GdkPixbuf, Gtk

    css = Gtk.CssProvider()
    css.load_from_data(("""window { background: #12151a url('file://ART/arcade.png') repeat; }
    .card { background: #191d24; border: 1px solid #353d49; border-radius: 18px; padding: 42px 54px; }
    label { font: 15px Sans; color: #c3cbd8; }
    .caption { font: bold 12px Monospace; letter-spacing: 2px; color: #a7b4c6; }
    .error { color: #ff9187; }
    entry, button { border-radius: 8px; padding: 10px; box-shadow: none; text-shadow: none; }
    entry { background: #101318; border: 1px solid #68788d; color: white; font: 18px Sans; }
    button { background: #ff92d6; border: 1px solid #ff92d6; }
    button:hover, button:focus { background: #ffb5e3; border-color: #ffe1f4; }
    button label { color: #15191f; font: bold 16px Sans; }
    """).replace("ART/", ART + "/").encode())
    Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), css, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
    live = user == "live"
    window = Gtk.Window(title="Playtronics")
    window.set_decorated(False)
    window.fullscreen()
    window.connect("delete-event", lambda *_: True)
    card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=20,
                   halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
    card.get_style_context().add_class("card")
    window.add(card)
    logo = GdkPixbuf.Pixbuf.new_from_file_at_scale(ART + "/wordmark.png", 330, -1, True)
    card.add(Gtk.Image.new_from_pixbuf(logo))
    heading = Gtk.Label(label="LIVE SESSION" if live else "SIGN IN   /   " + user.upper())
    heading.get_style_context().add_class("caption")
    card.add(heading)
    secret = Gtk.Entry(visibility=False, placeholder_text="Password")
    if live:
        card.add(Gtk.Label(label="Try the desktop. Choose INSTALL when ready."))
    else:
        card.add(secret)
    submit = Gtk.Button(label="Start desktop   →" if live else "Sign in   →")
    card.add(submit)
    note = Gtk.Label(label="Ctrl + Alt + F2    ·    Recovery console")
    card.add(note)

    def attempt(*_):
        password = None if live else secret.get_text()
        secret.set_text("")
        submit.set_sensitive(False)
        try:
            with socket.socket(socket.AF_UNIX) as sock:
                sock.connect(os.environ["GREETD_SOCK"])
                with sock.makefile("rwb") as stream:
                    if login(stream, session, user, password):
                        Gtk.main_quit()
                        return
        except (OSError, ValueError, struct.error):
            pass
        note.get_style_context().add_class("error")
        note.set_text("Sign-in failed. Please try again.")
        submit.set_sensitive(True)
        (submit if live else secret).grab_focus()

    submit.connect("clicked", attempt)
    secret.connect("activate", attempt)
    window.show_all()
    (submit if live else secret).grab_focus()
    Gtk.main()


if __name__ == "__main__":
    welcome(*sys.argv[1:])
