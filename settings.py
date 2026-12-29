#!/usr/bin/env python3
"""Settings app for M3 Greeter. Author: Adithya. Use --dm lightdm|sddm|gdm to override detection."""
import configparser, os, subprocess, sys, tempfile
import gi
gi.require_version("Gtk", "3.0")
from gi.repository import Gtk, Gdk

CONF = "/etc/lightdm/m3-greeter.conf"
HERE = os.path.dirname(os.path.realpath(__file__))
DEF = {"accent": "#a8c7fa", "dark": "true", "wallpaper": "", "radius": "32", "font": "Roboto",
       "clock24": "true", "avatar": "112", "facts": "true", "greeting": "", "locktimeout": "90",
       "seconds": "false", "showothers": "true", "scale": "100"}
c = configparser.ConfigParser(interpolation=None); c.read_dict({"greeter": DEF})
try: c.read(CONF)
except (configparser.Error, ValueError): pass
s = c["greeter"]
get, put = {}, {}

def detect():
    if "--dm" in sys.argv[:-1]: return sys.argv[sys.argv.index("--dm") + 1]
    try: name = os.path.basename(open("/etc/X11/default-display-manager").read().strip())
    except OSError: name = ""
    if not name:
        name = os.path.basename(os.path.realpath("/etc/systemd/system/display-manager.service")).replace(".service", "")
    return "gdm" if name.startswith("gdm") else name

DM = detect()
if DM in ("sddm", "gdm"):
    sys.path.insert(0, HERE)
    import other
    other.run(DM); sys.exit()

win = Gtk.Window(title="Login screen", default_width=860, default_height=600)
win.set_titlebar(Gtk.HeaderBar(title="Login screen settings", show_close_button=True))
root = Gtk.Box(orientation=1); win.add(root)
body = Gtk.Box(); root.pack_start(body, True, True, 0)
stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_UP_DOWN)
side = Gtk.StackSidebar(stack=stack); side.set_size_request(200, -1)
body.pack_start(side, False, False, 0); body.pack_start(stack, True, True, 0)

def page(name, title):
    sw = Gtk.ScrolledWindow(hscrollbar_policy=2)
    box = Gtk.Box(orientation=1, spacing=6, margin=28); sw.add(box)
    box.add(Gtk.Label(label=title, xalign=0, name="title"))
    stack.add_titled(sw, name, title); return box

def row(box, title, hint, widget):
    line = Gtk.Box(spacing=24); line.get_style_context().add_class("card")
    text = Gtk.Box(orientation=1, spacing=2, valign=3)
    text.add(Gtk.Label(label=title, xalign=0))
    sub = Gtk.Label(label=hint, xalign=0); sub.get_style_context().add_class("hint"); text.add(sub)
    widget.set_valign(3); line.pack_start(text, True, True, 0); line.pack_end(widget, False, False, 0)
    box.add(line); return widget

def switch(box, key, title, hint):
    w = row(box, title, hint, Gtk.Switch())
    get[key] = lambda: str(w.get_active()).lower()
    put[key] = lambda v: w.set_active(v.lower() == "true")
    if key == "dark": w.connect("notify::active", lambda *_: refresh())

def slider(box, key, title, hint, lo, hi, step):
    w = row(box, title, hint, Gtk.Scale.new_with_range(0, lo, hi, step))
    w.set_size_request(220, -1); w.set_value_pos(Gtk.PositionType.LEFT); w.set_digits(0)
    get[key] = lambda: str(int(w.get_value()))
    def setter(v):
        try: w.set_value(int(v))
        except ValueError: w.set_value(int(DEF[key]))
    put[key] = setter

def entry(box, key, title, hint):
    w = row(box, title, hint, Gtk.Entry())
    get[key] = lambda: w.get_text(); put[key] = w.set_text

look = page("look", "Appearance")
dots = Gtk.Box(spacing=8); picker = Gtk.ColorButton()
def set_accent(v):
    x = Gdk.RGBA()
    if not x.parse(v): x.parse(DEF["accent"])
    picker.set_rgba(x); refresh()
def accent():
    x = picker.get_rgba()
    return "#%02x%02x%02x" % (int(x.red*255), int(x.green*255), int(x.blue*255))
COLORS = ("#a8c7fa", "#a6d4a0", "#ffb1c8", "#d0bcff", "#ffb77c")
for i, v in enumerate(COLORS):
    b = Gtk.Button(name=f"dot{i}"); b.get_style_context().add_class("dot")
    b.connect("clicked", lambda _, v=v: set_accent(v)); dots.add(b)
dots.add(picker); row(look, "Accent color", "Buttons and clock", dots)
get["accent"], put["accent"] = accent, set_accent
switch(look, "dark", "Dark mode", "Easier on the eyes at night")
wall = row(look, "Wallpaper", "Shown behind the clock", Gtk.FileChooserButton(title="Choose wallpaper"))
pics = Gtk.FileFilter(); pics.set_name("Pictures"); pics.add_pixbuf_formats(); wall.add_filter(pics)
chosen = [""]
def set_wall(v):
    chosen[0] = v if v and os.path.exists(v) else ""
    if chosen[0]: wall.set_filename(chosen[0])
    else: wall.unselect_all()
wall.connect("file-set", lambda w: chosen.__setitem__(0, w.get_filename() or ""))
get["wallpaper"], put["wallpaper"] = lambda: chosen[0], set_wall
picks = Gtk.Box(spacing=8)
for name in ("aurora", "dusk", "forest"):
    path = os.path.join(HERE, "wallpapers", name + ".png")
    b = Gtk.Button(label=name.capitalize()); b.connect("clicked", lambda _, p=path: set_wall(p)); picks.add(b)
