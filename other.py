"""Settings window for SDDM and GDM."""
import configparser, os, subprocess, tempfile
from gi.repository import Gtk, Gdk

def apply(script, *args):
    try: return subprocess.run(["pkexec", "sh", "-ec", script, "sh", *args]).returncode == 0
    except OSError: return False

def temp(text):
    with tempfile.NamedTemporaryFile("w", delete=False) as f: f.write(text)
    return f.name

def run(dm):
    win = Gtk.Window(title=f"Login screen settings ({dm.upper()})", border_width=28)
    grid = Gtk.Grid(row_spacing=14, column_spacing=24); win.add(grid)
    status = Gtk.Label()
    def row(i, text, w):
        grid.attach(Gtk.Label(label=text, xalign=0), 0, i, 1, 1); grid.attach(w, 1, i, 1, 1); return w
    if dm == "sddm":
        conf = "/usr/share/sddm/themes/m3/theme.conf"
        c = configparser.ConfigParser(interpolation=None)
        c.read_dict({"General": {"accent": "#a8c7fa", "background": "#111318", "text": "#e2e2e9", "wallpaper": ""}})
        c.read(conf); s = c["General"]
        buttons = {}
        for i, key in enumerate(("accent", "background", "text")):
            x = Gdk.RGBA(); x.parse(s[key]); buttons[key] = row(i, key.capitalize() + " color", Gtk.ColorButton(rgba=x))
        wall = row(3, "Wallpaper", Gtk.FileChooserButton(title="Choose wallpaper"))
        def save(_):
            for key, b in buttons.items():
                x = b.get_rgba(); s[key] = "#%02x%02x%02x" % (int(x.red*255), int(x.green*255), int(x.blue*255))
            path = wall.get_filename() or ""
            if path:
                s["wallpaper"] = "/usr/share/sddm/themes/m3/wallpaper" + os.path.splitext(path)[1]
            with tempfile.NamedTemporaryFile("w", delete=False) as f: c.write(f)
            ok = apply('[ -d "$(dirname "$2")" ]; install -m644 "$1" "$2"; [ -z "$3" ] || install -m644 "$3" "$4"',
                       f.name, conf, path, s["wallpaper"])
            status.set_text("Saved. Log out to see it." if ok else "Not saved. Is the SDDM theme installed?")
    else:
        dark = row(0, "Dark mode", Gtk.Switch(active=True, halign=1))
        seconds = row(1, "Show seconds", Gtk.Switch(halign=1))
        msg = row(2, "Login message", Gtk.Entry(text="Welcome"))
        def save(_):
            text = msg.get_text().replace("\\", "\\\\").replace("'", "\\'")
            data = ("[org/gnome/desktop/interface]\ncolor-scheme='%s'\nclock-show-seconds=%s\n\n"
                    "[org/gnome/login-screen]\nbanner-message-enable=%s\nbanner-message-text='%s'\n") % (
                    "prefer-dark" if dark.get_active() else "default", str(seconds.get_active()).lower(),
                    str(bool(text)).lower(), text)
            ok = apply('[ -e /etc/dconf/profile/gdm ]; install -Dm644 "$1" /etc/dconf/db/gdm.d/99-m3; dconf update', temp(data))
            status.set_text("Saved. Reboot to see it." if ok else "Not saved. Run install.sh first.")
    b = Gtk.Button(label="Save changes"); b.connect("clicked", save)
    grid.attach(b, 0, 5, 2, 1); grid.attach(status, 0, 6, 2, 1)
    win.connect("destroy", Gtk.main_quit); win.show_all(); Gtk.main()
