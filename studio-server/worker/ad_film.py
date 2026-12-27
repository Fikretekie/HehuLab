"""📣 Dec 27 (Fik: "professional ads that we see always in YouTube… the avatar on one side, the other side the numbers"): films the moving ad page
(ad_page.py) frame by frame in a browser, wide and upright, with the talking avatar inside, and makes the ad's own music (made by this file:
nobody else's song, so it is allowed in paid ads). worker.py do_ad() calls it; `python3 ad_film.py shoot job.json` is one filming process."""
import json
import math
import os
import subprocess
import sys
import threading
import time
import wave
from pathlib import Path

HERE = Path(__file__).parent
FPS, SIZE = 30, {"wide": (1920, 1080), "tall": (1080, 1920)}
LEAD, TAIL, SHORTEST = 0.15, 0.4, 2.4  # quiet before / after each part's voice; a part is never shorter


def timeline(parts, seconds):
    """parts + how long each one's voice is -> the parts with from / to / voice / v0 (seconds)."""
    out, t = [], 0.0
    for p, s in zip(parts, seconds):
        d = max(SHORTEST, s + LEAD + TAIL) + (0.8 if p["type"] == "close" else 0)
        d = round(d * FPS) / FPS
        out.append({**p, "from": round(t, 4), "to": round(t + d, 4), "voice": round(s, 3), "v0": LEAD})
        t += d
    return out


def groups(parts):
    """The avatar's shots: neighbours with a face are one shot. -> [[first, last], …]"""
    out = []
    for i, p in enumerate(parts):
        if p.get("face"):
            if out and out[-1][1] == i - 1:
                out[-1][1] = i
            else:
                out.append([i, i])
    return out


def read_wav(path, rate=48000):
    import numpy as np
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, "<i2").astype(np.float32) / 32768


def write_wav(path, x, rate=48000):
    import numpy as np
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


def speech(parts, files, rate=48000):
    """Every part's voice at its place on the film."""
    import numpy as np
    out = np.zeros(int(parts[-1]["to"] * rate) + 1, np.float32)
    for p, f in zip(parts, files):
        if f:
            x, at = read_wav(f, rate), int((p["from"] + p["v0"]) * rate)
            x = x[:max(0, len(out) - at)]
            out[at:at + len(x)] += x
    return out


CALM, UP = .94, .86  # the music keeps the level it had before the air sound went down


def music(parts, mood="upbeat", rate=48000):
    """🎵 Our own beat + soft sounds for what moves (a new part, rows, numbers). mood: upbeat · calm · none (only the sounds)."""
    import numpy as np
    total = parts[-1]["to"]
    n, rng = int(total * rate), np.random.default_rng(3)
    o = np.zeros(n + rate * 4, np.float32)

    def add(s, at, g):
        i = int(max(0, at) * rate)
        o[i:i + len(s)] += (s * g)[:max(0, len(o) - i)]
    T = lambda d: np.arange(int(d * rate)) / rate
    lp = lambda x, k: np.convolve(x, np.ones(k) / k, "same")
    noise = lambda d: rng.normal(size=int(d * rate))

    def tone(f, d, dec=5.0, h=(1, .35, .15)):
        t = T(d)
        return sum(a * np.sin(2 * np.pi * f * (k + 1) * t) for k, a in enumerate(h)) * np.exp(-t * dec) * np.minimum(1, t / .004)
    if mood != "none":
        calm = mood == "calm"
        beat = .5 if not calm else .66
        t = T(.32)
        kick = np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11)
        x = noise(.06)
        hat = (x - lp(x, 6)) * np.exp(-T(.06) * 70)
        x = noise(.2)
        clap = (lp(x, 3) - lp(x, 14)) * np.exp(-T(.2) * 24)
        chords = [(110, (220, 261.63, 329.63)), (87.31, (174.61, 220, 261.63)), (130.81, (261.63, 329.63, 392)), (98, (196, 246.94, 293.66))]
        bar = 4 * beat
        for b in range(int(math.ceil(total / bar))):
            root, c = chords[b % 4]
            at, t = b * bar, T(bar + .1)
            env = np.minimum(1, t / .15) * np.minimum(1, (bar + .1 - t) / .2)
            add(sum(np.sin(2 * np.pi * f * t) + .4 * np.sin(2 * np.pi * f * 1.004 * t) for f in c) * env, at, .05 if calm else .035)
            if not calm and b >= 1:
                for k in range(4):
                    add(kick, at + k * beat, .5), add(hat, at + k * beat + beat / 2, .1)
                for k in range(8):
                    add(tone(root, .24, 9, (1, .5, .25)), at + k * beat / 2, .16 if k % 2 else .1)
                add(clap, at + beat, .35), add(clap, at + 3 * beat, .35)
            if calm or b >= 2:
                for k, j in enumerate([0, 1, 2, 1, 0, 2, 1, 2]):
                    add(tone(c[j] * 2, .5, 6 if calm else 8), at + k * beat / 2, .045)
    # 🤫 Dec 27 (Fik: "the sheeeee, I hear it loud"): the air sound at a new part was 10 dB LOUDER than the music. Now deep (no hiss) and always under it
    t = T(.7)
    x = lp(lp(noise(.7), 40), 40)
    whoosh = (x - lp(x, 400)) * np.sin(np.pi * t / .7) ** 2
    whoosh *= .8 / max(1e-6, np.abs(whoosh).max())
    for p in parts:
        if p["from"] > 0:
            add(whoosh, p["from"] - .35, .1 if mood == "upbeat" else .05)
        rows, d = len(p.get("rows") or []), p["to"] - p["from"]
        if p["type"] in ("list", "checks", "bars"):  # (the same moments as in the page)
            span = max(.8, min(d * .62, 3.2))
            for i in range(rows):
                at = .4 + i * .22 if p["type"] == "bars" else .45 + i * min(.6, span / max(1, rows))
                add(tone(880 * 1.122 ** i, .3, 11), p["from"] + at, .1)
        if p["type"] in ("price", "ring", "count"):
            at = p["from"] + (.95 if p["type"] == "price" else min(d - .3, .3 + min(max(.8, min(d * .62, 3.2)), 2.6)))
            add(tone(1318.5, .9, 5), at, .1), add(tone(1760, .9, 5), at + .12, .08)
    o = o[:n] * np.interp(np.arange(n) / rate, [0, max(.1, total - 1), total], [1, 1, 0]).astype(np.float32)
    o = np.tanh(o * 1.2)
    return (o * {"calm": CALM, "none": 1.0}.get(mood, UP)).astype(np.float32)


