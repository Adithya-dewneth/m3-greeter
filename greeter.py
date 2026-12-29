#!/usr/bin/env python3
"""M3 greeter for LightDM. Preview safely with: greeter.py --test"""
import sys, re, time, configparser, math, random, glob, subprocess
import gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GLib, GdkPixbuf

TEST = "--test" in sys.argv
if not TEST:
    gi.require_version("LightDM", "1")
    from gi.repository import LightDM

FACTS = [
    "Octopuses have three hearts.",
    "A day on Venus is longer than its year.",
    "Bananas are berries, but strawberries are not.",
    "Wombats make cube-shaped poo.",
    "Sharks have been around longer than trees.",
    "Linux was first released in 1991.",
    "In 1947, engineers found a real moth inside the Harvard Mark II computer.",
    "The Linux mascot is a penguin named Tux.",
]

CONF = sys.argv[sys.argv.index("--conf") + 1] if "--conf" in sys.argv else "/etc/lightdm/m3-greeter.conf"
DEFAULTS = {"accent": "#a8c7fa", "dark": "true", "wallpaper": "", "radius": "32",
            "font": "Roboto", "clock24": "true", "avatar": "112",
            "facts": "true", "greeting": "", "locktimeout": "90", "seconds": "false",
            "showothers": "true", "scale": "100"}

def load_config():
    c = configparser.ConfigParser(interpolation=None)
    c.read_dict({"greeter": DEFAULTS})
    try: c.read(CONF)
    except (configparser.Error, ValueError): pass
    s = c["greeter"]
    for k in ("dark", "clock24", "facts", "seconds", "showothers"):
        if s[k].lower() not in c.BOOLEAN_STATES: s[k] = DEFAULTS[k]
    for k, lo, hi in (("radius", 8, 48), ("avatar", 64, 192), ("locktimeout", 15, 600), ("scale", 100, 200)):
        try: s[k] = str(min(hi, max(lo, int(s[k]))))
        except ValueError: s[k] = DEFAULTS[k]
    if not Gdk.RGBA().parse(s["accent"]): s["accent"] = DEFAULTS["accent"]
    s["font"] = "".join(ch for ch in s["font"] if ch.isalnum() or ch in " -") or "Roboto"
    return s

def css(c):
    dark = c.getboolean("dark"); a = c["accent"]; r = int(c["radius"])
    bg, fg = ("#111318", "#e2e2e9") if dark else ("#f9f9ff", "#191c20")
    wall = c["wallpaper"].replace('"', "")
    back = (f'background-image:url("{wall}");background-size:cover;background-position:center;' if wall else
            f"background-image:linear-gradient(135deg,mix({bg},{a},0.28),{bg} 65%);")
    return f"""
    * {{ font-family:"{c['font']}",Cantarell,sans-serif; color:{fg}; text-shadow:none; -gtk-icon-shadow:none; }}
    window {{ background-color:{bg}; {back} }}
    .panel {{ background:alpha(mix({bg},{a},0.07),0.94); border-radius:{r+16}px; padding:48px 40px; }}
    .clock {{ font-size:168px; font-weight:900; color:mix({a},{fg},0.15); }}
    .minutes {{ font-weight:200; }}
    .lockclock {{ font-size:144px; font-weight:800; color:mix({a},{fg},0.3); }}
    .fact {{ font-size:19px; background:alpha(mix({bg},{a},0.10),0.90); border-radius:{r}px; padding:20px 32px; }}
    .date {{ font-size:22px; font-weight:500; }}
    .title {{ font-size:32px; font-weight:800; }}
    button, entry, combobox button {{ background-image:none; background-color:mix({bg},{a},0.18);
      border:2px solid transparent; border-radius:{r}px; padding:12px 16px; box-shadow:none;
      transition:300ms cubic-bezier(.34,1.56,.64,1); }}
    button:hover {{ background-color:mix({bg},{a},0.34); border-radius:{max(r//3,8)}px; }}
    button:focus, entry:focus {{ border-color:{a}; }}
    entry {{ padding:16px 24px; font-size:17px; }}
    .primary {{ background-color:{a}; min-width:40px; }}
    .primary:hover {{ background-color:mix({a},{fg},0.2); }}
    .primary image {{ color:#10131a; }}
    .error {{ color:{'#ffb4ab' if dark else '#ba1a1a'}; }}
    """.encode()