row(look, "Recommended", "Included wallpapers", picks)

lock = page("lock", "Lock screen")
entry(lock, "greeting", "Greeting", "Leave empty for automatic")
switch(lock, "facts", "Fun facts", "A new one every 12 seconds")
switch(lock, "clock24", "24-hour clock", "Off shows 12-hour time")
switch(lock, "seconds", "Show seconds", "On the lock screen clock")
slider(lock, "locktimeout", "Auto-lock", "Seconds without activity", 15, 600, 15)
switch(lock, "showothers", "Show other users", "Under the password box")

shape = page("shape", "Shape and text")
slider(shape, "radius", "Corner roundness", "Buttons and panels", 8, 48, 2)
slider(shape, "avatar", "Picture size", "User picture", 64, 192, 8)
slider(shape, "scale", "Text size", "Percent", 100, 200, 5)
entry(shape, "font", "Font", "Must be installed")

bar = Gtk.Box(spacing=10, margin=14); root.pack_end(bar, False, False, 0)
status = Gtk.Label(xalign=0); bar.pack_start(status, True, True, 0)

provider = Gtk.CssProvider()
Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), provider, 800)
def refresh(*_):
    if "dark" not in get: return
    a = accent(); dark = get["dark"]() == "true"
    bg, fg = ("#111318", "#e2e2e9") if dark else ("#f9f9ff", "#191c20")
    css = f"""
    * {{ color:{fg}; text-shadow:none; -gtk-icon-shadow:none; font-family:Roboto,Cantarell,sans-serif; }}
    window, headerbar, stacksidebar, stacksidebar list {{ background:{bg}; border:none; box-shadow:none; }}
    stacksidebar row {{ padding:14px 18px; margin:4px 10px; border-radius:99px; }}
    stacksidebar row:selected {{ background:mix({bg},{a},0.35); }}
    #title {{ font-size:30px; font-weight:800; margin-bottom:12px; color:mix({a},{fg},0.3); }}
    .card {{ background:mix({bg},{a},0.09); border-radius:22px; padding:14px 20px; }}
    .hint {{ font-size:12px; color:mix({fg},{bg},0.35); }}
    button, entry {{ background-image:none; background-color:mix({bg},{a},0.20); border:2px solid transparent;
      border-radius:99px; box-shadow:none; padding:8px 16px; }}
    button:hover {{ background-color:mix({bg},{a},0.36); }} button:focus, entry:focus {{ border-color:{a}; }}
    .dot {{ min-width:26px; min-height:26px; padding:0; }}
    switch {{ background:mix({bg},{fg},0.28); border:none; border-radius:99px; }} switch:checked {{ background:{a}; }}
    switch slider {{ background:{bg}; border:none; border-radius:99px; min-width:26px; min-height:26px; }}
    switch image {{ color:transparent; }}
    scale trough {{ min-height:12px; border:none; border-radius:99px; background:mix({bg},{a},0.22); }}
    scale highlight {{ background:{a}; border:none; border-radius:99px; }}
    scale slider {{ min-width:22px; min-height:22px; background:{fg}; border:none; border-radius:99px; box-shadow:none; }}
    #save {{ background-color:{a}; }} #save label {{ color:#10131a; font-weight:800; }}
    """ + "".join(f"#dot{i} {{ background-color:{v}; }}" for i, v in enumerate(COLORS))
    provider.load_from_data(css.encode())

def write(path):
    for k in DEF: s[k] = get[k]()
    if path is not None: s["wallpaper"] = path
    s["font"] = "".join(ch for ch in s["font"] if ch.isalnum() or ch in " -")
    with tempfile.NamedTemporaryFile("w", delete=False) as f: c.write(f)
    return f.name

def preview(_):
    subprocess.Popen(["/usr/bin/python3", os.path.join(HERE, "greeter.py"), "--test", "--conf", write(None)])
    status.set_text("Preview open. Close it with Alt+F4.")

def reset(_):
    for k, v in DEF.items(): put[k](v)
    status.set_text("Defaults loaded. Press Save.")

def save(_):
    path = get["wallpaper"]()
    if path.startswith(HERE):
        import shutil
        copy = os.path.join(tempfile.mkdtemp(), os.path.basename(path)); shutil.copy(path, copy); path = copy
    dest = "/usr/share/m3-greeter/wallpaper" + os.path.splitext(path)[1] if path else ""
    tmp = write(dest)
    script = 'install -Dm644 "$1" "$2"; if [ -n "$4" ] && [ "$3" != "$4" ]; then install -Dm644 "$3" "$4"; fi'
    try: ok = subprocess.run(["pkexec", "sh", "-ec", script, "sh", tmp, CONF, path, dest]).returncode == 0
    except OSError: ok = False
    os.unlink(tmp)
    status.set_text("Saved. Log out to see it." if ok else "Not saved. Admin password is needed.")

for text, fn in (("Save", save), ("Preview", preview), ("Reset", reset)):
    b = Gtk.Button(label=text); b.connect("clicked", fn)
    if fn is save: b.set_name("save")
    bar.pack_end(b, False, False, 0)
for k in DEF: put[k](s[k])
picker.connect("color-set", refresh)
refresh(); win.connect("destroy", Gtk.main_quit); win.show_all(); Gtk.main()
