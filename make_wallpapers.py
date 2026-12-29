import cairo, math
for name, top, bottom, glow in (("aurora", (.05,.07,.14), (.02,.12,.14), (.35,.85,.7)),
                                ("dusk", (.10,.06,.18), (.22,.08,.14), (1,.55,.45)),
                                ("forest", (.04,.10,.09), (.02,.05,.05), (.55,.8,.4))):
    im = cairo.ImageSurface(cairo.FORMAT_RGB24, 1920, 1080); cr = cairo.Context(im)
    g = cairo.LinearGradient(0, 0, 0, 1080); g.add_color_stop_rgb(0, *top); g.add_color_stop_rgb(1, *bottom)
    cr.set_source(g); cr.paint()
    for x, y, r in ((300, 850, 700), (1650, 200, 600)):
        g = cairo.RadialGradient(x, y, 0, x, y, r); g.add_color_stop_rgba(0, *glow, .35); g.add_color_stop_rgba(1, *glow, 0)
        cr.set_source(g); cr.paint()
    im.write_to_png(f"wallpapers/{name}.png")
