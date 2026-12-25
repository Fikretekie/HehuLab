"""📱🖼️ Dec 25 (Fik): what a finished video needs to be SHARED — for every video kind.
  - make_thumbs: 4 DESIGNED thumbnails (the best original pictures, big title, one strong color, the logo)
  - make_short : a 30-second upright Short (1080x1920): the video's own strongest sentences in the narrator's voice,
                 quick cuts with whip / zoom / flash transitions, big captions, the music, the logo + "watch the full video"
Called by worker.py after the video is ready (w = the worker module). Nothing here may ever stop a video."""
import json
import math
import re
import subprocess
import time
import urllib.request
import wave
from pathlib import Path

import cv2
import numpy as np

# ---------- the words and colors ----------
TAGS = {"docu": {"en": "DOCUMENTARY", "ti": "ዶክመንታሪ", "am": "ዶክመንተሪ", "so": "DOKUMENTERI", "sw": "MAKALA"},
        "news": {"en": "NEWS", "ti": "ዜና", "am": "ዜና", "so": "WARAR", "sw": "HABARI"},
        "movie": {"en": "STORY", "ti": "ዛንታ", "am": "ታሪክ", "so": "SHEEKO", "sw": "HADITHI"}}
PART = {"en": "PART", "ti": "ክፋል", "am": "ክፍል", "so": "QAYBTA", "sw": "SEHEMU"}
FULL = {"en": "Watch the full video", "ti": "ምሉእ ቪድዮ ርኣዩ", "am": "ሙሉውን ቪዲዮ ይመልከቱ", "so": "Daawo muuqaalka oo dhan",
        "sw": "Tazama video kamili"}
# (strong color, letters on it, dark color) per kind — the customer's own brand colors win
LOOKS = {"docu": ("#FFC61A", "#111111", "#0B0F18"), "news": ("#E3202E", "#FFFFFF", "#0A0E1A"), "ad": ("#FF7A1A", "#111111", "#1A0F2E"),
         "anim": ("#FFD21F", "#1B1B3A", "#3A1D6E"), "movie": ("#F4B942", "#14110B", "#0E1420")}


def look_of(job):
    g = job.get("gfx_look") or {}
    cols = [c for c in (g.get("colors") or []) if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c))]
    main, on, dark = LOOKS.get(job.get("style"), LOOKS["movie"])
    if g.get("theme") == "custom" and cols:
        main = cols[0]
        r, gg, b = (int(main[i:i + 2], 16) for i in (1, 3, 5))
        on = "#111111" if 0.3 * r + 0.59 * gg + 0.11 * b > 140 else "#FFFFFF"
    return main, on, dark


def bright(h):
    """The strong color as LETTERS on a dark picture: a dark red or blue can't be read there → warm yellow."""
    r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
    return h if 0.3 * r + 0.59 * g + 0.11 * b > 125 else "#FFD84A"


def bgr(h):
    return tuple(int(h[i:i + 2], 16) for i in (5, 3, 1))


def clean(t):
    return re.sub(r"\s+", " ", str(t or "").replace("{", "(").replace("}", ")").replace("\\", "/")).strip()


def title_of(job, scenes):
    """The title for the design, and its "Part 2" (its own small label)."""
    t = clean(job.get("title")) or clean(next((s.get("text") for s in scenes if s.get("text") and not s.get("card")), ""))
    m = re.search(r"\s*[·\-–—]\s*(?:Part|ክፋል|ክፍል|Qaybta|Sehemu|Episode)\s*(\d+)\s*$", t, re.I)
    part = m.group(1) if m else ""
    t = t[:m.start()] if m else t
    words = t.split()
    return " ".join(words[:16]), part


def width(text, size):
    """About how wide bold letters are at this size (Ge'ez and CAPITAL letters are wider)."""
    n = 0.0
    for c in text:
        n += 0.21 if c in " .,:;'!|፡።" else 0.57 if "\u1200" <= c <= "\u139f" else 0.53 if c.isupper() or c.isdigit() else 0.46
    return n * size


def fit(text, size, room, rows, least=0.42):
    """The biggest letters at which the text fits in `rows` lines of `room` pixels, in even lines."""
    words, s = text.split(), float(size)
    m = re.match(r"^(.{2,40}?\s?[:፡፥—–])\s+(\S.*)$", text)  # "RSF: from … to …" — the name gets its own line
    if m and rows > 2 and len(m.group(2).split()) > 1 and len(m.group(1)) < len(text) * 0.5:
        s1, a = fit(m.group(1), size, room, 1, least)
        s2, b = fit(m.group(2), min(s1, size), room, rows - 1, least)
        if len(a) == 1:
            return s2, a + b
    while True:
        lines, cur = [], ""
        for x in words:
            if cur and width(cur + " " + x, s) > room:
                lines.append(cur)
                cur = x
            else:
                cur = (cur + " " + x).strip()
        lines += [cur] if cur else []
        if (len(lines) <= rows and all(width(l, s) <= room for l in lines)) or s <= size * least:
            break
        s *= 0.94
    if len(lines) == 2 and len(lines[0].split()) > 1:  # no lonely little word on the last line
        a, b = lines[0].split(), lines[1].split()
        while len(a) > 1 and width(" ".join([a[-1]] + b), s) <= min(room, width(" ".join(a[:-1]), s) * 1.15):
            b.insert(0, a.pop())
        lines = [" ".join(a), " ".join(b)]
    return int(s), lines[:rows]


# ---------- the text layer (subtitle engine: Ge'ez + Latin letters mix fine) ----------
def ass_head(w, W, H):
    return ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: T,%s,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,1,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
            "Style: B,%s,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,3,14,0,7,0,0,0,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n") % (W, H, w.FONT, w.FONT)


