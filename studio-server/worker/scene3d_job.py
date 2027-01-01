"""🛠️ HehuLab — 3D scenes by Blender (Dec 28, Fik: "that's the look I want"). Used for the 3D scenes in customers' films (worker.shot3d) and the owner's test (deploy/scene3d_test.sh).
Blender is the free Python package `bpy` (own Python 3.13 in its own folder, so nothing of the video programs changes). The scene is code: scene3d_scene.py."""
import json
import os
import re
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).parent
HOME = Path("/opt/blender3d")
LIBS = "libx11-6 libxrender1 libxi6 libxxf86vm1 libxfixes3 libxkbcommon0 libsm6 libice6 libgl1 libegl1 libgomp1".split()


def setup(sh, log):
    py = HOME / "bin/python"
    if (HOME / "ready").exists():
        return py
    t = time.time()
    sh(["apt-get", "-o", "DPkg::Lock::Timeout=600", "install", "-y", "-qq", *LIBS])
    sh(["uv", "venv", "--python", "3.13", "--clear", str(HOME)])
    sh(["uv", "pip", "install", "--python", str(py), "bpy==5.3.1"])
    sh([str(py), "-c", "import bpy"])
    (HOME / "ready").write_text("ok")
    log(f"🛠️ Blender installed in {time.time() - t:.0f} s")
    return py


# 🔎 Dec 28 (order 1228-180854-0e62e9 died where the graphics card is opened: "basic_string null"): one tiny picture first, each way in its own program
PROBE = """import bpy, sys
kind = sys.argv[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene; S.render.engine = "CYCLES"
pr = bpy.context.preferences.addons["cycles"].preferences
print("STEP type", flush=True); pr.compute_device_type = kind
print("STEP devices", flush=True); pr.refresh_devices(); hit = [d for d in pr.devices if d.type == kind]
print("STEP found", [d.name for d in pr.devices], flush=True)
if not hit: raise SystemExit("no " + kind + " card")
for d in pr.devices: d.use = d.type == kind
S.cycles.device = "GPU"  # (the scene tries the grain cleaners itself)
S.cycles.use_denoising = False; S.cycles.denoiser = "OPENIMAGEDENOISE"
bpy.ops.mesh.primitive_monkey_add(); c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); c.location = (0, 0, 6); S.collection.objects.link(c); S.camera = c
S.cycles.samples = 4; S.render.resolution_x = S.render.resolution_y = 128; S.render.filepath = sys.argv[2]
print("STEP picture", flush=True); bpy.ops.render.render(write_still=True); print("PROBE_OK", hit[0].name, flush=True)
"""


def surroundings():
    """The worker is started by the machine itself, so there is no user name and no home: programs that open the graphics card may need them."""
    e = dict(os.environ)
    for k, v in (("HOME", "/root"), ("USER", "root"), ("LOGNAME", "root"), ("XDG_CACHE_HOME", str(HOME / "cache")), ("XDG_RUNTIME_DIR", str(HOME / "run")), ("OPTIX_CACHE_PATH", str(HOME / "optix"))):
        e[k] = e.get(k) or v
    for k in ("XDG_CACHE_HOME", "XDG_RUNTIME_DIR", "OPTIX_CACHE_PATH"):
        try:
            Path(e[k]).mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
    return e


def way_in(py, work, env, log):
    """Which way to the graphics card works here? OPTIX is the fastest, CUDA the back-up."""
    why = []
    for kind in ("OPTIX", "CUDA"):
        try:
            r = subprocess.run([str(py), "-u", "-X", "faulthandler", "-c", PROBE, kind, str(work / f"probe_{kind}.png")], capture_output=True, text=True, env=env, cwd=str(work), timeout=600)
            text = r.stdout + r.stderr
        except subprocess.TimeoutExpired:
            text = "no answer in 10 minutes"
        if "PROBE_OK" in text:
            log(f"🛠️ {kind} works")
            return kind, why
        lines = [x.strip() for x in text.splitlines() if x.strip() and "Deprecat" not in x]
        why.append(f"{kind}: " + " | ".join(lines[-9:])[-450:])
        log("🛠️ " + why[-1])
    raise RuntimeError("The graphics card does not open. " + " ## ".join(why))


