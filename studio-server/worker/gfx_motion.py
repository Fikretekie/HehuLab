"""📈 HehuLab Studio — the MOVING graphics (Fik, Dec 25 2026): a line graph that grows year by year with its X and Y lines,
a circle that fills up, and the big counting number. No box behind them: the picture stays visible, the words are white with a
thin dark edge, and the line / circle take the customer's LOGO color (no logo or a gray one = red).
Nobody in the picture → big, in the middle. People → smaller, in the top corner away from them.
Drawn by the subtitle engine like the other graphics. `me` = worker.py (its size, fonts and text helpers)."""
import colorsys
import math
import subprocess

RED = "#FF3B3B"
EDGE = "#14100A"
KINDS = ("line", "ring", "count")  # (+ bar, only when it is big in the middle: Dec 26)
MILLION = {"ti": "ሚልዮን", "am": "ሚሊዮን", "so": "milyan", "sw": "milioni", "en": "million"}
BILLION = {"ti": "ቢልዮን", "am": "ቢሊዮን", "so": "bilyan", "sw": "bilioni", "en": "billion"}
CLIMB = 2.6  # seconds the graph climbs / the circle fills
AXES = 0.7   # seconds the X and Y lines draw themselves first


def readable(rgb):
    """The same color, but bright and strong enough on any picture (a dark green on a dark mountain is lost)."""
    h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in rgb))
    s, v = min(0.9, max(0.6, s)), max(0.92, v)
    return "#%02X%02X%02X" % tuple(round(c * 255) for c in colorsys.hsv_to_rgb(h, s, v))


def logo_color(path, real=False):
    """🎨 The logo's strongest real color ("#RRGGBB"), or None (no logo, or only black / white / gray).
    real = the color as it is in the logo (for solid boxes); else bright enough for letters on a picture."""
    if not path:
        return None
    try:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-frames:v", "1", "-vf", "scale=72:72", "-pix_fmt", "rgba",
                              "-f", "rawvideo", "-"], capture_output=True, timeout=60).stdout
        px = [raw[k:k + 4] for k in range(0, len(raw) - 3, 4)]
        seen, bins = 0, {}
        for r, g, b, a in px:
            if a < 128:
                continue
            seen += 1
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s < 0.35 or v < 0.2:
                continue
            x = bins.setdefault(int(h * 24 + 0.5) % 24, [0.0, 0, 0, 0, 0])
            w = s * v
            x[0] += w
            x[1] += 1
            x[2] += r * w
            x[3] += g * w
            x[4] += b * w
        if not seen or sum(x[1] for x in bins.values()) < seen * 0.03:
            return None
        w, _, r, g, b = max(bins.values(), key=lambda x: x[0])
        return "#%02X%02X%02X" % (int(r / w), int(g / w), int(b / w)) if real else readable((r / w, g / w, b / w))
    except Exception:
        return None


def ticks(top):
    """Round steps for the Y line, always from 0: 15 → [0, 5, 10, 15]."""
    if top <= 0:
        return [0, 1]
    mag = 10 ** math.floor(math.log10(top))
    for step in sorted(m * mag * k for m in (0.1, 1) for k in (1, 2, 2.5, 5)):
        n = math.ceil(top / step - 1e-9)
        if n <= 4:
            return [round(step * k, 10) for k in range(n + 1)]
    return [0, top]


def scale_of(top, lang):
    """Big numbers are said short: (divide by, the word) — 15,000,000 → 15 "million"."""
    if top >= 1e9:
        return 1e9, BILLION.get(lang, BILLION["en"])
    if top >= 1e6:
        return 1e6, MILLION.get(lang, MILLION["en"])
    return 1, ""


def num(v, whole=False):
    if whole or abs(v) >= 100 or abs(v - round(v)) < 0.05:
        return f"{v:,.0f}"
    return f"{v:,.1f}"


def disc(r):
    k = r * 0.5523
    c = lambda *p: " ".join(str(round(x)) for x in p)
    return f"m {c(r, 0)} b {c(r + k, 0, 2 * r, r - k, 2 * r, r)} b {c(2 * r, r + k, r + k, 2 * r, r, 2 * r)} b {c(r - k, 2 * r, 0, r + k, 0, r)} b {c(0, r - k, r - k, 0, r, 0)}"