def say(w, text, x, y, size, color, an=7, t0=0.0, t1=36000.0, box=None, pad=0, heavy=0.0, shadow=0, extra="", layer=2):
    """One line of text. box = a solid box behind it; heavy = extra thick letters; shadow = a soft dark glow behind."""
    out, c = [], w.ass_color(color)
    line = lambda ly, st, tags, t: f"Dialogue: {ly},{w.ts(t0)},{w.ts(t1)},{st},,0,0,0,,{{\\an{an}\\pos({int(x)},{int(y)})\\fs{int(size)}{tags}{extra}}}{t}"
    if box:
        b = w.ass_color(box)
        return [line(layer, "B", f"\\c{c}\\3c{b}\\4c{b}\\bord{pad}", text)]
    if shadow:
        out.append(line(layer - 1, "T", f"\\c&H000000&\\3c&H000000&\\bord{shadow}\\blur{shadow}\\3a&H30&", text))
    out.append(line(layer, "T", f"\\c{c}\\3c{c}\\bord{size * heavy:.1f}\\shad0", text))
    return out


def burn(w, img, events, out, work, q=90):
    """A picture + its text layer → JPG (under 2 MB: YouTube's limit)."""
    raw, ass = work / (Path(out).stem + "_bg.png"), work / (Path(out).stem + ".ass")
    H, W = img.shape[:2]
    cv2.imwrite(str(raw), img, [cv2.IMWRITE_PNG_COMPRESSION, 1])
    ass.write_text(ass_head(w, W, H) + "\n".join(events) + "\n", encoding="utf-8")
    png = work / (Path(out).stem + "_t.png")
    w.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-vf", f"subtitles='{ass}'", "-frames:v", "1", str(png)])
    done = cv2.imread(str(png))
    for quality in (q, 84, 76, 65):
        cv2.imwrite(str(out), done, [cv2.IMWRITE_JPEG_QUALITY, quality])
        if Path(out).stat().st_size < 1_900_000:
            break
    raw.unlink(missing_ok=True)
    png.unlink(missing_ok=True)
    return out