def film(job, work, sh, log, say, scene="scene3d_scene.py"):
    """→ (video path, report). say(percent, message)."""
    if (job.get("shot") or {}).get("id") == "map":
        scene = "scene3d_map.py"
    elif (job.get("shot") or {}).get("id") == "model":  # 🏙️
        scene = "scene3d_city.py"
    elif (job.get("shot") or {}).get("id") in ("cars", "plane", "ship", "train", "village", "heli", "tank", "march"):  # 🚗✈️🚢 Dec 29 · 🚂🛖🚁 Dec 31 (scene3d_land.py)
        scene = "scene3d_world.py"
    say(4, "Installing Blender")
    t0 = time.time()
    py = setup(sh, log)
    installed, n = time.time() - t0, int(job.get("frames") or 120)
    out = work / "frames"
    say(8, "Testing the graphics card")
    env = surroundings()
    kind, why = way_in(py, work, env, log)
    env = {**env, "KINDS": kind, "GPU": "1", "OUT": str(out), "SHOT": json.dumps(job.get("shot") or {}), "SPP": str(job.get("samples") or 96), "LIMIT_MIN": str(job.get("limit_min") or 45)}
    say(10, "Building the scene")
    t1, times, device, tail = time.time(), [], "", []
    samples, notes = 0, []
    for way in ((kind, "CUDA") if kind == "OPTIX" else (kind,)):
        env["KINDS"], tail = way, []
        p = subprocess.Popen([str(py), "-u", str(HERE / scene), "x", str(n)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=str(work))
        for line in p.stdout:
            line = line.strip()
            if time.time() - t1 > 80 * 60:  # 🛑 never an endless bill
                p.kill()
                raise RuntimeError(f"too slow: {len(times)} of {n} pictures in 80 minutes on {device}")
            m = re.match(r"FRAME (\d+) ([\d.]+) (\d+) (\d+)$", line)
            if m:
                times.append(float(m[2]))
                samples, left = int(m[4]), int(m[3])
                each = sorted(times[-8:])[len(times[-8:]) // 2]
                if len(times) % 5 == 1:
                    try:
                        say(12 + round(80 * (n - left) / n), f"Picture {n - left} of {n} · {each:.0f} s each · about {max(1, round(each * left / 60))} min left")
                    except Exception:  # (this machine is needed elsewhere: Blender must not go on alone)
                        p.kill()
                        raise
            elif line.startswith("CLEANER"):
                notes.append(line)
                log("🛠️ " + line)
            elif line.startswith("DEVICE"):
                device = line[7:]
                log("🛠️ " + line)
            elif line and "Deprecation" not in line and not re.match(r"[\d:.]+\s+render", line):
                tail = (tail + [line])[-15:]
        if p.wait() != 0 or len(list(out.glob("[0-9]*.png"))) < n:
            if way == "OPTIX":  # ♻️ the back-up way goes on with the pictures that are ready
                notes.append("OPTIX stopped: " + " | ".join(tail)[-300:])
                log("🛠️ " + notes[-1])
                continue
            raise RuntimeError("Blender stopped: " + " | ".join(tail)[-900:] + (" ## " + " ; ".join(notes) if notes else ""))
        break
    drawing = time.time() - t1
    say(94, "Joining the pictures")
    rep = {"seconds": round(n / 24, 1), "frames": n, "device": device, "samples": samples, "install_s": round(installed), "drawing_s": round(drawing),
           "frame_s": round(sum(times) / max(1, len(times)), 1), "slowest_s": max(times or [0]), "way": way, "cleaner": notes, **({"first_try": why} if why else {})}
    if job.get("plain"):  # a scene inside a customer's film: its words and marks are written later
        film_ = work / "shot.mp4"
        sh(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", str(out / "%04d.png"), "-vf", "eq=contrast=1.10:saturation=1.12:brightness=0.015,format=yuv420p",
            "-c:v", "libx264", "-crf", "15", "-preset", "medium", "-movflags", "+faststart", str(film_)])
        return film_, rep
    final = work / "gallabat_3d.mp4"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", str(out / "%04d.png"),
        "-loop", "1", "-framerate", "24", "-i", str(HERE / "scene3d_mark.png"), "-loop", "1", "-framerate", "24", "-i", str(HERE / "scene3d_title.png"),
        "-filter_complex", "[0:v]eq=contrast=1.10:saturation=1.12:brightness=0.015[v];[2:v]format=rgba,fade=t=in:st=2.6:d=0.5:alpha=1[t];[v][1:v]overlay=shortest=1[a];[a][t]overlay=shortest=1,"
        f"tpad=stop_mode=clone:stop_duration={job.get('hold', 1)},format=yuv420p[o]",
        "-map", "[o]", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-movflags", "+faststart", str(final)])
    return final, rep