def band(pts, w):
    """A thick line through pts as one closed shape (a piece per part + a round joint at every point)."""
    out = []
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        d = math.hypot(xb - xa, yb - ya) or 1
        nx, ny = -(yb - ya) / d * w / 2, (xb - xa) / d * w / 2
        q = [(xa + nx, ya + ny), (xb + nx, yb + ny), (xb - nx, yb - ny), (xa - nx, ya - ny)]
        out.append("m " + " l ".join(f"{x:.0f} {y:.0f}" for x, y in q))
    return out


def arc(cx, cy, r, w, part):
    n = max(2, int(72 * part))
    a = [-math.pi / 2 + 2 * math.pi * part * k / n for k in range(n + 1)]
    pts = [(cx + (r + w / 2) * math.cos(t), cy + (r + w / 2) * math.sin(t)) for t in a]
    pts += [(cx + (r - w / 2) * math.cos(t), cy + (r - w / 2) * math.sin(t)) for t in reversed(a)]
    return "m " + " l ".join(f"{x:.0f} {y:.0f}" for x, y in pts)


def events(me, g, text, seconds, look, middle):
    """→ (subtitle-engine lines, the moments it starts)."""
    W, H, ts, col = me.W, me.H, me.ts, me.ass_color
    look = look or {}
    main = me.gfx_colors(look)[0]["main"]
    left = look.get("side") == "left"
    end = max(1.0, seconds - 0.1)
    t0 = min(me.say_time(text, g.get("say"), seconds, 0.5), max(0.3, seconds - 4.8))
    room = end - t0
    climb = min(CLIMB, max(0.6, room * 0.5))
    axes = min(AXES, room * 0.15)
    clean = lambda x: str(x or "").replace("{", "(").replace("}", ")").replace("\n", " ").replace("\\", "/").strip()
    bw = int(W * 0.56) if middle else int(W * 0.38)
    bx = (W - bw) // 2 if middle else int(W * 0.05) + 24 if left else int(W * 0.95) - bw - 24
    top = int(H * (0.13 if middle else me.CARD_TOP))
    z = bw / (W * 0.56)
    ev = []

    def add(layer, a, b, style, tags, body, fade=(0, 500)):
        if b - a > 0.005 and a < end:
            ev.append(f"Dialogue: {layer},{ts(a)},{ts(min(b, end))},{style},,0,0,0,,{{{tags}" + (f"\\fad({fade[0]},{fade[1] if b >= end - 0.01 else 0})" if any(fade) else "") + f"}}{body}")

    edge = f"\\3c{col(EDGE)}\\4a&HFF&"
    word = lambda layer, a, b, x, y, an, size, t, color="#FFFFFF", fade=(250, 500): add(
        layer, a, b, "N", f"\\an{an}\\fs{int(size)}\\pos({x:.0f},{y:.0f})\\c{col(color)}{edge}\\bord{max(3, size / 16):.1f}\\shad0", t, fade)
    shape = lambda layer, a, b, color, alpha, body, more="", fade=(0, 500): add(
        layer, a, b, "D", f"\\an7\\pos(0,0)\\c{col(color)}\\1a&H{alpha:02X}&{more}\\p1", body, fade)
    if middle:  # the picture only gets a little darker while the graphic is there
        shape(0, max(0, t0 - 0.3), end, "#000000", 0xBE, f"m 0 0 l {W} 0 {W} {H} 0 {H}", fade=(400, 500))
    kind, lang = g.get("type"), look.get("_lang") or "en"
    frames = lambda secs: max(2, int(secs * me.FPS))

    if kind == "line":
        pts = [(clean(p.get("x")), float(p.get("y") or 0)) for p in g.get("points") or []][:6]
        yt = ticks(max(v for _, v in pts))
        by, word_ = scale_of(yt[-1], lang)
        unit = clean(g.get("unit"))
        whole = all(abs(v / by - round(v / by)) < 0.001 for _, v in pts)
        tail = " ".join(x for x in (word_, unit) if x)
        fs = 50 * z if middle else 62 * z
        title, big = clean(g.get("title")), (96 if middle else 112) * z
        y = top
        if title:
            s_, l_ = me.fit_text(title, int(54 * z if middle else 66 * z), bw, 2)
            word(4, t0, end, bx, y, 7, s_, l_)
            y += s_ * 1.3 * (l_.count("\\N") + 1) + 6 * z
        gt, gb = y + big * 1.35, min(H * (0.79 if middle else 0.68), y + big * 1.35 + bw * 0.44)
        gx = bx + me.text_width(max((num(v / by, False) for v in yt), key=len), int(fs)) + 26 * z
        gr = bx + bw
        X = lambda k: gx + (gr - gx) * ((k + 0.5) / len(pts))
        Y = lambda v: gb - (gb - gt) * v / yt[-1]
        th = max(3, 5 * z)
        # X and Y lines draw themselves first, with thin help lines, the numbers and the years
        sweep = lambda x1, y1, x2, y2, up=False: (f"\\clip({x1:.0f},{y2 if up else y1:.0f},{x1 if not up else x2:.0f},{y2:.0f})"
                                                  f"\\t(0,{int(axes * 1000)},\\clip({x1:.0f},{y1:.0f},{x2:.0f},{y2:.0f}))")
        rect = lambda x1, y1, x2, y2: f"m {x1:.0f} {y1:.0f} l {x2:.0f} {y1:.0f} {x2:.0f} {y2:.0f} {x1:.0f} {y2:.0f}"
        soft = f"\\bord{max(1, 2 * z):.1f}{edge.replace(chr(92) + '4a&HFF&', '')}\\3a&H60&"
        for v in yt[1:]:
            shape(1, t0, end, "#FFFFFF", 0x90, rect(gx, Y(v) - 1, gr, Y(v) + 1), sweep(gx, Y(v) - 4, gr, Y(v) + 4))
        for v in yt:
            word(3, t0 + axes * 0.6, end, gx - 16 * z, Y(v), 6, fs, num(v / by))
        shape(2, t0, end, "#FFFFFF", 0, rect(gx - th / 2, gt - 14 * z, gx + th / 2, gb), soft + sweep(gx - 9, gt - 20 * z, gx + 9, gb + 4, True))
        shape(2, t0, end, "#FFFFFF", 0, rect(gx - th / 2, gb - th / 2, gr, gb + th / 2), soft + sweep(gx - 9, gb - 9, gr, gb + 9))
        slot = (gr - gx) / len(pts)
        for k, (name, _) in enumerate(pts):
            s_, l_ = me.fit_text(name, int(fs), slot - 8, 1)
            word(3, t0 + axes * 0.6, end, X(k), gb + 12 * z, 8, s_, l_)
        # the climb: the line and its soft area are uncovered from left to right at an even pace, the point leads
        c0, xs = t0 + axes, [X(k) for k in range(len(pts))]
        line = [(x, Y(v)) for x, (_, v) in zip(xs, pts)]
        lw, pad = max(6, 11 * z), 24 * z
        show = (f"\\clip({xs[0] - pad:.0f},0,{xs[0]:.0f},{H})\\t(0,{int(climb * 1000)},\\clip({xs[0] - pad:.0f},0,{xs[-1]:.0f},{H}))"
                f"\\t({int(climb * 1000)},{int(climb * 1000) + 60},\\clip({xs[0] - pad:.0f},0,{xs[-1] + pad:.0f},{H}))")
        area = "m " + " l ".join(f"{x:.0f} {y_:.0f}" for x, y_ in [(xs[0], gb - th / 2), *line, (xs[-1], gb - th / 2)])
        shape(3, c0, end, main, 0xB8, area, show)
        for body in band(line, lw + 6 * z):
            shape(4, c0, end, EDGE, 0x50, body, show)
        for body in band(line, lw):
            shape(5, c0, end, main, 0, body, show)
        r = max(7, 11 * z)
        for k, (x, y_) in enumerate(line):  # every year gets its white point when the line reaches it
            at = c0 + climb * (x - xs[0]) / max(1, xs[-1] - xs[0])
            add(6, at, end, "D", f"\\an7\\pos({x - r:.0f},{y_ - r:.0f})\\c&HFFFFFF&{soft}\\p1", disc(r), (120, 500))
        n = frames(climb)
        dash, gap = 16 * z, 12 * z
        for f in range(n + 1):
            x = xs[0] + (xs[-1] - xs[0]) * f / n
            k = max(j for j in range(len(xs) - 1) if xs[j] <= x + 0.01)
            part = (x - xs[k]) / (xs[k + 1] - xs[k])
            v = pts[k][1] + (pts[k + 1][1] - pts[k][1]) * part
            a, b = c0 + climb * f / n, end if f == n else c0 + climb * (f + 1) / n
            y_ = Y(v)
            guide, q = [], gx + th
            while q < x - r:
                guide.append(rect(q, y_ - 1.5, min(q + dash, x - r), y_ + 1.5))
                q += dash + gap
            q = y_ + r
            while q < gb - th:
                guide.append(rect(x - 1.5, q, x + 1.5, min(q + dash, gb - th)))
                q += dash + gap
            if guide:
                shape(4, a, b, main, 0x20, " ".join(guide))
            rr = r * 1.35
            add(7, a, b, "D", f"\\an7\\pos({x - rr:.0f},{y_ - rr:.0f})\\c{col(main)}\\bord{max(2, 4 * z):.1f}\\3c&HFFFFFF&\\p1", disc(rr))
            word(8, a, b, bx, y, 7, big, f"{num(v / by, whole)}{' ' + tail if tail else ''}", fade=(0, 500))
    elif kind == "ring":
        want = min(100.0, max(0.0, float(g.get("percent") or 0)))
        r, rw = (215 if middle else 150) * (z if middle else 1), 58 if middle else 40
        cx, cy = bx + bw / 2, top + r + rw
        if not middle:
            cx = bx + r + rw if left else bx + bw - r - rw
        shape(1, t0, end, EDGE, 0x90, arc(cx, cy, r, rw + 12, 1), fade=(300, 500))
        shape(2, t0, end, "#FFFFFF", 0x90, arc(cx, cy, r, rw, 1), fade=(300, 500))
        n = frames(climb)
        for f in range(1, n + 1):
            p = 1 - (1 - f / n) ** 2
            a, b = t0 + 0.2 + climb * (f - 1) / n, end if f == n else t0 + 0.2 + climb * f / n
            if want:
                shape(3, a, b, main, 0, arc(cx, cy, r, rw, p * want / 100))
            word(4, a, b, cx, cy, 5, r * 0.62, f"{num(want * p, abs(want - round(want)) < 0.05)}%", fade=(0, 500))
        label = clean(g.get("label"))
        if label:
            wide = bw if middle else 2 * (r + rw)
            s_, l_ = me.fit_text(label, int(60 if middle else 42), wide, 2)
            word(4, t0 + 0.3, end, cx, cy + r + rw / 2 + 24, 8, s_, l_)
    elif kind == "bar":  # 📊 Dec 26 (Fik: "big bars in the middle"): countries or things side by side, each bar grows from the ground
        rows = [(clean(b.get("label")), max(0.0, float(b.get("value") or 0)), clean(b.get("unit"))) for b in g.get("bars") or [] if isinstance(b, dict)][:6]
        mx = max([v for _, v, _ in rows] or [0])
        if mx <= 0:
            return [], []
        by, word_ = scale_of(mx, lang)
        whole = all(abs(v / by - round(v / by)) < 0.001 for _, v, _ in rows)
        title, y = clean(g.get("title")), top
        if title:
            s_, l_ = me.fit_text(title, 54, bw, 2)
            word(4, t0, end, W / 2, y, 8, s_, l_)
            y += s_ * 1.3 * (l_.count("\\N") + 1) + 10
        slot = bw / max(3, len(rows))
        x0 = W / 2 - slot * len(rows) / 2
        gt, gb = y + 84, H * 0.72
        th = 5
        shape(2, t0, end, "#FFFFFF", 0, f"m {x0 - 10:.0f} {gb:.0f} l {x0 + slot * len(rows) + 10:.0f} {gb:.0f} {x0 + slot * len(rows) + 10:.0f} {gb + th:.0f} {x0 - 10:.0f} {gb + th:.0f}", fade=(300, 500))
        for k, (name, v, unit) in enumerate(rows):
            wide, cx = slot * 0.6, x0 + slot * (k + 0.5)
            hgt, g0 = max(3, (gb - gt) * v / mx), t0 + 0.2 + 0.18 * k
            xa, xb = cx - wide / 2, cx + wide / 2
            grow = f"\\clip({xa - 4:.0f},{gb:.0f},{xb + 4:.0f},{gb:.0f})\\t(0,{int(climb * 600)},\\clip({xa - 4:.0f},{gb - hgt - 4:.0f},{xb + 4:.0f},{gb:.0f}))"
            r4 = lambda d: f"m {xa - d:.0f} {gb - hgt - d:.0f} l {xb + d:.0f} {gb - hgt - d:.0f} {xb + d:.0f} {gb:.0f} {xa - d:.0f} {gb:.0f}"
            shape(3, g0, end, EDGE, 0x50, r4(3), grow)
            shape(4, g0, end, main, 0, r4(0), grow)
            s_, l_ = me.fit_text(" ".join(x for x in (num(v / by, whole), word_, unit) if x), 56, slot - 10, 1)
            word(5, min(end - 0.3, g0 + climb * 0.6), end, cx, gb - hgt - 10, 2, s_, l_)
            s_, l_ = me.fit_text(name, 46, slot - 10, 2)
            word(5, g0, end, cx, gb + 16, 8, s_, l_)
    elif not float(g.get("from") or 0) and not float(g.get("to") or 0) and not clean(g.get("word")):
        return [], []  # 🚫 Dec 26: never a big 0 for a number nobody knows
    elif not float(g.get("from") or 0) and not float(g.get("to") or 0):  # 🔤 "hundreds": the word itself, big, with the line under it
        cx, an = (W / 2, 8) if middle else (bx, 7)
        y = H * 0.26 if middle else top
        size, big_ = me.fit_text(clean(g.get("word")), int(H * (0.2 if middle else 0.11)), bw, 1)
        add(4, t0, end, "N", f"\\an{an}\\fs{int(size)}\\pos({cx:.0f},{y:.0f})\\c&HFFFFFF&{edge}\\bord{max(3, size / 16):.1f}\\shad0\\fscx80\\fscy80\\t(0,450,0.6,\\fscx100\\fscy100)", big_, (250, 500))
        y += size * 1.4
        label = clean(g.get("label"))
        if label:
            s_, l_ = me.fit_text(label, int(H * (0.055 if middle else 0.04)), bw, 2)
            word(4, t0 + 0.3, end, cx, y, an, s_, l_)
            y += s_ * 1.3 * (l_.count("\\N") + 1) + 8
        lw = bw * (0.5 if middle else 0.6)
        x1 = cx - lw / 2 if middle else bx
        shape(3, t0 + 0.2, end, main, 0, f"m {x1:.0f} {y + 6:.0f} l {x1 + lw:.0f} {y + 6:.0f} {x1 + lw:.0f} {y + 18:.0f} {x1:.0f} {y + 18:.0f}",
              f"\\clip({x1:.0f},{y:.0f},{x1:.0f},{y + 24:.0f})\\t(0,900,\\clip({x1:.0f},{y:.0f},{x1 + lw:.0f},{y + 24:.0f}))")
    else:  # count
        a_, b_ = float(g.get("from") or 0), float(g.get("to") or 0)
        by, word_ = scale_of(max(abs(a_), abs(b_)), lang)
        label = clean(g.get("label"))
        tail = " ".join(x for x in (word_, clean(g.get("unit"))) if x)
        whole = all(abs(v / by - round(v / by)) < 0.001 for v in (a_, b_))
        cx, an = (W / 2, 8) if middle else (bx, 7)
        y = H * 0.24 if middle else top
        size = me.fit_text(num(b_ / by, whole), int(H * (0.24 if middle else 0.14)), bw, 1)[0]
        n = frames(climb)
        for f in range(1, n + 1):
            p = 1 - (1 - f / n) ** 2
            s0, s1 = t0 + climb * (f - 1) / n, end if f == n else t0 + climb * f / n
            word(4, s0, s1, cx, y, an, size, num((a_ + (b_ - a_) * p) / by, whole), fade=(0, 500))
        y += size * 1.22
        for t, sz in ((tail, 0.075 if middle else 0.05), (label, 0.052 if middle else 0.04)):
            if t:
                s_, l_ = me.fit_text(t, int(H * sz), bw, 2)
                word(4, t0 + 0.2, end, cx, y, an, s_, l_)
                y += s_ * 1.3 * (l_.count("\\N") + 1) + 8
        lw = bw * (0.5 if middle else 0.6)
        x1 = cx - lw / 2 if middle else bx
        shape(3, t0 + 0.2, end, main, 0, f"m {x1:.0f} {y + 6:.0f} l {x1 + lw:.0f} {y + 6:.0f} {x1 + lw:.0f} {y + 18:.0f} {x1:.0f} {y + 18:.0f}",
              f"\\clip({x1:.0f},{y:.0f},{x1:.0f},{y + 24:.0f})\\t(0,{int(climb * 1000)},\\clip({x1:.0f},{y:.0f},{x1 + lw:.0f},{y + 24:.0f}))")
    return ev, [t0]