# ---------- the pictures ----------
def subject(w, path, img):
    """Where to look in a picture: (x, y, faces?) as parts of its size."""
    f = w.face_focus(path)
    if f:
        return (f["left"] + f["right"]) / 2, (f["top"] + f["bottom"]) / 2, f
    g = cv2.cvtColor(cv2.resize(img, (96, 64), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
    e = cv2.GaussianBlur(np.abs(cv2.Laplacian(g, cv2.CV_32F)), (0, 0), 4) ** 2 + 1e-3
    ys, xs = np.mgrid[0:64, 0:96]
    x, y = float((xs * e).sum() / e.sum() / 95), float((ys * e).sum() / e.sum() / 63)
    return 0.5 + (x - 0.5) * 1.3, min(0.6, max(0.35, y)), None


def cover(img, W, H, cx=0.5, cy=0.4, zoom=1.0, at=0.5, aty=0.5):
    """The picture cut to W x H so that its point (cx, cy) sits at (at, aty) of the frame — never past its edges."""
    h, w_ = img.shape[:2]
    k = max(W / w_, H / h) * zoom
    x = min(max(cx * w_ * k - at * W, 0), w_ * k - W)
    y = min(max(cy * h * k - aty * H, 0), h * k - H)
    return cv2.warpAffine(img, np.float32([[k, 0, -x], [0, k, -y]]), (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def grade(img, sat=1.22, con=1.12):
    """A little more color and contrast, then sharper: a thumbnail is seen very small."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    hsv[..., 1] = cv2.LUT(hsv[..., 1], np.clip(np.arange(256) * sat, 0, 255).astype(np.uint8))
    img = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
    img = cv2.LUT(img, np.clip((np.arange(256) - 118) * con + 118, 0, 255).astype(np.uint8))
    return cv2.addWeighted(img, 1.45, cv2.GaussianBlur(img, (0, 0), 2.2), -0.45, 0)


def shade(img, mask, color=(0, 0, 0)):
    """Darken (or color) the picture where mask (0..1) is high."""
    m = mask.astype(np.float32)[..., None]
    return (img * (1 - m) + np.float32(color) * m).astype(np.uint8)


def open_picture(w, row):
    """The picture of a scene, not bigger than we need, and where to look in it (kept in the row)."""
    if "x" not in row or row.get("img") is None:
        img = cv2.imread(str(row["path"]))
        if img is None or min(img.shape[:2]) < 200:
            raise RuntimeError(f"picture {row['path']} can't be opened")
        k = 2200 / min(img.shape[:2])
        row["img"] = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else img
        if "x" not in row:
            row["x"], row["y"], row["faces"] = subject(w, row["path"], row["img"])
    return row


def best_pictures(w, picture, ids, want=4):
    """The strongest pictures for a thumbnail: faces first, then lively and colorful ones, spread over the video.
    picture(i) = the scene's row {"path", "frame", "strong"}; at most 40 scenes are looked at."""
    ids = list(ids)
    if len(ids) > 40:
        ids = [ids[round(k * (len(ids) - 1) / 39)] for k in range(40)]
    rows = []
    for i in ids:
        try:
            p = open_picture(w, picture(i))
        except Exception as e:
            w.log(f"   (picture of scene {i + 1} not used for the thumbnails: {str(e)[-100:]})")
            continue
        f = p["faces"]
        small = cv2.resize(p["img"], (320, 180), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        size = (f["bottom"] - f["top"]) if f else 0
        score = (min(1.0, size * 2.2) * 1.3 if f else 0) + float(small.std()) / 70 + float(hsv[..., 1].mean()) / 200
        score += 0.35 if p.get("strong") else 0
        score -= 0.6 if p.get("frame") else 0  # a frame of the video may have words on it
        score -= 0.7 if small.mean() < 35 or small.mean() > 225 else 0
        rows.append((score, i))
        p["img"] = None  # opened again only when it is chosen
    rows.sort(reverse=True)
    return [open_picture(w, picture(i)) for _, i in rows[:want]]


def paste_logo(img, logo, x, y, max_w, max_h, right=False, bottom=False, plate=True):
    """The logo, with a soft dark glow so it is readable on any picture. Returns its height."""
    lg = cv2.imread(str(logo), cv2.IMREAD_UNCHANGED) if logo else None
    if lg is None:
        return 0
    if lg.ndim == 2:
        lg = cv2.cvtColor(lg, cv2.COLOR_GRAY2BGRA)
    elif lg.shape[2] == 3:
        lg = cv2.cvtColor(lg, cv2.COLOR_BGR2BGRA)
    k = min(max_w / lg.shape[1], max_h / lg.shape[0])
    lg = cv2.resize(lg, (max(2, int(lg.shape[1] * k)), max(2, int(lg.shape[0] * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    h, w_ = lg.shape[:2]
    x, y = int(x - w_ if right else x), int(y - h if bottom else y)
    if x < 0 or y < 0 or x + w_ > img.shape[1] or y + h > img.shape[0]:
        return 0
    if plate:
        glow = np.zeros(img.shape[:2], np.float32)
        glow[y:y + h, x:x + w_] = lg[..., 3] / 255 * 0.7
        img[:] = shade(img, cv2.GaussianBlur(glow, (0, 0), 14))
    a = lg[..., 3:].astype(np.float32) / 255
    img[y:y + h, x:x + w_] = (img[y:y + h, x:x + w_] * (1 - a) + lg[..., :3] * a).astype(np.uint8)
    return h


# ---------- 🖼️ the 4 thumbnails ----------
def make_thumbs(w, picture, ids, job, scenes, logo, work):
    """4 designs, 1920x1080. The bottom right corner stays free: YouTube puts the video's length there."""
    W, H, M = 1920, 1080, 80
    title, part = title_of(job, scenes)
    main, on, dark = look_of(job)
    lang = job.get("lang", "ti")
    tag = " · ".join(x for x in (TAGS.get(job.get("style"), {}).get(lang, ""), f"{PART.get(lang, 'PART')} {part}" if part else "") if x)
    best = best_pictures(w, picture, ids)
    if not best:
        return []
    pick = lambda k: best[k % len(best)]
    gx, gy = np.meshgrid(np.linspace(0, 1, W, dtype=np.float32), np.linspace(0, 1, H, dtype=np.float32))
    smooth = lambda v, a, b: np.clip((v - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((v - a) / (b - a), 0, 1))

    def photo(p, left=0.0, right=1.0, zoom=1.0, aty=0.42):
        """The picture inside its own part of the frame (left..right), its subject in the middle of it."""
        x0, x1 = int(W * left), int(W * right)
        im = np.zeros((H, W, 3), np.uint8)
        im[:] = bgr(dark)
        im[:, x0:x1] = grade(cover(p["img"], x1 - x0, H, p["x"], p["y"], zoom, 0.5, aty))
        return im

    def fitted(size, room, rows, high):
        """Letters as big as the width AND the height allow."""
        while True:
            z, ls = fit(title, size, room, rows)
            if z * 1.02 * len(ls) <= high or size < 60:
                return z, ls
            size *= 0.93

    def cinema(out):  # 1 · the title big on the left, the picture on the right
        im = photo(pick(0), 0.30, 1.0)
        im = shade(im, np.clip(1.0 - smooth(gx, 0.30, 0.68) + 0.5 * smooth(gy, 0.72, 1.0), 0, 1), bgr(dark))
        size, lines = fitted(230, W * 0.52, 5, 690)
        step, ev = size * 1.02, []
        top = 220 + (690 - step * len(lines)) / 2
        cv2.rectangle(im, (M, int(top + size * 0.12)), (M + 16, int(top + step * len(lines) - size * 0.02)), bgr(main), -1)
        for k, l in enumerate(lines):
            ev += say(w, l, M + 52, top + k * step, size, bright(main) if k == 0 and len(lines) > 1 else "#FFFFFF", heavy=0.012, shadow=12)
        lh = paste_logo(im, logo, M, 56, 330, 150)
        if tag:
            ev += say(w, tag, M + 52 + 16, top + step * len(lines) + 34, 58, on, box=main, pad=16)
        return burn(w, im, ev, out, work)

    def slash(out):  # 2 · a slanted color panel with the title, a white line, the picture beside it
        im = photo(pick(1), 0.50, 1.0)
        size, lines = fitted(215, W * 0.46, 5, 720)
        step = size * 1.02
        edge = lambda d: np.array([[0, 0], [int(W * 0.63) + d, 0], [int(W * 0.51) + d, H], [0, H]], np.int32)
        sh_ = np.zeros((H, W), np.float32)
        cv2.fillPoly(sh_, [edge(46)], 0.75)
        im = shade(im, cv2.GaussianBlur(sh_, (0, 0), 26))
        cv2.fillPoly(im, [edge(20)], (255, 255, 255), cv2.LINE_AA)
        panel = np.zeros((H, W), np.uint8)
        cv2.fillPoly(panel, [edge(0)], 255, cv2.LINE_AA)
        c1 = np.float32(bgr(main))
        tone = (1.0 - 0.20 * gy)[..., None]
        im = shade(im, panel.astype(np.float32) / 255, 0)
        im = np.clip(im + (c1 * tone) * (panel.astype(np.float32) / 255)[..., None], 0, 255).astype(np.uint8)
        top, ev = (H - step * len(lines)) / 2 + 20, []
        for k, l in enumerate(lines):
            ev += say(w, l, M, top + k * step, size, on, heavy=0.014)
        if tag:
            ev += say(w, tag, M + 16, top - 104, 52, "#FFFFFF" if on != "#FFFFFF" else "#111111", box="#111111" if on != "#FFFFFF" else "#FFFFFF", pad=16)
        paste_logo(im, logo, W - M, 56, 330, 170, right=True)
        return burn(w, im, ev, out, work)

    def two(out):  # 3 · two pictures cut by a slanted line, the title across the bottom
        a = photo(pick(0), 0.0, 0.57 if len(best) > 1 else 1.0, 1.0, 0.36)
        if len(best) > 1:
            b = photo(pick(1), 0.43, 1.0, 1.0, 0.36)
            m = np.zeros((H, W), np.uint8)
            cv2.fillPoly(m, [np.array([[int(W * 0.56), 0], [W, 0], [W, H], [int(W * 0.44), H]], np.int32)], 255, cv2.LINE_AA)
            im = (a * (1 - m[..., None] / 255.0) + b * (m[..., None] / 255.0)).astype(np.uint8)
            cv2.line(im, (int(W * 0.56), -20), (int(W * 0.44), H + 20), bgr(main), 14, cv2.LINE_AA)
        else:
            im = a
        size, lines = fit(title, 190, W - 2 * M - 40, 2 if len(title) < 60 else 3)
        step = size * 1.02
        top = H - 78 - step * len(lines)
        im = shade(im, 0.96 * smooth(gy, max(0.2, top / H - 0.2), min(0.95, top / H + 0.16)), bgr(dark))
        ev = []
        for k, l in enumerate(lines):
            ev += say(w, l, W / 2, top + k * step, size, "#FFFFFF" if k or len(lines) == 1 else bright(main), an=8, heavy=0.012, shadow=10)
        if tag:
            ev += say(w, tag, W / 2, top - 74, 50, on, an=8, box=main, pad=14)
        im2 = im if len(best) == 1 else None  # the logo sits on the slanted line, never on a face
        paste_logo(im, logo, M if im2 is not None else W * 0.55 + 90, 50, 180 if im2 is None else 320, 160, right=im2 is None)
        return burn(w, im, ev, out, work)

    def boxes(out):  # 4 · a close picture, every line of the title in its own solid box
        im = photo(pick(2 if len(best) > 2 else 0), 0.0, 1.0, 1.0)
        im = shade(im, np.clip(0.75 * (1 - smooth(gx, 0.0, 0.6)) * smooth(gy, 0.15, 0.9) + 0.35 * smooth(gy, 0.75, 1), 0, 0.85), bgr(dark))
        size, lines = fitted(180, W * 0.60, 5, 560)
        pad = max(12, int(size * 0.10))
        step = size + pad * 2 + 10
        top, ev = H - 90 - step * len(lines), []
        for k, l in enumerate(lines):
            first = k == 0
            ev += say(w, l, M + pad, top + pad + k * step, size, on if first else "#111111", box=main if first else "#FFFFFF", pad=pad)
        if tag:
            ev += say(w, tag, M + 4, top - 84, 56, "#FFFFFF", heavy=0.01, shadow=8)
        paste_logo(im, logo, W - M, 56, 330, 170, right=True)
        cv2.rectangle(im, (0, 0), (W - 1, H - 1), bgr(main), 14)
        return burn(w, im, ev, out, work)

    outs = []
    for n, design in enumerate((cinema, slash, two, boxes), 1):
        try:
            outs.append(design(work / f"thumb_{n}.jpg"))
        except Exception as e:
            w.log(f"⚠️ thumbnail {n}: {str(e)[-250:]}")
    return outs


# ---------- 📱 the 30-second Short ----------
SW, SH_ = 1080, 1920
SPEECH = 25.2   # seconds of narration at most (with the small breaths between the sentences)
END = 3.6       # the last card
RATE = 48000


def sound(w, path, work, name):
    """A file's sound as numbers (mono, 48 kHz)."""
    f = work / f"{name}.wav"
    w.sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vn", "-ac", "1", "-ar", str(RATE), "-c:a", "pcm_s16le", str(f)])
    with wave.open(str(f)) as r:
        a = np.frombuffer(r.readframes(r.getnframes()), np.int16).astype(np.float32) / 32768
    f.unlink(missing_ok=True)
    return a


def sentences(text):
    return [x.strip() for x in re.findall(r"[^።?!.፧]+[።?!.፧]*(?:\d+[^።?!.፧]*[።?!.፧]*)?", clean(text)) if re.search(r"\w", x)]


def cut_lines(text, a):
    """The scene's sentences with their real times: the cuts are the voice's own pauses, so no word is ever cut in the
    middle. When a pause is not clear, the sentences stay together. → [(text, from, to)]"""
    hop = RATE // 50
    n = len(a) // hop
    if n < 25:
        return []
    rms = np.sqrt((a[:n * hop].reshape(n, hop) ** 2).mean(1) + 1e-12)
    loud = rms > max(0.006, np.percentile(rms, 90) * 0.09)
    on = np.flatnonzero(loud)
    if not len(on):
        return []
    first, last = on[0], on[-1] + 1
    quiet, k = [], first
    while k < last:
        if not loud[k]:
            j = k
            while j < last and not loud[j]:
                j += 1
            if j - k >= 9:  # 0.18 s
                quiet.append((k, j))
            k = j
        k += 1
    lines = sentences(text)
    total = max(1, sum(len(x) for x in lines))
    out, start, held, seen, used = [], first, [], 0, -1
    for i, l in enumerate(lines):
        held.append(l)
        seen += len(l)
        if i == len(lines) - 1:
            break
        guess = first + (last - first) * seen / total
        near = [(q[1] - q[0] - abs((q[0] + q[1]) / 2 - guess) * 0.18, q) for q in quiet if q[0] > max(used, start + 25) and abs((q[0] + q[1]) / 2 - guess) < 75]
        if near:
            q = max(near)[1]
            if q[1] - q[0] >= 14:  # a real pause after a sentence (0.28 s), not a comma
                out.append((" ".join(held), start / 50, q[0] / 50))
                start, used, held = q[1], q[1], []
    out.append((" ".join(held), start / 50, last / 50))
    return [(t, max(0.0, x - 0.04), y + 0.10) for t, x, y in out if y - x > 0.5]


def ask_ai(w, lines, job):
    """Which sentences make people want to see the whole video? One small question to OpenAI (well under a cent)."""
    key = w._ssm("/hehulab/openai_key")
    if not key:
        return []
    kind = {"news": "news bulletin (take one sentence from as many stories as fit)", "docu": "documentary", "ad": "advert",
            "anim": "children's cartoon"}.get(job.get("style"), "story")
    ask = (f"These are the narrator's sentences of a {kind} called \"{clean(job.get('title'))}\", with their length in seconds. Pick the ones for a "
           f"vertical teaser of 18 to {SPEECH:.0f} seconds in total: first the sentence that makes people stop scrolling, then the strongest ones; "
           "for a story never tell how it ends. Keep them in the order of the list. Every picked sentence must be clear and TRUE on its own, "
           "without the sentences around it (nothing like 'this' or 'he' that nobody can understand, nothing that sounds different alone). "
           "Answer ONLY JSON: {\"pick\": [numbers]}\n\n"
           + "\n".join(f"{n}. ({l['b'] - l['a']:.1f} s) {l['text']}" for n, l in enumerate(lines[:220], 1)))
    for model in ("gpt-6-luna", "gpt-5.4-mini", "gpt-5.5"):
        try:
            req = urllib.request.Request("https://api.openai.com/v1/chat/completions", method="POST",
                                         data=json.dumps({"model": model, "messages": [{"role": "user", "content": ask}]}).encode(),
                                         headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=40) as r:
                said = json.loads(r.read())["choices"][0]["message"]["content"]
            return [int(x) - 1 for x in json.loads(re.search(r"\{.*\}", said, re.S).group(0))["pick"]]
        except Exception as e:
            w.log(f"   (teaser choice, {model}: {str(e)[:120]})")
    return []


def choose(w, lines, job):
    """The Short's sentences: everything when the video is short, else the AI's choice, else the first one + others
    spread over the video."""
    long = lambda l: l["b"] - l["a"] + 0.22
    if sum(map(long, lines)) <= SPEECH:
        return lines
    got, room = [], SPEECH
    for i in sorted({i for i in ask_ai(w, lines, job) if 0 <= i < len(lines)}):
        if long(lines[i]) <= room:
            got.append(i)
            room -= long(lines[i])
    if SPEECH - room < 8:
        got, room = [], SPEECH
        ok = [i for i, l in enumerate(lines) if 1.2 <= long(l) <= 11] or [min(range(len(lines)), key=lambda i: long(lines[i]))]
        firsts = [i for i in ok if i == 0 or lines[i]["scene"] != lines[i - 1]["scene"]] or ok  # a scene's first sentence stands alone best
        end = len(firsts) if job.get("style") in ("news", "ad") else max(1, math.ceil(len(firsts) * 0.8))  # a story's ending stays secret
        order = [firsts[0]] + sorted(firsts[1:end], key=lambda i: (not lines[i].get("strong"), (i * 7919) % 101)) + ok
        for i in order:
            if i not in got and long(lines[i]) <= room:
                got.append(i)
                room -= long(lines[i])
    return [lines[i] for i in sorted(got)]


class Shot:
    """One picture (or AI clip) for a few seconds, with a slow camera move, upright."""

    def __init__(self, pic, seconds, how, clip=None, clip_from=0.0):
        self.img, self.x, self.y, self.f, self.how, self.seconds = pic["img"], pic["x"], pic["y"], pic["faces"], how, max(0.5, seconds)
        self.cap = cv2.VideoCapture(str(clip)) if clip else None
        self.at, self.want = -1, 0
        if self.cap is not None:
            self.fps = self.cap.get(cv2.CAP_PROP_FPS) or 24
            self.skip = int(clip_from * self.fps)

    def picture(self, t):
        if self.cap is None:
            return self.img
        while self.at < self.skip + int(t * self.fps):
            ok, im = self.cap.read()
            if not ok:
                break
            self.img, self.at = im, self.at + 1
        return self.img

    def frame(self, t, dx=0.0, dy=0.0, zoom=1.0):
        im = self.picture(max(0.0, t))
        h, w_ = im.shape[:2]
        p = min(1.0, max(0.0, t / self.seconds))
        p = p * p * (3 - 2 * p) * 0.5 + p * 0.5
        wide = min(1.0, SW / SH_ * h / w_)  # how much of the picture's width an upright frame shows
        z = {"in": 1.02 + 0.12 * p, "out": 1.16 - 0.12 * p, "close": 1.34 + 0.10 * p}.get(self.how, 1.05) * zoom
        cx = self.x
        if self.how in ("right", "left"):  # a slow look across a wide picture, around its subject
            reach = min(0.17, max(0.0, (1 - wide) / 2))
            cx = min(max(self.x, wide / 2 + reach * 0.6), 1 - wide / 2 - reach * 0.6) + (p - 0.5) * 2 * reach * 0.6 * (1 if self.how == "right" else -1)
        k = max(SW / w_, SH_ / h) * z
        x = min(max(cx * w_ * k - SW / 2, 0), max(0, w_ * k - SW))
        y = min(max(self.y * h * k - SH_ * (0.33 if self.f else 0.42), 0), max(0, h * k - SH_))
        return cv2.warpAffine(im, np.float32([[k, 0, -x + dx * SW], [0, k, -y + dy * SH_]]), (SW, SH_), flags=cv2.INTER_LINEAR,
                              borderMode=cv2.BORDER_REFLECT_101)


def whip(a, b, p, ta, tb, up=False):
    """Whip pan: both pictures rush by, blurred in the direction they move."""
    e = p * p * p * (p * (6 * p - 15) + 10)
    speed = 30 * p * p * (1 - p) * (1 - p)
    out = np.empty((SH_, SW, 3), np.uint8)
    if up:
        s = int(e * SH_)
        fa, fb = a.frame(ta), b.frame(tb)
        out[:SH_ - s], out[SH_ - s:] = fa[s:], fb[:s]
    else:
        s = int(e * SW)
        fa, fb = a.frame(ta), b.frame(tb)
        out[:, :SW - s], out[:, SW - s:] = fa[:, s:], fb[:, :s]
    k = int(speed * 95) | 1
    return cv2.blur(out, (1, k) if up else (k, 1)) if k > 3 else out


def rush(im, amount):
    """Zoom blur (from the middle outwards)."""
    if amount < 0.02:
        return im
    small = cv2.resize(im, (SW // 2, SH_ // 2), interpolation=cv2.INTER_AREA)
    c, tot = (SW / 4, SH_ / 4), small.astype(np.uint16)
    for i in range(1, 8):
        tot += cv2.warpAffine(small, cv2.getRotationMatrix2D(c, 0, 1 + amount * i / 7), (SW // 2, SH_ // 2), borderMode=cv2.BORDER_REFLECT_101)
    return cv2.resize((tot // 8).astype(np.uint8), (SW, SH_), interpolation=cv2.INTER_LINEAR)


def through(a, b, p, ta, tb):
    """Zoom through: dive into the first picture, come out in the second."""
    if p < 0.5:
        q = (p * 2) ** 2
        return rush(a.frame(ta, zoom=1 + 0.9 * q), 0.35 * q)
    q = (1 - (p - 0.5) * 2) ** 2
    return rush(b.frame(tb, zoom=1 + 0.45 * q), 0.35 * q)


def flash(a, b, p, ta, tb):
    """A camera flash."""
    q = max(0.0, 1 - abs(p - 0.4) / 0.6) ** 1.5
    im = a.frame(ta, zoom=1 + 0.06 * p) if p < 0.4 else b.frame(tb, zoom=1 + 0.10 * (1 - p))
    return cv2.addWeighted(im, 1 - 0.8 * q, np.full_like(im, 255), 0.8 * q, 0)


def effects(at, total):
    """Our own soft whooshes (filtered noise) at the cuts, and a low hit when the last card comes."""
    rng = np.random.default_rng(7)
    out = np.zeros(int((total + 1) * RATE), np.float32)
    for t in at[:-1]:
        n = int(0.42 * RATE)
        noise = rng.standard_normal(n).astype(np.float32)
        sm = np.convolve(noise, np.ones(24, np.float32) / 24, "same")
        x = np.linspace(0, 1, n, dtype=np.float32)
        s = int(max(0, t - 0.21) * RATE)
        out[s:s + n] += sm * np.sin(np.pi * x ** 0.8) ** 2 * 0.42
    n = int(1.1 * RATE)
    x = np.arange(n, dtype=np.float32) / RATE
    s = int(at[-1] * RATE)
    hit = np.sin(2 * np.pi * (52 * x + 9 * (1 - np.exp(-x * 9)))) * np.exp(-x * 4.2) * 0.5
    out[s:s + n] += hit[:len(out[s:s + n])]
    return out


def captions(w, picked, main):
    """Big words, 3-4 at a time, that pop in as the narrator says them (most people watch without sound)."""
    ev = []
    for l in picked:
        words = l["text"].split()
        groups, cur = [], []
        for x in words:
            if cur and (len(cur) >= 4 or width(" ".join(cur + [x]), 92) > SW * 0.80 * 1.5):
                groups.append(cur)
                cur = []
            cur.append(x)
            if re.search(r"[፡፣፤,;:።?!]$", x) and len(cur) >= 2 and x != "፡":
                groups.append(cur)
                cur = []
        groups += [cur] if cur else []
        if len(groups) > 1 and len(groups[-1]) == 1 and len(groups[-2]) <= 4:
            lone = groups.pop()
            groups[-1] += lone
        total, t = sum(len("".join(g)) + 1 for g in groups), l["at"]
        for k, g in enumerate(groups):
            d = (l["b"] - l["a"]) * (len("".join(g)) + 1) / total
            size, rows = fit(" ".join(g), 104, SW * 0.84, 2, 0.5)
            pop = "\\fscx82\\fscy82\\t(0,90,\\fscx105\\fscy105)\\t(90,170,\\fscx100\\fscy100)"
            for ly, tags in ((3, f"\\c&H000000&\\3c&H000000&\\bord{size * 0.13:.0f}\\blur3\\3a&H18&"), (4, f"\\c{w.ass_color(bright(main) if k == 0 and l is picked[0] else '#FFFFFF')}\\bord0")):
                ev.append(f"Dialogue: {ly},{w.ts(t)},{w.ts(t + d)},T,,0,0,0,,{{\\an5\\pos({SW // 2},{int(SH_ * 0.72)})\\fs{size}{tags}{pop}}}" + "\\N".join(rows))
            t += d
    return ev


def make_short(w, scenes, dur, pieces, voices, picture, clips, job, logo, music, work):
    """pieces = every scene's finished piece (its sound), voices = the narrator's own files where we have them,
    picture(i) = the scene's picture row, clips = {scene: AI clip}, music = [(from, song file)] of the video.
    → short.mp4, or None when the video has nothing to make one from."""
    lines = []
    for i, sc in enumerate(scenes):
        if sc.get("card") or not sc.get("text"):
            continue
        for text, a, b in cut_lines(sc["text"], sound(w, voices.get(i) or pieces[i], work, "say")):
            lines.append({"scene": i, "text": text, "a": a, "b": b, "strong": i in clips or bool(sc.get("moment"))})
    if not lines:
        return None
    picked = choose(w, lines, job)
    if not picked:
        return None
    main, on, dark = look_of(job)
    title, part = title_of(job, scenes)
    lang = job.get("lang", "ti")
    # the timeline: sentence after sentence with a small breath
    t, voice, cache, shots, cuts = 0.25, [], {}, [], []
    moves = ["right", "in", "left", "out"]
    for n, l in enumerate(picked):
        l["at"] = t
        i, long = l["scene"], l["b"] - l["a"]
        if i not in cache:
            cache = {i: sound(w, voices.get(i) or pieces[i], work, "say")}
        s = cache[i][int(l["a"] * RATE):int(l["b"] * RATE)].copy()
        f = min(len(s) // 2, 480)
        s[:f] *= np.linspace(0, 1, f)
        s[-f:] *= np.linspace(1, 0, f)
        voice.append((t, s))
        begin = 0.0 if n == 0 else t - 0.11
        t += long + (0.22 if n < len(picked) - 1 else 0.35)
        room = t - 0.11 - begin
        parts = max(1, round(room / 3.0))  # a new view about every 3 seconds
        for k in range(parts):
            how = moves[len(shots) % 4] if k % 2 == 0 else "close"
            c = clips.get(i)
            shots.append((begin + room * k / parts, room / parts, i, how, c, l["a"] + room * k / parts))
    speech_end, total = t, t + END
    pics = {i: open_picture(w, picture(i)) for i in sorted({x["scene"] for x in picked})}
    stage = [Shot(pics[i], d + 0.5, how, c, cf) for _, d, i, how, c, cf in shots]
    starts = [s[0] for s in shots] + [speech_end]
    # ---- the last card: the first picture, dark and soft, the logo, the title, "watch the full video"
    card = cv2.GaussianBlur(cv2.resize(Shot(pics[picked[0]["scene"]], 1, "in").frame(0), (SW // 4, SH_ // 4)), (0, 0), 7)
    card = cv2.convertScaleAbs(cv2.resize(card, (SW, SH_), interpolation=cv2.INTER_LINEAR), alpha=0.38)
    lg = cv2.imread(str(logo), cv2.IMREAD_UNCHANGED) if logo else None

    def end_frame(q):
        im = card.copy()
        if lg is not None:
            pop = 0.4 + 0.72 * min(1, q / 0.28) if q < 0.28 else 1.12 - 0.12 * min(1, (q - 0.28) / 0.18)
            z = min(520 / lg.shape[1], 360 / lg.shape[0]) * pop
            paste_logo(im, logo, SW / 2 - lg.shape[1] * z / 2, 640 - lg.shape[0] * z / 2, lg.shape[1] * z, lg.shape[0] * z, plate=False)
        return im

    class Card:
        frame = staticmethod(lambda q, dx=0, dy=0, zoom=1.0: end_frame(max(0.0, q)))

    stage.append(Card())
    # ---- how each cut is made: big ones between sentences, a clean punch-in inside a sentence
    big = [lambda *a: whip(*a), through, lambda *a: whip(*a, up=True), flash]
    calm = [through, lambda *a: whip(*a), through]
    plan, n = [], 0
    for k in range(1, len(stage)):
        same = k < len(shots) and shots[k][2] == shots[k - 1][2]
        if same:
            plan.append(None)
        else:
            bank = calm if job.get("style") == "docu" else big
            plan.append(bank[n % len(bank)] if k < len(shots) else through)
            n += 1
    T = 0.17  # half a transition
    # ---- words
    ev = captions(w, picked, main)
    size, rows = fit(title, 96, SW * 0.80, 3)
    pad = 16
    for k, r in enumerate(rows):  # the title at the top, first seconds
        ev += say(w, r, SW / 2, SH_ * 0.655 - (len(rows) - k) * (size + pad * 2 + 8), size, on if k == 0 else "#111111", an=8, t0=0.15 + 0.08 * k, t1=min(4.2, speech_end - 0.2),
                  box=main if k == 0 else "#FFFFFF", pad=pad, extra="\\fad(180,220)", layer=5)
    ev += say(w, "Made with AI · HehuLab", 60, 150, 30, "#FFFFFF", t1=total, shadow=3, layer=6, extra="\\alpha&H30&")
    e0 = speech_end + 0.45
    y = 900 if lg is not None else 720
    size, rows = fit(title, 104, SW * 0.84, 3)
    for k, r in enumerate(rows):
        ev += say(w, r, SW / 2, y + k * size * 1.04, size, "#FFFFFF", an=8, t0=e0 + 0.08 * k, t1=total, shadow=8, extra="\\fad(260,0)")
    y += len(rows) * size * 1.04 + 70
    size, rows = fit(FULL.get(lang, FULL["en"]), 68, SW * 0.74, 1)
    ev += say(w, "▶  " + rows[0], SW / 2, y, size, on, an=8, t0=e0 + 0.35, t1=total, box=main, pad=24, extra="\\fad(260,0)")
    name = clean((job.get("yt_sub") or {}).get("channel") or (job.get("intro") or {}).get("name")
                 or str((job.get("opening") or {}).get("channel") or "").split("·")[0])
    if name:
        ev += say(w, name, SW / 2, y + size + 80, 54, bright(main), an=8, t0=e0 + 0.5, t1=total, shadow=6, extra="\\fad(260,0)")
    ass = work / "short.ass"
    ass.write_text(ass_head(w, SW, SH_) + "\n".join(ev) + "\n", encoding="utf-8")
    # ---- sound: the voice, the whooshes; the video's music under it (the voice pushes it down)
    N = int(total * RATE)
    v = np.zeros(N + RATE, np.float32)
    for at, s in voice:
        a = int(at * RATE)
        v[a:a + len(s)] += s
    marks = [starts[k + 1] for k, f in enumerate(plan) if f]
    fx = effects(marks, total) * 0.55
    tracks = []
    for nme, data in (("voice", v[:N]), ("fx", fx[:N])):
        f = work / f"short_{nme}.wav"
        with wave.open(str(f), "wb") as o:
            o.setnchannels(1)
            o.setsampwidth(2)
            o.setframerate(RATE)
            o.writeframes((np.clip(data, -1, 1) * 32767).astype(np.int16).tobytes())
        tracks.append(f)
    ins = ["-i", str(tracks[0]), "-i", str(tracks[1])]
    song = None
    if music:  # the song that plays at the first picked sentence
        t0 = sum(dur[:picked[0]["scene"]])
        song = [m for m in music if m[0] <= t0 + 0.5][-1:] or music[:1]
        song = song[0][1]
    if song:
        long = w.media_seconds(song)
        ins += ["-stream_loop", "-1", "-ss", f"{min(12.0, max(0.0, long * 0.12)):.2f}", "-i", str(song)]
        af = (f"[1:a]aformat=channel_layouts=stereo[v0];[2:a]aformat=channel_layouts=stereo[fx];[v0]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,asplit=2[v][key];"
              f"[3:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{total:.2f},loudnorm=I=-21:TP=-3,aresample=48000,afade=t=in:d=0.3,afade=t=out:st={total - 1.2:.2f}:d=1.2[bed];"
              "[bed][key]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=450[duck];"
              "[v][fx][duck]amix=inputs=3:duration=first:normalize=0,alimiter=limit=0.95[a]")
    else:
        af = ("[1:a]aformat=channel_layouts=stereo,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[v];[2:a]aformat=channel_layouts=stereo[fx];"
              "[v][fx]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]")
    out = work / "short.mp4"
    err = open(work / "short_err.txt", "wb")
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{SW}x{SH_}", "-r", str(w.FPS), "-i", "-", *ins,
                          "-filter_complex", f"[0:v]subtitles='{ass}',format=yuv420p[vv];{af}", "-map", "[vv]", "-map", "[a]", "-c:v", "libx264",
                          "-preset", "veryfast", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out)],
                         stdin=subprocess.PIPE, stderr=err)
    corner = np.zeros((SH_, SW, 3), np.uint8)  # the small logo at the top right, drawn once
    small = paste_logo(corner, logo, SW - 60, 130, 210, 120, right=True, plate=False) if logo else 0
    if small:
        wh = np.full_like(corner, 255)
        paste_logo(wh, logo, SW - 60, 130, 210, 120, right=True, plate=False)
        box = (slice(130, 130 + small), slice(SW - 60 - 210, SW - 60))
        alpha = 1 - (wh[box].astype(np.float32) - corner[box]).mean(2, keepdims=True) / 255
        add = corner[box].astype(np.float32)
    vig = np.clip(1.08 - 0.5 * np.linspace(-1, 1, SH_, dtype=np.float32) ** 4, 0.55, 1)
    vig = cv2.merge([np.repeat((np.minimum(vig, 1) * 255).astype(np.uint8)[:, None], SW, 1)] * 3)
    try:
        k = 0
        for f in range(int(total * w.FPS)):
            now = f / w.FPS
            while k + 1 < len(starts) and now >= starts[k + 1]:
                k += 1
            im = None
            for j in (k, k + 1):  # inside a transition (around the start of shot j)?
                if 1 <= j < len(starts) and plan[j - 1] and abs(now - starts[j]) < T:
                    im = plan[j - 1](stage[j - 1], stage[j], (now - starts[j] + T) / (2 * T), now - starts[j - 1], now - starts[j] + T)
                    break
            if im is None:
                im = stage[k].frame(now - starts[k] + (T if k else 0))
            if now < speech_end - T:
                im = cv2.multiply(im, vig, scale=1 / 255)
                if small:
                    im[box] = (im[box] * (1 - alpha) + add).clip(0, 255).astype(np.uint8)
            p.stdin.write(im.tobytes())
        p.stdin.close()
    except BrokenPipeError:
        pass
    p.wait()
    err.close()
    if p.returncode or not out.exists():
        raise RuntimeError((work / "short_err.txt").read_text(errors="replace")[-400:])
    w.log(f"   📱 Short: {total:.0f} s from scene(s) {', '.join(str(x) for x in sorted({l['scene'] + 1 for l in picked}))}")
    return out