def mix(voice, bed, rate=48000):
    """The music goes down while someone speaks; the film ends as loud as other ads (about −16 LUFS, done by ffmpeg; an ad without any voice stays much quieter)."""
    import numpy as np
    k = int(rate * .05)
    loud = np.convolve(np.abs(voice), np.ones(k) / k, "same")
    talk = (loud > .012).astype(np.float32)
    hold = int(rate * .25)
    talk = np.minimum(1, np.convolve(talk, np.ones(hold) / hold, "same") * 2)
    n = min(len(voice), len(bed))
    return voice[:n] + bed[:n] * (.24 - .165 * talk[:n])  # (Dec 27, Fik: "really loud, a little bit lower": was .42 and .12)


_ONE = threading.Lock()


def setup_browser(sh, log):
    """A browser that films the page; once per machine (scenes ask for it at the same time). -> its python"""
    with _ONE:
        return _setup_browser(sh, log)


def _setup_browser(sh, log):
    home = Path("/opt/adfilm")
    py = home / "bin/python"
    if (home / ".ready").exists():
        return py
    log("📦 Installing the ad camera (about 1 minute, once per machine)...")
    if not py.exists():
        sh(["uv", "venv", "-q", "-p", "3.11", str(home)])
    sh(["uv", "pip", "install", "-q", "--python", str(py), "playwright==1.49.1"])
    try:
        sh([str(py), "-m", "playwright", "install", "--with-deps", "chromium"])
    except Exception as e:  # the back-up: Google's own Chrome
        log(f"⚠️ ad camera: {str(e)[-200:]} → Chrome instead")
        deb = home / "chrome.deb"
        sh(["curl", "-fsSL", "-o", str(deb), "https://dl.google.com/linux/direct/google-chrome-stable_current_amd64.deb"])
        sh(["apt-get", "-o", "DPkg::Lock::Timeout=600", "install", "-y", "-qq", str(deb)])
    (home / ".ready").write_text("ok")
    return py


def shoot(job):
    """One process: the pictures first … last of one shape -> a small mp4. job["stills"] = [[seconds, file]] makes thumbnails instead."""
    from playwright.sync_api import sync_playwright
    w, h = SIZE[job["shape"]]
    chrome = os.environ.get("AD_CHROME") or ("/usr/bin/google-chrome" if os.path.exists("/usr/bin/google-chrome") else None)
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": chrome} if chrome else {}), args=["--no-sandbox", "--allow-file-access-from-files", "--force-color-profile=srgb"])
        g = b.new_page(viewport={"width": w, "height": h})
        wrong = []
        g.on("pageerror", lambda e: wrong.append(str(e)))
        g.goto("file://" + job["page"])
        spec = json.loads(Path(job["spec"]).read_text())
        if any(q.get("type") == "map" for q in spec["parts"]):
            g.evaluate("w => { window.WORLD = JSON.parse(w) }", __import__("world_map").WORLD)
        g.evaluate("([a, s]) => setup(a, s)", [spec, job["shape"]])
        if job.get("stills"):
            for at, f in job["stills"]:
                g.evaluate("t => render(t)", at)
                g.screenshot(path=f, type="jpeg", quality=93)
        else:
            tmp = job["out"] + ".tmp.mp4"
            clear = bool(spec.get("over"))  # a scene's graphic: see-through pictures, put on the film later
            if clear:
                tmp = job["out"] + ".tmp.mov"
            enc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "png", "-i", "-", "-c:v", "qtrle", tmp] if clear else
                                   ["ffmpeg", "-y", "-loglevel", "error", "-f", "image2pipe", "-framerate", str(FPS), "-c:v", "mjpeg", "-i", "-", "-vf", "scale=out_range=tv,format=yuv420p",
                                    "-c:v", "libx264", "-crf", "17", "-preset", "veryfast", "-threads", "2", tmp], stdin=subprocess.PIPE)
            for i in range(job["first"], job["last"]):
                g.evaluate("t => render(t)", i / FPS)
                enc.stdin.write(g.screenshot(omit_background=True) if clear else g.screenshot(type="jpeg", quality=92))
                if i % 30 == 0:
                    print("FRAME", i, flush=True)
            enc.stdin.close()
            if enc.wait():
                raise RuntimeError("the pictures could not be joined")
            os.replace(tmp, job["out"])
        b.close()
        if wrong:
            raise RuntimeError("ad page: " + wrong[0][:300])