class Greeter(Gtk.Window):
    def __init__(self):
        super().__init__()
        self.c = load_config(); self.user = None; self.chosen = None
        Gtk.Settings.get_default().set_property("gtk-xft-dpi", 96 * 1024 * int(self.c["scale"]) // 100)
        p = self.provider = Gtk.CssProvider(); p.load_from_data(css(self.c))
        Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), p, 800)
        if not TEST:
            self.dm = LightDM.Greeter()
            self.dm.connect("show-prompt", self.on_prompt)
            self.dm.connect("show-message", lambda g, t, k: self.msg.set_text(t))
            self.dm.connect("authentication-complete", self.on_done)
            self.dm.connect_to_daemon_sync()
        self.levels = {}; self.active = time.monotonic(); self.build(); self.show_users(); self.tick()
        self.add_events(Gdk.EventMask.BUTTON_PRESS_MASK)
        self.connect("button-press-event", self.on_click)
        self.connect("key-press-event", self.on_key)
        GLib.timeout_add_seconds(12, self.next_fact)
        GLib.timeout_add_seconds(1, self.tick)

    def button(self, text, cb, cls=None):
        b = Gtk.Button(label=text); b.connect("clicked", lambda *_: cb())
        if cls: b.get_style_context().add_class(cls)
        return b

    def label(self, text, cls=None):
        l = Gtk.Label(label=text)
        if cls: l.get_style_context().add_class(cls)
        return l

    def icon_button(self, icon, tip, cb, cls=None):
        b = Gtk.Button(tooltip_text=tip)
        b.add(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR))
        b.connect("clicked", lambda *_: cb())
        if cls: b.get_style_context().add_class(cls)
        return b

    def build(self):
        self.stack = Gtk.Stack(transition_duration=450); self.add(self.stack)
        lock = Gtk.Box(orientation=1, margin=48)
        self.lock_clock = self.label("", "lockclock"); self.lock_date = self.label("", "date")
        self.greeting = self.label("", "title"); lock.pack_start(self.greeting, False, False, 8)
        lock.pack_start(self.lock_clock, False, False, 0); lock.pack_start(self.lock_date, False, False, 0)
        lock.pack_end(self.label("Press any key or click to sign in"), False, False, 8)
        self.fact_no = random.randrange(len(FACTS))
        self.fact = self.label(FACTS[self.fact_no], "fact"); self.fact.set_line_wrap(True)
        self.fact.set_max_width_chars(52); self.fact.set_justify(Gtk.Justification.CENTER)
        self.fact.set_halign(3); lock.pack_end(self.fact, False, False, 16)
        self.fact.set_no_show_all(not self.c.getboolean("facts")); self.fact.set_visible(self.c.getboolean("facts"))
        self.stack.add_named(lock, "lock")
        root = Gtk.Box(orientation=1, margin=32); self.stack.add_named(root, "login")
        main = Gtk.Box(spacing=48, homogeneous=True); root.pack_start(main, True, True, 0)
        time_box = Gtk.Box(orientation=1, halign=3, valign=3)
        self.clock = self.label("", "clock"); self.mins = self.label("", "clock")
        self.mins.get_style_context().add_class("minutes")
        self.date = self.label("", "date")
        for w in (self.clock, self.mins, self.date): time_box.add(w)
        main.add(time_box)
        self.card = Gtk.Box(orientation=1, spacing=16, halign=3, valign=3)
        self.card.get_style_context().add_class("panel"); self.card.set_size_request(440, -1)
        main.add(self.card)
        shelf = Gtk.Box(spacing=8); root.pack_end(shelf, False, False, 0)
        self.sessions = Gtk.ComboBoxText()
        if TEST: self.sessions.append("cinnamon", "Cinnamon")
        else:
            for x in LightDM.get_sessions(): self.sessions.append(x.get_key(), x.get_name())
        if not len(self.sessions.get_model()): self.sessions.append("default", "Default session")
        self.sessions.connect("changed", lambda w: setattr(self, "chosen", w.get_active_id()))
        shelf.pack_start(self.sessions, False, False, 0)
        shelf.pack_start(self.button("Browse as guest", self.guest), False, False, 0)
        shelf.pack_end(self.popup("preferences-system-symbolic", "System menu", self.quick), False, False, 0)

    def run(self, *cmd):
        if TEST: return ""
        try: return subprocess.run(cmd, capture_output=True, text=True, timeout=3, check=True).stdout
        except (OSError, subprocess.SubprocessError):
            if hasattr(self, "msg"): self.msg.set_text("That setting is not available here.")
            return ""

    def popup(self, icon, tip, fill):
        b = Gtk.MenuButton(tooltip_text=tip); b.add(Gtk.Image.new_from_icon_name(icon, Gtk.IconSize.LARGE_TOOLBAR))
        pop = Gtk.Popover(); box = Gtk.Box(orientation=1, spacing=10, margin=16); pop.add(box); b.set_popover(pop)
        def refresh(*_):
            for w in box.get_children(): w.destroy()
            fill(box); box.show_all()
        pop.connect("show", refresh)
        return b

    def quick(self, box):
        for name, start, cmd in (("Brightness", 100, self.brightness), ("Volume", 50,
                lambda v: self.run("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{v}%"))):
            sc = Gtk.Scale.new_with_range(0, 10 if name == "Brightness" else 0, 100, 5)
            sc.set_value(self.levels.get(name) or self.current(name, start)); sc.set_size_request(240, -1)
            def changed(w, n=name, f=cmd):
                self.levels[n] = int(w.get_value()); f(self.levels[n])
            sc.connect("value-changed", changed)
            box.add(self.label(name)); box.add(sc)
        on = self.run("nmcli", "radio", "wifi").strip() == "enabled"
        box.add(self.button("Turn Wi-Fi off" if on else "Turn Wi-Fi on",
                            lambda: self.run("nmcli", "radio", "wifi", "off" if on else "on")))
        box.add(self.button("Light or dark", self.toggle_dark))
        box.add(self.button("Large text", self.big_text))
        for text in self.alerts(): box.add(self.label(text))
        row = Gtk.Box(spacing=8, homogeneous=True); box.add(row)
        for icon, tip, fn in (("weather-clear-night-symbolic", "Sleep", "suspend"),
                              ("system-reboot-symbolic", "Restart", "restart"),
                              ("system-shutdown-symbolic", "Shut down", "shutdown")):
            row.add(self.icon_button(icon, tip, lambda f=fn: None if TEST else getattr(LightDM, f)()))

    def current(self, name, fallback):
        if name == "Volume":
            m = re.search(r"(\d+)%", self.run("pactl", "get-sink-volume", "@DEFAULT_SINK@"))
            return min(100, int(m[1])) if m else fallback
        m = re.search(r"Brightness: ([\d.]+)", self.run("xrandr", "--verbose"))
        return round(float(m[1]) * 100) if m else fallback

    def lock(self):
        self.entry.set_text("")
        self.stack.set_visible_child_full("lock", Gtk.StackTransitionType.SLIDE_DOWN)

    def shake(self, step=0):
        x = (30, 0, 22, 4, 14, 0)[step]
        self.line.set_margin_start(x)
        if step < 5: GLib.timeout_add(45, self.shake, step + 1)
        return False

    def brightness(self, v):
        for line in self.run("xrandr").splitlines():
            if " connected" in line:
                self.run("xrandr", "--output", line.split()[0], "--brightness", str(v / 100))

    def toggle_dark(self):
        self.c["dark"] = str(not self.c.getboolean("dark"))
        self.provider.load_from_data(css(self.c))

    def big_text(self):
        st = Gtk.Settings.get_default(); dpi = st.get_property("gtk-xft-dpi")
        normal = 96 * 1024 * int(self.c["scale"]) // 100
        st.set_property("gtk-xft-dpi", normal if dpi > normal else int(normal * 1.25))

    def alerts(self):
        out = []
        for bat in glob.glob("/sys/class/power_supply/BAT*"):
            try: level = int(open(bat + "/capacity").read())
            except (OSError, ValueError): continue
            out.append(f"Battery: {level}%" + (". Plug in your charger." if level < 20 else ""))
        if self.run("nmcli", "-t", "-f", "STATE", "general").strip() == "disconnected":
            out.append("No network connection.")
        if Gdk.Keymap.get_default().get_caps_lock_state(): out.append("Caps Lock is on.")
        try: out += [l.strip() for l in open("/etc/lightdm/m3-greeter-motd") if l.strip()][:5]
        except OSError: pass
        return out

    def notes(self, box):
        for text in self.alerts() or ["No notifications."]:
            box.add(self.label(text))

    def guest(self):
        if TEST: self.msg.set_text("Guest session works only after install.")
        elif not self.dm.get_has_guest_account_hint(): self.msg.set_text("Guest sessions are turned off.")
        else:
            if self.dm.get_in_authentication(): self.dm.cancel_authentication()
            self.user = None; self.dm.authenticate_as_guest()

    def reveal(self):
        self.stack.set_visible_child_full("login", Gtk.StackTransitionType.SLIDE_UP)
        self.entry.grab_focus()

    def on_click(self, *_):
        self.active = time.monotonic()
        if self.stack.get_visible_child_name() == "lock": self.reveal()
        return False

    def on_key(self, w, e):
        self.active = time.monotonic()
        if self.stack.get_visible_child_name() == "lock":
            if Gdk.keyval_to_unicode(e.keyval) or e.keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter): self.reveal()
            return True
        if e.keyval == Gdk.KEY_Escape:
            self.lock()
            return True
        return False

    def next_fact(self):
        self.fact_no = (self.fact_no + 1) % len(FACTS)
        self.fact.set_text(FACTS[self.fact_no])
        return True

    def clear(self):
        for w in self.card.get_children(): w.destroy()

    def avatar(self, path, name, size):
        try:
            pb = GdkPixbuf.Pixbuf.new_from_file_at_scale(path, size, size, False)
        except (GLib.Error, TypeError):
            pb = None
        area = Gtk.DrawingArea(halign=3); area.set_size_request(size, size)
        def draw(w, cr):
            for i in range(181):
                t = i*math.pi/90; rad = size/2*(0.94+0.06*math.cos(10*t))
                cr.line_to(size/2+rad*math.cos(t), size/2+rad*math.sin(t))
            cr.close_path(); cr.clip()
            if pb: Gdk.cairo_set_source_pixbuf(cr, pb, 0, 0); cr.paint()
            else:
                col = Gdk.RGBA(); col.parse(self.c["accent"])
                cr.set_source_rgb(col.red, col.green, col.blue); cr.paint()
                cr.set_source_rgb(.06, .07, .1); cr.set_font_size(size*.45)
                ch = name[:1].upper(); e = cr.text_extents(ch)
                cr.move_to(size/2-e.width/2-e.x_bearing, size/2-e.height/2-e.y_bearing); cr.show_text(ch)
        area.connect("draw", draw)
        return area

    def users(self):
        if TEST: return [("alex", "Alex", None, "cinnamon"), ("sam", "Sam", None, "cinnamon")]
        return [(u.get_name(), u.get_display_name(), u.get_image(), u.get_session())
                for u in LightDM.UserList.get_instance().get_users()]

    def show_users(self):
        users = self.users()
        hint = None if TEST else self.dm.get_select_user_hint()
        self.pick(next((u for u in users if u[0] == hint), users[0] if users else None))

    def pick(self, u):
        if not TEST and self.dm.get_in_authentication(): self.dm.cancel_authentication()
        self.user = u; self.clear()
        if not self.sessions.set_active_id((u and u[3]) or "cinnamon"): self.sessions.set_active(0)
        size = int(self.c["avatar"])
        if u: self.card.add(self.avatar(u[2], u[1], size))
        self.card.add(self.label(u[1] if u else "Sign in", "title"))
        line = self.line = Gtk.Box(spacing=8)
        self.entry = Gtk.Entry(visibility=not u)
        self.entry.set_placeholder_text("Password" if u else "Username")
        self.entry.connect("activate", lambda *_: self.submit())
        if u:
            self.entry.set_icon_from_icon_name(Gtk.EntryIconPosition.SECONDARY, "view-reveal-symbolic")
            self.entry.connect("icon-press", lambda w, *_: w.set_visibility(not w.get_visibility()))
        self.entry.connect("changed", lambda *_: setattr(self, "active", time.monotonic()))
        line.pack_start(self.entry, True, True, 0)
        line.pack_start(self.icon_button("go-next-symbolic", "Sign in", self.submit, "primary"), False, False, 0)
        self.msg = self.label("", "error")
        self.caps = self.label("", "error")
        self.card.add(line); self.card.add(self.caps); self.card.add(self.msg)
        others = Gtk.FlowBox(selection_mode=0, max_children_per_line=3)
        for o in self.users():
            if not u or o[0] != u[0]:
                others.add(self.button(o[1], lambda o=o: self.pick(o)))
        if u: others.add(self.button("Not listed?", lambda: self.pick(None)))
        if not self.c.getboolean("showothers"):
            for child in others.get_children()[:-1] if u else others.get_children(): child.destroy()
        self.card.add(others)
        self.card.show_all(); self.entry.grab_focus()
        if not TEST: self.dm.authenticate(u[0] if u else None)

    def submit(self):
        text = self.entry.get_text(); self.entry.set_text("")
        if TEST:
            self.msg.set_text("Test OK" if text == "test" else "Wrong password. Try “test”.")
            if text != "test": self.shake()
        elif self.dm.get_in_authentication(): self.dm.respond(text)
        else: self.dm.authenticate(self.user[0] if self.user else None)

    def on_prompt(self, g, text, kind):
        secret = kind == LightDM.PromptType.SECRET
        self.entry.set_visibility(not secret)
        self.entry.set_placeholder_text(text.strip().rstrip(":").capitalize()); self.entry.grab_focus()

    def on_done(self, g):
        if g.get_in_authentication(): return
        if not g.get_is_authenticated() and not self.user and not g.get_authentication_user(): return
        if g.get_is_authenticated():
            s = self.chosen or (self.user and self.user[3]) or g.get_default_session_hint()
            try: g.start_session_sync(s)
            except GLib.Error as e: self.msg.set_text(f"Session did not start: {e.message}")
        else:
            self.msg.set_text("Wrong password. Try again."); self.shake()
            g.authenticate(self.user[0] if self.user else None)

    def tick(self):
        self.clock.set_text(time.strftime("%H" if self.c.getboolean("clock24") else "%I")); self.mins.set_text(time.strftime("%M"))
        self.date.set_text(time.strftime("%A, %d %B"))
        self.lock_clock.set_text(self.clock.get_text() + ":" + self.mins.get_text())
        self.lock_date.set_text(self.date.get_text())
        if self.c.getboolean("seconds"): self.lock_clock.set_text(self.lock_clock.get_text() + time.strftime(":%S"))
        h = time.localtime().tm_hour
        self.greeting.set_text(self.c["greeting"][:80] or ("Good morning" if 5 <= h < 12 else "Good afternoon" if 12 <= h < 18 else "Good evening"))
        self.caps.set_text("Caps Lock is on" if Gdk.Keymap.get_default().get_caps_lock_state() else "")
        if self.stack.get_visible_child_name() == "login" and time.monotonic() - self.active > int(self.c["locktimeout"]): self.lock()
        return True

w = Greeter(); w.connect("destroy", Gtk.main_quit)
if TEST: w.set_default_size(1100, 750)
else:
    d = Gdk.Display.get_default()
    g = (d.get_primary_monitor() or d.get_monitor(0)).get_geometry()
    w.set_decorated(False); w.move(g.x, g.y); w.set_default_size(g.width, g.height)
    d.get_default_screen().get_root_window().set_cursor(Gdk.Cursor.new_for_display(d, Gdk.CursorType.LEFT_PTR))
w.show_all(); w.present(); Gtk.main()
