"""🛠️ HehuLab — 3D scenes by Blender (Dec 28, Fik: "that's the look I want"). Owner test: the Gallabat convoy, 5 seconds, Full HD.
Blender is the free Python package `bpy` (own Python 3.13 in its own folder, so nothing of the video programs changes). The scene is code: scene3d_gallabat.py."""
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


def film(job, work, sh, log, say, scene="scene3d_gallabat.py"):
    """→ (video path, report). say(percent, message)."""
    say(4, "Installing Blender")
    t0 = time.time()
    py = setup(sh, log)
    installed, n = time.time() - t0, int(job.get("frames") or 120)
    out = work / "frames"
    env = {**os.environ, "GPU": "1", "OUT": str(out), "SPP": str(job.get("samples") or 96), "LIMIT_MIN": str(job.get("limit_min") or 45)}
    say(10, "Building the scene")
    t1, times, device, tail = time.time(), [], "", []
    p = subprocess.Popen([str(py), "-u", str(HERE / scene), "x", str(n)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=str(work))
    samples = 0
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
                say(12 + round(80 * (n - left) / n), f"Picture {n - left} of {n} · {each:.0f} s each · about {max(1, round(each * left / 60))} min left")
        elif line.startswith("DEVICE"):
            device = line[7:]
            log("🛠️ " + line)
        elif line and "Deprecation" not in line and not re.match(r"[\d:.]+\s+render", line):
            tail = (tail + [line])[-15:]
    if p.wait() != 0 or len(list(out.glob("[0-9]*.png"))) < n:
        raise RuntimeError("Blender stopped: " + " | ".join(tail)[-900:])
    drawing = time.time() - t1
    say(94, "Joining the pictures")
    final = work / "gallabat_3d.mp4"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", str(out / "%04d.png"),
        "-loop", "1", "-framerate", "24", "-i", str(HERE / "scene3d_mark.png"), "-loop", "1", "-framerate", "24", "-i", str(HERE / "scene3d_title.png"),
        "-filter_complex", "[0:v]eq=contrast=1.10:saturation=1.12:brightness=0.015[v];[2:v]format=rgba,fade=t=in:st=2.6:d=0.5:alpha=1[t];[v][1:v]overlay=shortest=1[a];[a][t]overlay=shortest=1,"
        f"tpad=stop_mode=clone:stop_duration={job.get('hold', 1)},format=yuv420p[o]",
        "-map", "[o]", "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-movflags", "+faststart", str(final)])
    return final, {"seconds": round(n / 24, 1), "frames": n, "device": device, "samples": samples, "install_s": round(installed), "drawing_s": round(drawing),
                   "frame_s": round(sum(times) / max(1, len(times)), 1), "slowest_s": max(times or [0])}