def film(py, spec, shape, work, runs=4, say=None):
    """The whole film of one shape without sound. Several browsers at the same time, each its own part."""
    n = round(spec["parts"][-1]["to"] * FPS)
    (work / "ad.html").write_text(__import__("ad_page").PAGE)
    (work / "spec.json").write_text(json.dumps(spec, ensure_ascii=False))
    cuts = [round(n * i / runs) for i in range(runs + 1)]
    jobs = []
    for i in range(runs):
        f = work / f"{shape}_{i}.json"
        f.write_text(json.dumps({"page": str(work / "ad.html"), "spec": str(work / "spec.json"), "shape": shape, "first": cuts[i], "last": cuts[i + 1], "out": str(work / f"{shape}_{i}.mp4")}))
        err = open(work / f"{shape}_{i}.log", "w+")
        jobs.append((subprocess.Popen([str(py), str(HERE / "ad_film.py"), "shoot", str(f)], stdout=err, stderr=err), err))
    t = time.time()
    while any(p.poll() is None for p, _ in jobs):
        if time.time() - t > 1500:
            [p.kill() for p, _ in jobs]
            raise RuntimeError("filming the ad took too long")
        time.sleep(3)
        if say:
            done = 0
            for i, (_, e) in enumerate(jobs):
                last = [x for x in Path(e.name).read_text().splitlines() if x.startswith("FRAME")]
                done += int(last[-1].split()[1]) - cuts[i] + 1 if last else 0
            say(min(99, round(100 * done / max(1, n))))
    for p, e in jobs:
        if p.returncode:
            raise RuntimeError("the ad could not be filmed: " + Path(e.name).read_text()[-600:])
    lst = work / f"{shape}.txt"
    lst.write_text("".join(f"file '{work / f'{shape}_{i}.mp4'}'\n" for i in range(runs) if cuts[i + 1] > cuts[i]))
    out = work / f"{shape}_silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(out)], check=True)
    return out


def scene_graphic(py, part, seconds, look, work, lang):
    """🥇🗺️ Dec 27: one graphic of a film scene made by the page: steps (see-through) or a map (the whole picture) -> a short film without sound."""
    work.mkdir(parents=True, exist_ok=True)
    steps = part["type"] == "steps"
    spec = {"name": "", "color": look.get("color"), "side": look.get("side", "right"), "glass": look.get("glass", 0.4), "lang": lang, "caps": False, "pics": {}, "parts": [{**part, "from": 0, "to": seconds, "say": "", "face": False}], **({"over": True} if steps else {})}
    page, sp = work / "g.html", work / "g_spec.json"
    page.write_text(__import__("ad_page").PAGE)
    sp.write_text(json.dumps(spec, ensure_ascii=False))
    out, job = work / ("g.mov" if steps else "g.mp4"), work / "g.json"
    job.write_text(json.dumps({"page": str(page), "spec": str(sp), "shape": "wide", "first": 0, "last": max(1, round(seconds * FPS)), "out": str(out)}))
    r = subprocess.run([str(py), str(HERE / "ad_film.py"), "shoot", str(job)], capture_output=True, text=True, timeout=600)
    if r.returncode:
        raise RuntimeError(r.stderr[-400:])
    return out


def stills(py, spec, shape, moments, work):
    f, out = work / f"stills_{shape}.json", [work / f"thumb_{i + 1}.jpg" for i in range(len(moments))]
    f.write_text(json.dumps({"page": str(work / "ad.html"), "spec": str(work / "spec.json"), "shape": shape, "stills": [[t, str(o)] for t, o in zip(moments, out)]}))
    r = subprocess.run([str(py), str(HERE / "ad_film.py"), "shoot", str(f)], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-400:])
    return out


def with_sound(silent, sound, out, loud=-16):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(sound), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", f"loudnorm=I={loud}:TP=-1.5:LRA=9,aresample=48000",
                    "-ac", "2", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "sync":
        page = (HERE.parent.parent / "public/ad/film.html").read_text()
        (HERE / "ad_page.py").write_text('"""📣 The moving ad page (the SAME file as public/ad/film.html: the customer\'s live preview = what the machine films). '
                                         'Change film.html, then run:  python3 studio-server/worker/ad_film.py sync"""\nPAGE = r\'\'\'' + page + "'''\n")
    else:
        shoot(json.loads(Path(sys.argv[2]).read_text()))
