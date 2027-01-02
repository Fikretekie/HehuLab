"""HehuLab Studio GPU worker: takes jobs from S3, makes voices and videos, switches itself off when idle.

Started by boot.sh on the GPU machine:  python3 worker.py <bucket> <prefix>
  - voice job  -> one MP3 in our AI voice (voice_job.py, Chatterbox environment /opt/tts)
  - video job  -> per scene: our AI voice + an LTX-2.5 clip (or the picture with a slow zoom),
                  then one MP4 with logo and subtitles (ffmpeg)
The two AI programs run in their own environments (different PyTorch versions), so they are separate processes.
Nothing here knows about prices or keys: the API checked those before the job reached the queue.
"""
import concurrent.futures
import contextlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import textwrap
import threading
import time
from pathlib import Path

import boto3

sys.path.insert(0, str(Path(__file__).resolve().parent))
import share  # 👥 Dec 25: the GPU machines help each other
import gfx_motion  # 📈 Dec 25: the moving graphics

HERE = Path(__file__).resolve().parent
IDLE_MINUTES = float(os.environ.get("IDLE_MINUTES", "3"))  # 💰 Dec 26 (was 10: we paid for waiting)
W, H, FPS = 1920, 1080, 30             # finished video — 📺 Dec 18 (Fik: "pictures not super clear"): Full HD, was 1280x720
S = H / 720                             # size factor for things measured on the old 720 screen
LW, LH = 1344, 768                     # LTX clip size (divisible by 64), scaled to W x H at the end
MAX_CLIP_SECONDS = 10                  # one AI clip; a longer scene holds the last frame
FONT = "Noto Sans Ethiopic"
s3 = boto3.client("s3")
T0 = time.time()


# ⏱️ Dec 19 (Fik: "we need current update added to the process realtime"): every log line of the job being made also
# goes to its status.json as `live` (the last 6 lines, at most every 8 seconds; warnings at once), so the progress
# card on the website shows what this machine is doing RIGHT NOW.
LIVE = {"jobs": None, "jid": None, "lines": [], "at": 0.0}
WORKER_ID = os.environ.get("WORKER_ID") or __import__("socket").gethostname()
OREGON = os.environ.get("HEHU_PLACE") == "oregon"  # 🏔️ Dec 26: a cheap Spot machine that AWS may take back (2 minutes warning)
RATE = float(os.environ.get("HEHU_RATE") or 1.17)  # $ an hour of this Oregon machine
HOLD = threading.RLock()  # one change of a video's status at a time; the 2-minute warning keeps it for good


def live_for(jobs, jid):
    LIVE.update(jobs=jobs, jid=jid, lines=[], at=0.0)


def log(msg):
    print(time.strftime("%H:%M:%S"), f"[{(time.time() - T0) / 60:5.1f} min]", msg, flush=True)
    if not LIVE["jid"]:
        return
    LIVE["lines"] = (LIVE["lines"] + [{"t": int(time.time()), "m": str(msg)[:220]}])[-6:]
    urgent = str(msg).startswith("⚠️")
    if urgent or time.time() - LIVE["at"] > 8:
        LIVE["at"] = time.time()
        try:
            LIVE["jobs"].status(LIVE["jid"], live=LIVE["lines"], live_at=int(time.time()),
                                **({"warnings": (LIVE["jobs"].get(f"{LIVE['jobs'].p}jobs/{LIVE['jid']}/status.json", {}) or {})
                                    .get("warnings", [])[-4:] + [str(msg)[:220]]} if urgent else {}))
        except Exception:
            pass  # the live card is a nice-to-have: never stop a video for it


def sh(cmd, **kw):
    """Run a command; on failure keep the last lines of its output for the log."""
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        killed = f"❗ stopped by the machine (signal {-r.returncode}{', most likely not enough memory' if r.returncode == -9 else ''})\n" if r.returncode < 0 else ""
        raise RuntimeError(f"{cmd[0]} failed: {killed}{why_failed(r.stdout + r.stderr)}")
    return r.stdout


HARMLESS = re.compile(r"(Future|Deprecation|User|Runtime)Warning|amp\.autocast|^\s*warnings\.warn|destroy_process_group\(\) was not called")


def why_failed(text):
    """🔍 Dec 20: the REAL reason first (the last line that says error), then the end of the output — the plain tail
    was often a harmless warning ("modules in FluxTransformer2DModel should be kept in float32") that hid the error."""
    lines = [l for l in str(text).splitlines() if l.strip() and not HARMLESS.search(l)]  # 🐞 Jan 1: a page of harmless warnings hid it again
    bad = [l for l in lines if re.search(r"error|exception|failed|unsatisfiable|no solution|out of memory|denied", l, re.I)
           and "warn" not in l.lower()]
    tail = "\n".join(lines[-12:])[-1200:]
    return (("❗ " + bad[-1].strip()[:400] + "\n") if bad else "") + tail


# ---------- S3 job helpers ----------
class Jobs:
    def __init__(self, bucket, prefix):
        self.b, self.p = bucket, prefix

    def get(self, key, default=None):
        try:
            return json.loads(s3.get_object(Bucket=self.b, Key=key)["Body"].read())
        except s3.exceptions.NoSuchKey:
            return default

    def put(self, key, obj):
        s3.put_object(Bucket=self.b, Key=key, Body=json.dumps(obj, ensure_ascii=False).encode(), ContentType="application/json")

    def status(self, jid, **kw):
        with HOLD:
            return self._status(jid, **kw)

    def _status(self, jid, **kw):
        key = f"{self.p}jobs/{jid}/status.json"
        st = self.get(key, {"id": jid})
        if kw.get("message") and LIVE.get("jid") == jid and "live" not in kw:  # ⏱️ each step also shows as a live line
            LIVE["lines"] = (LIVE["lines"] + [{"t": int(time.time()), "m": "▶️ " + str(kw["message"])[:200]}])[-6:]
            LIVE["at"] = time.time()
            kw = {**kw, "live": LIVE["lines"], "live_at": int(time.time())}
        st.update(kw)
        self.put(key, st)
        return st

    def claim(self, lines=("queue_fast/", "queue/")):
        """The oldest waiting job (job ids start with the time), or None.
        👥 Dec 19 (several GPU machines): a job is taken with an S3 write that only ONE machine can win
        (IfNoneMatch="*" on jobs/<id>/claim/<time the job was queued>, so 🔁 Try again gets a new claim), so two machines never make the same video."""
        found = []
        for line in lines:  # 🚀 Fast videos first (🐢 "queue_slow/" is asked for separately, when nothing else is to do)
            r = s3.list_objects_v2(Bucket=self.b, Prefix=f"{self.p}{line}")
            found += sorted(r.get("Contents", []), key=lambda x: x["Key"])
        for o in found:
            jid = o["Key"].rsplit("/", 1)[-1]
            st = self.get(f"{self.p}jobs/{jid}/status.json", {})
            if st.get("status") != "queued":
                s3.delete_object(Bucket=self.b, Key=o["Key"])
                continue
            try:
                s3.put_object(Bucket=self.b, Key=f"{self.p}jobs/{jid}/claim/{int(o['LastModified'].timestamp())}",
                              Body=json.dumps({"by": WORKER_ID, "at": time.time()}).encode(), IfNoneMatch="*")
            except Exception as e:
                if "PreconditionFailed" in str(e) or "412" in str(e) or "ConditionalRequestConflict" in str(e):
                    continue  # another machine took it first
                if "IfNoneMatch" not in str(e):  # (an old boto3 without conditional writes: the old way)
                    raise
            s3.delete_object(Bucket=self.b, Key=o["Key"])
            return jid
        return None


# ---------- one-time setup on the machine (only when a job needs it) ----------
def gpu_driver():
    try:
        return int(sh(["nvidia-smi", "--query-gpu=driver_version", "--format=csv,noheader"]).split(".")[0])
    except Exception:
        return 0


def setup_tts():
    py = Path("/opt/tts/bin/python")
    if py.exists() and (Path("/opt/tts") / ".ready").exists():
        return py
    log("📦 Installing the voice program (about 5 minutes)...")
    if not py.exists():
        sh(["uv", "venv", "-p", "3.10", "/opt/tts"])
    # setuptools<80: the AI-audio watermark (resemble-perth) still imports pkg_resources; a fresh uv venv has none,
    # and then the watermarker is silently None and the voice crashes ("'NoneType' object is not callable").
    sh(["uv", "pip", "install", "--python", str(py), "chatterbox-tts==0.1.7", "setuptools<80", "boto3", "soundfile",
        "pyloudnorm", "librosa"])
    sh([str(py), "-c", "import perth; assert perth.PerthImplicitWatermarker is not None, 'AI-audio watermark missing'"])
    (Path("/opt/tts") / ".ready").write_text("ok")
    log("   ✅ voice program ready (with the AI-audio watermark)")
    return py


LTX = Path("/opt/ltx/LTX-2")
M = "models/ltx-2.5"
LTX_FILES = {
    "transformer": f"{M}/diffusion_models/ltx-2.5-22b-distilled-transformer-bf16.safetensors",
    "text": f"{M}/text_encoders/gemma4-12b-with-proj-ltx-2.5-bf16.safetensors",
    "vvae": f"{M}/vae/ltx-2.5-video-vae-bf16.safetensors",
    "avae": f"{M}/vae/ltx-2.5-audio-vae-bf16.safetensors",
    "up": f"{M}/latent_upscale_models/ltx-2.5-latent-spatial-upscaler-x2-bf16-1.0.safetensors",
}


def setup_ltx():
    if (LTX / ".ready").exists():
        return
    if gpu_driver() < 580:
        raise RuntimeError("the GPU driver is too old for AI video (needs 580+)")
    log("📦 Installing AI video (LTX-2.5), about 10 minutes the first time...")
    LTX.parent.mkdir(parents=True, exist_ok=True)
    if not LTX.exists():
        sh(["git", "clone", "-q", "https://github.com/Lightricks/LTX-2.git", str(LTX)])
        # 📌 Dec 19: use the LTX version that worked for us (Dec 17) — a newer one on GitHub needs `natten`, which has no
        # install for our machine ("ltx-core[natten]'s requirements are unsatisfiable")
        try:
            good = sh(["git", "rev-list", "-n", "1", "--before=2026-12-16", "HEAD"], cwd=LTX).strip().splitlines()[-1]
            if good:
                sh(["git", "checkout", "-q", good], cwd=LTX)
                log(f"   📌 LTX version {good[:10]}")
        except Exception as e:
            log(f"   ⚠️ LTX pin: {str(e)[-150:]}")
    # 🛠️ Dec 19 (Ebed-Melech stopped: "uv failed: No solution found when resolving dependencies"): install exactly
    # what the LTX lock file says (--frozen, no new resolving); only if that fails, let uv resolve
    last = None
    for cmd in (["uv", "sync", "--frozen", "--extra", "natten"], ["uv", "sync", "--frozen"],
                ["uv", "sync", "--extra", "natten"], ["uv", "sync"]):
        try:
            sh(cmd, cwd=LTX)
            last = None
            break
        except RuntimeError as e:
            last = e
            print(f"   (AI video install) {' '.join(cmd)}: {str(e)[-200:]}", flush=True)  # (only in the machine's log: it frightened — the next way works)
    if last:  # last try: without the optional `natten` speed-up (AI video still works, a bit slower)
        try:
            # 🛠️ Dec 19 (ready-made machine build): even the pinned LTX lists natten's own download site
            # ("Failed to read --find-links URL: https://whl.natten.org/") — take out EVERY natten line (needs,
            # extras, find-links, sources) and the lock file that names it, then let uv resolve without it
            # 🛠️ Dec 20 (Sun & Moon test: "| 38 | torch==2.13.0 …" = a broken pyproject.toml): deleting whole lines
            # broke the TOML (an orphaned list item / bracket). Now: the original files back from git, then natten is
            # taken out properly with a TOML editor (lists, extras, find-links and sources), so the file stays valid.
            sh(["git", "checkout", "--", "."], cwd=LTX)
            strip_natten(LTX)
            (LTX / "uv.lock").unlink(missing_ok=True)
            sh(["uv", "sync"], cwd=LTX, env=dict(os.environ, UV_FIND_LINKS="", UV_NO_CONFIG="1"))
            last = None
            log("   ✓ AI video installed")
        except RuntimeError as e:
            last = e
    if last:
        raise last
    token = sh(["aws", "ssm", "get-parameter", "--name", "/hehulab/hf_token", "--with-decryption",
                "--query", "Parameter.Value", "--output", "text"]).strip()
    env = dict(os.environ, HF_TOKEN=token, HF_HUB_ENABLE_HF_TRANSFER="1")
    files = [f.split(f"{M}/", 1)[1] for f in LTX_FILES.values()]
    sh(["hf", "download", "Lightricks/LTX-2.5", *files, "--local-dir", M], cwd=LTX, env=env)
    (LTX / ".ready").write_text("ok")
    log("   ✅ AI video ready")


def strip_natten(root):
    """Take every mention of `natten` out of the LTX project files, keeping them valid TOML."""
    try:
        import tomlkit
    except ImportError:
        sh([sys.executable, "-m", "pip", "install", "-q", "--break-system-packages", "tomlkit"])
        import tomlkit
    from collections.abc import MutableMapping, MutableSequence

    def bad(v):
        return "natten" in str(v).lower()

    def clean(node):
        if isinstance(node, MutableMapping):
            for k in list(node.keys()):
                if "natten" in str(k).lower():
                    del node[k]
                elif isinstance(node[k], str) and bad(node[k]) and k in ("find-links", "url", "index"):
                    del node[k]
                else:
                    clean(node[k])
        elif isinstance(node, MutableSequence):
            for x in list(node):
                if isinstance(x, str) and bad(x):
                    node.remove(x)
                elif isinstance(x, MutableMapping) and any(bad(v) for v in x.values()):
                    node.remove(x)
                else:
                    clean(x)
    for f in list(Path(root).rglob("pyproject.toml")) + list(Path(root).rglob("uv.toml")):
        if ".venv" in f.parts:
            continue
        txt = f.read_text().replace("ltx-core[natten]", "ltx-core").replace("[natten]", "")
        doc = tomlkit.parse(txt)
        clean(doc)
        out = tomlkit.dumps(doc)
        tomlkit.parse(out)  # still valid
        f.write_text(out)


LTX_BASE = ["--transformer-path", LTX_FILES["transformer"], "--text-encoder-path", LTX_FILES["text"],
            "--video-vae-path", LTX_FILES["vvae"], "--audio-vae-path", LTX_FILES["avae"],
            "--spatial-upsampler-path", LTX_FILES["up"], "--quantization", "fp8-cast", "--seed", "42",
            # 🧠 Dec 12: every clip ran out of GPU memory on the L40S (44 GB): "CUDA out of memory ... 40 MiB free".
            # --offload cpu keeps the 22B model in the machine's RAM and streams it to the GPU layer by layer
            # (LTX docs: ~36 GB RAM + ~5 GB VRAM), leaving the GPU for the video itself. A bit slower, but it fits.
            # 💰 Dec 26: another team makes a clip in ~66 s on the same GPU with the whole model on it (ours took ~4 minutes, streaming it).
            # So "none" is tried first; a clip that runs out of GPU memory is made again at once the old way (ltx_batch.py) — nothing is lost.
            "--offload", os.environ.get("LTX_OFFLOAD", "none")]
LTX_ENV = {"PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}  # LTX docs: less wasted GPU memory with fp8


# ---------- the two AI programs (replaceable in tests) ----------
def voice_readers(n):
    """⏱️ Dec 25 (Fik's 17-minute film: the voice alone took 36 of 83 minutes, one sentence after the other): how many voice
    programs read at the same time — by the free GPU memory (about 9 GB each), the processors and the number of scenes."""
    try:
        free = int(subprocess.run(["nvidia-smi", "--query-gpu=memory.free", "--format=csv,noheader,nounits"], capture_output=True, text=True,
                                  timeout=20).stdout.split()[0]) / 1024
    except Exception:
        return 1
    return max(1, min(4, int(free // 10), (os.cpu_count() or 2) // 2, n // 4))


MUCH_3D = 45  # minutes of 3D drawing in one film (SHOTS_ALONE_MIN on the server): from here on Virginia helps an Oregon film
NOW = {"film": None, "machines": None, "early": None}  # 👥 the film whose parts other machines may take (set by do_video)


def talk_to(cmd, prefix, answer, on_line, env=None, cwd=None, on_start=None):
    """Run one AI program and answer its questions ("ITEM_ASK <file>" → yes / no / stop). → (exit code, its last lines)"""
    p = subprocess.Popen(cmd, env=env, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    if on_start:
        on_start(p)
    said = []
    for ln in p.stdout:
        ln = ln.rstrip("\n")
        if ln.startswith(prefix + "_ASK "):
            try:
                a = answer(ln.split(" ", 1)[1])
            except Exception as e:
                print("ask:", str(e)[:200], flush=True)
                a = "no"
            try:
                p.stdin.write(a + "\n")
                p.stdin.flush()
            except OSError:
                pass
            continue
        said.append(ln)
        if ln.startswith((prefix + "_DONE ", prefix + "_FAIL ")):
            on_line(ln)
    return p.wait(), "\n".join(said)


def read_together(py, items, work, env, readers, take=None, on_done=None, others=None, whole=None):
    """🎙️ `readers` voice programs work through ONE list: each asks before every part, so nobody waits for a slow one.
    take(id) → "yes" / "no" / "stop" (👥 other machines share the list too). → the ITEM_DONE / ITEM_FAIL lines of this machine."""
    lines, guard, mine = [], threading.Lock(), set()
    pid = lambda out: Path(out).stem
    items = sorted(items, key=lambda x: -len(x.get("text") or "")) if readers > 1 else items
    whole = whole or len(items)

    def answer(out):
        with guard:
            if pid(out) in mine:
                return "no"
            a = take(pid(out)) if take else "yes"
            if a == "yes":
                mine.add(pid(out))
            return a

    def on_line(ln):
        with guard:
            lines.append(ln)
            n = len(lines) + (others() if others and len(lines) % 5 == 0 else 0)
            if len(lines) % 5 == 0 or n >= whole:
                log(f"🎙️ {min(n, whole)} of {whole} voice parts read")
        if on_done:
            on_done(ln)

    def read(k, group, ask=True):
        f = work / f"voice_items_{k}.json"
        f.write_text(json.dumps(group, ensure_ascii=False))
        return talk_to([str(py), str(HERE / "voice_job.py"), str(f)], "ITEM", answer, on_line, env={**env, "HEHU_ASK": "1" if ask else "0"})

    if readers > 1:
        log(f"🎙️ {readers} voices read at the same time")
    with concurrent.futures.ThreadPoolExecutor(max(1, readers)) as pool:
        ends = list(pool.map(lambda k: read(k, items), range(max(1, readers))))
    seen = {ln.split(" ", 2)[1] for ln in lines}
    left = [it for it in items if str(it["out"]) not in seen and (pid(it["out"]) in mine or not take)]
    if left:
        if readers <= 1 and not take:
            raise RuntimeError(f"voice failed: {why_failed(ends[0][1])}")
        log(f"   🔁 {len(left)} voice part(s) again, one after the other")
        code, tail = read("again", left, ask=False)
        if code and not {str(it["out"]) for it in left} <= {ln.split(" ", 2)[1] for ln in lines}:
            raise RuntimeError(f"voice failed: {why_failed(tail)}")
    if take and not lines and any(c for c, _ in ends):  # the voice program itself does not start on this machine
        raise RuntimeError(f"voice failed: {why_failed(ends[0][1])}")
    return "\n".join(lines)


def voice_env(lang=None):
    env = dict(os.environ, BUCKET=BUCKET)
    cfg = Jobs(BUCKET, "studio/").get("studio/config/base.json", {}) or {}
    base = (cfg.get("by_lang") or {}).get(lang) or cfg.get("base")  # 🇪🇷 Dec 26: Tigrinya can have its own brain; the other languages keep theirs
    if base:  # 🧠 the language model the owner approved (Owner page / studio_base.sh); default: the Dec 4 one
        env["BASE"] = base
    return env


def shared_voice(film, py, items, work, env, on_done=None):
    """🎙️👥 The voice parts of a film, read by this machine and its helpers."""
    by = {Path(it["out"]).stem: it for it in items}
    film.post("voice", [{**it, "id": k} for k, it in by.items()])
    out = read_together(py, items, work, env, voice_readers(len(items)), take=lambda k: "yes" if film.take("voice", k) else "no",
                        on_done=on_done, others=lambda: len(film.finished("voice")))
    lines = [ln for ln in out.splitlines()]
    seen = {Path(ln.split(" ", 2)[1]).stem for ln in lines}

    def fetch(k, note):
        film.get_file("voice", k, by[k]["out"])
        lines.append(f"ITEM_DONE {by[k]['out']} {note['sec']} {note['pct']}")
        if on_done:
            on_done(lines[-1])
    got = len(lines)
    left = film.collect("voice", set(by) - seen, fetch)
    if len(lines) > got:
        log(f"👥 {len(lines) - got} voice part(s) were read by other GPU machines")
    if left:
        lines += read_together(py, [by[k] for k in sorted(left)], work, env, 1, on_done=on_done).splitlines()
    return "\n".join(lines)


def run_voice(items, work, on_done=None):
    """items: [{"text", "voice", "out"}] -> {out: seconds}. One process loads the voice model once."""
    if not items:
        return {}
    py = setup_tts()
    env = voice_env((items[0].get("lang") or "ti"))
    if NOW["film"] and len(items) > 3:
        out = shared_voice(NOW["film"], py, items, work, env, on_done)
    else:
        out = read_together(py, items, work, env, voice_readers(len(items)), on_done=on_done)
    done = {}
    for line in out.splitlines():
        if line.startswith("ITEM_DONE "):
            _, path, sec, pct = line.split(" ", 3)
            done[path] = float(sec)
            try:  # 🗣️ Dec 20: say it when the voice may still have skipped words (the listening AI's score)
                if 0 < float(pct) < 75:
                    log(f"   ⚠️ voice check {pct}% for {Path(path).stem} — some words may be missing; listen to it")
            except ValueError:
                pass
        elif line.startswith("ITEM_FAIL "):
            log("   ⚠️ " + line[:200])
            VOICE_ERROR[0] = line[:300]
    return done


VOICE_ERROR = [""]
LTX_ERROR = [""]  # 👑 why AI video was skipped (shown to the owner)


STILL_CLIP = 1.2  # 🎥 mean pixel change per frame (0–255, small gray copy): below this a clip looks like a still picture
STRONG_MOVE = ("STRONG, CLEARLY VISIBLE MOTION of the main subject from the first to the last frame (walking, riding, driving, "
               "smoke and dust moving, flags and cloth blowing); not a still picture. ")


def clip_motion(path):
    """🎥 How much an AI clip really moves: the average change between frames of a tiny gray copy (0 = frozen)."""
    try:
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(path), "-vf", "scale=64:36,format=gray,fps=8",
                              "-f", "rawvideo", "-"], capture_output=True, timeout=60).stdout
        n = len(raw) // (64 * 36)
        if n < 3:
            return 0.0
        fr = [raw[k * 2304:(k + 1) * 2304] for k in range(n)]
        diffs = [sum(abs(a - b) for a, b in zip(fr[k], fr[k + 1])) / 2304 for k in range(n - 1)]
        return round(sum(diffs) / len(diffs), 2)
    except Exception:
        return 99.0  # can't measure → keep it


CLIP_SILENCE = 25 * 60  # no news from the AI video program for this long = it hangs


def clips_live(cmd, total, take=None, on_done=None, others=None):
    """⏳ Dec 25 (Fik saw 30 silent minutes): every finished AI clip is said at once ("AI clip 2 of 5 is ready"), and a program that
    hangs is stopped: the clips made so far are kept, the other scenes get camera moves. take(id) → "yes" / "no" / "stop"."""
    n, last, hung = [0], [time.time()], []

    def started(p):
        def watch():
            while p.poll() is None:
                if time.time() - last[0] > CLIP_SILENCE:
                    hung.append(1)
                    p.kill()
                    return
                time.sleep(min(5, CLIP_SILENCE / 4))
        threading.Thread(target=watch, daemon=True).start()

    def answer(out):
        last[0] = time.time()
        return take(Path(out).stem) if take else "yes"

    def on_line(ln):
        n[0], last[0] = n[0] + 1, time.time()
        k = min(total, n[0] + (others() if others else 0))
        log(f"🎥 AI clip {k} of {total} is ready" if ln.startswith("CLIP_DONE") else f"🎥 AI clip {k} of {total} did not work — a camera move instead")
        if on_done:
            on_done(ln)

    log(f"🎥 The first of {total} AI clip(s) is being made")
    code, said = talk_to(cmd, "CLIP", answer, on_line, env=dict(os.environ, **LTX_ENV), cwd=LTX, on_start=started)
    if hung:
        log(f"⚠️ The AI video program stopped answering — {n[0]} of {total} clips are kept, the other scenes use camera moves")
    elif code and not n[0]:
        raise RuntimeError(f"ltx failed: {why_failed(said)}")
    return said


def ltx_args(c):
    frames = 8 * max(1, round(c["seconds"] * 24 / 8)) + 1
    args = ["--prompt", c["prompt"], "--height", str(LH), "--width", str(LW), "--num-frames", str(frames), "--output-path", c["out"]]
    return args + (["--image", c["image"], "0", "1.0"] if c.get("image") else [])


def make_clips(clips, work, take=None, on_done=None, others=None, total=None):
    """The AI video program on THIS machine (model loaded once). → the outs it made"""
    f = work / f"clips_{time.time_ns()}.json"
    f.write_text(json.dumps({"base": LTX_BASE, "ask": bool(take), "clips": [{"args": ltx_args(c), "out": c["out"]} for c in clips]}, ensure_ascii=False))
    shutil.copy(HERE / "ltx_batch.py", LTX / "ltx_batch.py")
    out = clips_live(["uv", "run", "--no-sync", "python", "ltx_batch.py", str(f)], total or len(clips), take, on_done, others)
    for ln in out.splitlines():  # 🔍 Dec 12: say WHY a clip failed (before, CLIP_FAIL lines were dropped silently)
        if ln.startswith("CLIP_FAIL "):
            log("   ⚠️ AI motion clip failed: " + ln[10:][:400])
        elif ln.startswith(("CLIP_TIME ", "⚠️ the AI video model")):  # 💰 the real minutes of a clip (deploy/time_check.sh reads them)
            log("🎥 " + ln.replace("CLIP_TIME ", "AI clip made in "))
    return {ln.split(" ", 2)[1] for ln in out.splitlines() if ln.startswith("CLIP_DONE ")}


def shared_clips(film, clips, work, can, on_done=None):
    """🎥👥 The AI clips of a film, made by this machine and its helpers. can = this machine can make AI video itself."""
    by = {Path(c["out"]).stem: c for c in clips}
    tasks = []
    for k, c in by.items():
        if c.get("image"):
            s3.upload_file(c["image"], film.m.b, f"{film.root}in/{k}.jpg")
        tasks.append({"id": k, "prompt": c["prompt"], "seconds": c["seconds"], "image": f"{film.root}in/{k}.jpg" if c.get("image") else None})
    film.post("clips", tasks)
    made, tried, bad = set(), set(), None

    def take(k):
        ok = film.take("clips", k)
        if ok:
            tried.add(k)
        return "yes" if ok else "no"
    if can:
        try:
            made = make_clips(clips, work, take, on_done, others=lambda: len(film.finished("clips")))
        except RuntimeError as e:
            bad = e
    else:  # nobody waits for a clip that no machine took
        for k in by:
            if film.take("clips", k):
                tried.add(k)
    mine = len(made)

    def fetch(k, note):
        film.get_file("clips", k, by[k]["out"])
        made.add(by[k]["out"])
        if on_done:
            on_done(f"CLIP_DONE {by[k]['out']}")
    left = film.collect("clips", set(by) - tried, fetch)
    if len(made) > mine:
        log(f"👥 {len(made) - mine} AI clip(s) were made by other GPU machines")
    if bad:
        left |= tried
    if left and can:
        if bad:
            log("   ⚠️ batch video failed to start, using the plain LTX command: " + str(bad)[-300:])
            made |= plain_clips([by[k] for k in sorted(left)])
        else:
            log(f"   🔁 {len(left)} AI clip(s) made here again (their machine stopped)")
            try:
                made |= make_clips([by[k] for k in sorted(left)], work, on_done=on_done)
            except RuntimeError as e:
                log("   ⚠️ " + str(e)[-300:])
    return made


def plain_clips(clips):
    made = set()
    for c in clips:
        try:
            sh(["uv", "run", "--no-sync", "python", "-m", "ltx_pipelines.distilled", *LTX_BASE[:-1], "cpu", *ltx_args(c)], cwd=LTX, env=dict(os.environ, **LTX_ENV))
            made.add(c["out"])
        except RuntimeError as e2:
            log("   ⚠️ clip failed: " + str(e2)[-200:])
    return made


def run_ltx(clips, work, on_done=None):
    """clips: [{"prompt", "image"|None, "seconds", "out"}] -> set of outs made. Model loaded once (ltx_batch.py);
    if that fails to start, each clip runs through the plain LTX command (slower, reloads the model)."""
    if not clips:
        return set()
    can = True
    try:
        setup_ltx()
    except Exception as e:  # 🛟 Dec 19: AI video can't be installed → those scenes get camera moves, the video is still made
        log(f"⚠️ AI video could not be installed — those scenes use camera moves instead: {str(e)[-300:]}")
        LTX_ERROR[0] = str(e)[-300:]
        can = False
    if NOW["film"] and len(clips) > 1:
        return shared_clips(NOW["film"], clips, work, can, on_done)
    if not can:
        return set()
    try:
        return make_clips(clips, work, on_done=on_done)
    except RuntimeError as e:
        log("   ⚠️ batch video failed to start, using the plain LTX command: " + str(e)[-300:])
        return plain_clips(clips)


# ---------- 👥 helping another machine's film ----------
def help_film(machines, root):
    """This machine has nothing of its own to make: help a film. → "worked" | "wait" (it will need help soon) | "" (nobody needs help)"""
    got = share.choose(machines)
    if not got:
        machines.say(helps=None) if machines.now.get("helps") else None
        return ""
    film, door = got
    machines.say(helps=film.jid)
    began, worked = time.time(), False
    guest = bool(door.get("west")) and not machines.west  # 🏔️ a Virginia machine helps an Oregon film with its 3D only (Oregon is cheaper for the rest)
    kinds = list(dict.fromkeys((["shots"] if door.get("shots") else []) + ([] if guest else [door.get("stage")])))  # 🛠️ the longest parts first: the 3D films
    work = root / f"help_{film.jid}"
    work.mkdir(parents=True, exist_ok=True)
    try:
        for kind in kinds:
            if kind not in ("voice", "clips", "shots") or worked:
                continue
            tasks = film.todo(kind)
            free = film.taken(kind)
            tasks = [t for t in (tasks if kind == "shots" else reversed(tasks)) if t["id"] not in free]  # from the end: the main machine works from the front (3D: the scenes of the Short first)
            if tasks:
                log(f"👥 helping {film.jid}: {len(tasks)} { {'voice': 'voice parts', 'clips': 'AI clips', 'shots': '3D films'}[kind]} still free")
                fresh_helpers(Jobs(machines.b, machines.p))
                {"voice": help_voice, "clips": help_clips, "shots": help_shots}[kind](film, tasks, work)
                worked = True
        if not worked and not guest and door.get("clips") and not (LTX / ".ready").exists():
            setup_ltx()  # ⏱️ while the voice is read: get the AI video program ready
            worked = True
    except Exception as e:
        log(f"⚠️ helping {film.jid}: {str(e)[-300:]}")
        time.sleep(10)
    finally:
        shutil.rmtree(work, ignore_errors=True)
        if worked:
            film.cost(time.time() - began)
    return "worked" if worked else "" if guest else "wait"


def helper_take(film, kind, mine):
    def take(k):
        if share.should_leave(film.m, film.jid) or not film.still_open():
            return "stop"
        if film.take(kind, k):
            mine.add(k)
            return "yes"
        return "no"
    return take


def help_voice(film, tasks, work):
    mine, told = set(), set()
    items = [{**t, "out": str(work / f"{t['id']}.mp3")} for t in tasks]
    py, env = setup_tts(), voice_env((tasks[0].get("lang") if tasks else None) or "ti")

    def on_done(ln):
        k = Path(ln.split(" ", 2)[1]).stem
        try:
            if ln.startswith("ITEM_DONE "):
                _, f, sec, pct = ln.split(" ", 3)
                film.done("voice", k, f, ok=True, sec=sec, pct=pct)
            else:
                film.done("voice", k, ok=False, why=ln[-200:])
            told.add(k)
        except Exception as e:  # (told again as "not made" at the end → the main machine makes it)
            log(f"⚠️ could not send {k}: {str(e)[:150]}")
    try:
        read_together(py, items, work, env, voice_readers(len(items)), take=helper_take(film, "voice", mine), on_done=on_done)
    finally:
        for k in mine - told:  # never leave the main machine waiting
            film.done("voice", k, ok=False, why="helper stopped")


def help_clips(film, tasks, work):
    mine, told = set(), set()
    setup_ltx()
    clips = []
    for t in tasks:
        img = None
        if t.get("image"):
            img = str(work / f"{t['id']}.jpg")
            s3.download_file(film.m.b, t["image"], img)
        clips.append({"prompt": t["prompt"], "seconds": t["seconds"], "image": img, "out": str(work / f"{t['id']}.mp4")})

    def on_done(ln):
        f = ln.split(" ", 2)[1]
        k = Path(f).stem
        try:
            if ln.startswith("CLIP_DONE "):
                film.done("clips", k, f, ok=True)
            else:
                film.done("clips", k, ok=False, why=ln[-200:])
            told.add(k)
        except Exception as e:
            log(f"⚠️ could not send {k}: {str(e)[:150]}")
    try:
        make_clips(clips, work, helper_take(film, "clips", mine), on_done)
    finally:
        for k in mine - told:
            film.done("clips", k, ok=False, why="helper stopped")


# ---------- 🎤 the talking AI presenter (LatentSync 1.6 by ByteDance, Apache 2.0) ----------
# Tested on Dec 8 (lipsync_test): her photo + our Tigrinya voice -> her lips follow the voice.
LS_DIR = Path("/opt/LatentSync")


def setup_lipsync():
    py = LS_DIR / ".venv/bin/python"
    if (LS_DIR / ".ready").exists():
        return py
    log("📦 Installing the talking-presenter program (about 5 minutes the first time)...")
    if not LS_DIR.exists():
        sh(["git", "clone", "-q", "--depth", "1", "https://github.com/bytedance/LatentSync.git", str(LS_DIR)])
    req = LS_DIR / "requirements.txt"
    # LatentSync pins mediapipe==0.10.11, which is gone from PyPI for Python 3.10 Linux (Dec 8): use 0.10.15
    req.write_text(re.sub(r"mediapipe==[\d.]+", "mediapipe==0.10.15", req.read_text()))
    if not py.exists():
        sh(["uv", "venv", "-p", "3.10", str(LS_DIR / ".venv")])
    sh(["uv", "pip", "install", "-p", str(py), "-r", str(req)], cwd=LS_DIR)
    env = dict(os.environ, HF_HUB_ENABLE_HF_TRANSFER="1")
    sh(["hf", "download", "ByteDance/LatentSync-1.6", "whisper/tiny.pt", "latentsync_unet.pt", "--local-dir", "checkpoints"],
       cwd=LS_DIR, env=env)
    (LS_DIR / ".ready").write_text("ok")
    log("   ✅ talking-presenter program ready")
    return py


def presenter_frame(photo, out):
    """Her photo on a wide 16:9 frame (a soft blurred copy fills the sides)."""
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(photo), "-filter_complex",
        f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=30:3,eq=brightness=-0.15[bg];"
        f"[0:v]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0", "-q:v", "2", str(out)])


def run_lipsync(items, work):
    """items: [{"frame": jpg, "voice": mp3, "out": mp4}] -> the set of outs made. One that fails is skipped
    (that scene then shows without the presenter); the job still finishes."""
    if not items:
        return set()
    try:
        py = setup_lipsync()
    except Exception as e:
        log(f"⚠️ presenter program could not install: {str(e)[:300]}")
        return set()
    made = set()
    for k, it in enumerate(items):
        try:
            wav = Path(work) / f"lip_{k}.wav"
            sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(it["voice"]), "-ar", "16000", "-ac", "1", str(wav)])
            secs = media_seconds(wav)
            still = Path(work) / f"lip_{k}_in.mp4"
            sh(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(it["frame"]), "-t", f"{secs + 0.3:.2f}", "-r", "25",
                "-vf", f"scale={W}:{H}", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(still)])
            t = time.time()
            sh([str(py), "-m", "scripts.inference", "--unet_config_path", "configs/unet/stage2_512.yaml",
                "--inference_ckpt_path", "checkpoints/latentsync_unet.pt", "--inference_steps", "20", "--guidance_scale", "1.5",
                "--enable_deepcache", "--video_path", str(still), "--audio_path", str(wav), "--video_out_path", str(it["out"])],
               cwd=LS_DIR)
            made.add(str(it["out"]))
            log(f"   👄 presenter {k + 1}/{len(items)}: {secs:.1f} s of talking in {time.time() - t:.0f} s")
        except Exception as e:
            log(f"   ⚠️ presenter {k + 1} failed: {str(e)[-300:]}")
    return made


def setup_img():
    """🎨 Program folder for drawing pictures (FLUX.1-schnell, Apache 2.0)."""
    py = Path("/opt/img/bin/python")
    if py.exists() and Path("/opt/img/.ready").exists():
        return py
    log("📦 Installing the picture drawer (about 5 minutes, once per machine)...")
    if not py.exists():
        sh(["uv", "venv", "-p", "3.11", "/opt/img"])
    sh(["uv", "pip", "install", "--python", str(py), "torch", "diffusers>=0.32", "transformers>=4.45,<5", "accelerate",
        "sentencepiece", "protobuf", "pillow", "huggingface_hub[hf_transfer]"])
    Path("/opt/img/.ready").write_text("ok")
    return py


class CustomerError(Exception):
    """🛑 Dec 17 (Fik): a problem the customer must understand. `str(e)` = plain words for the customer (what failed,
    they were not charged, what to do); `owner` = the technical reason, shown only to the owner."""
    def __init__(self, msg, owner=""):
        super().__init__(msg)
        self.owner = owner


DRAW_ERROR = [""]  # the last reason our AI could not draw (for the owner)


def scene_names(scenes, idx):
    """Customer words for scenes: "scene 3", "the Opening picture"…"""
    names = []
    for i in idx:
        c = scenes[i].get("card")
        names.append("the Opening" if c == "title" else "the Closing" if c == "end" else f"scene {scenes[i].get('_k', i) + 1}")
    return ", ".join(names)


# 🎨 Dec 17 (Fik: "the drawings are not clear like ChatGPT, let's use OpenAI first"): OpenAI's image model draws first
# (key in SSM /hehulab/openai_key, a few cents a picture on the OpenAI bill); whatever it can't draw, our free FLUX
# on the GPU draws. The model name can be changed without code: SSM /hehulab/openai_image_model.
OPENAI_IMAGE_MODELS = ["gpt-image-2.6-flare", "gpt-image-2.6-sunburst", "gpt-image-2.5-flare", "gpt-image-2"]
OPENAI_STYLE = {
    "photo": "A photorealistic cinematic film still, natural light, sharp focus, rich detail. ",
    "cartoon": "A bright, clean 2D cartoon illustration in the style of a modern children's animated film, friendly "
               "round shapes, original characters only (no existing cartoon characters). ",
    "bible": "A classic painted Bible illustration in natural, true-to-life daylight colors (not golden, no orange tint), soft oil-painting texture, reverent and gentle, ancient Middle Eastern clothing and places. ",
    "book": "A soft watercolor children's picture-book illustration, gentle colors, warm and friendly, original characters only. ",
}
AI_SPENT = {}  # 👑 Dec 29 (Fik: "Seedream, Qwen and OpenAI after every video"): $ paid while this film is made, by who was paid


def ai_paid(who, usd):
    with AI_LOCK:
        AI_SPENT[who] = AI_SPENT.get(who, 0.0) + max(0.0, float(usd or 0))


def ai_spent():
    return {k: round(v, 5) for k, v in AI_SPENT.items()}


AI_LOCK = threading.Lock()
OPENAI_USED = [0]  # pictures OpenAI drew in this job (for the owner's cost)


def _ssm(name):
    try:
        return sh(["aws", "ssm", "get-parameter", "--name", name, "--with-decryption",
                   "--query", "Parameter.Value", "--output", "text"]).strip()
    except Exception:
        return ""


SEEDREAM_MODELS = ["bytedance-seed/seedream-5-0-lite", "bytedance-seed/seedream-5-0-pro"]  # Dec 21 (Fik): Lite first ($0.035)


def seedream_models():
    """💰 Dec 26: the owner's painter switch (deploy/painter.sh → config/painter.json): "flash" = Seedream 5 Flash first, at half the price."""
    try:
        if (Jobs(BUCKET, "studio/").get("studio/config/painter.json", {}) or {}).get("painter") == "flash":
            return ["bytedance-seed/seedream-5-0-flash", *SEEDREAM_MODELS]
    except Exception as e:
        log(f"⚠️ painter switch: {str(e)[:120]}")
    return SEEDREAM_MODELS


SEEDREAM_USED = [0]


def seedream_draw(items, style="photo"):
    """🎨 Dec 21 (Fik): ByteDance Seedream through OpenRouter (SSM /hehulab/openrouter_key), 4 at a time, about $0.045 a
    picture. Returns the set of outs drawn (empty = OpenAI / FLUX take over)."""
    key = _ssm("/hehulab/openrouter_key")
    if not key or not items:
        return set()
    import base64
    import concurrent.futures
    import urllib.request
    look = OPENAI_STYLE.get(style, OPENAI_STYLE["photo"])

    def one(it, model):
        body = json.dumps({"model": model, "prompt": look + it["prompt"].strip() + " Wide 16:9 scene. One single picture filling the frame: never a collage, split screen, panels or several pictures side by side. No text, no letters, no logo.",
                           "aspect_ratio": "3:2", "n": 1, **({"resolution": "2K"} if model.endswith("-flash") else {})}).encode()
        req = urllib.request.Request("https://openrouter.ai/api/v1/images", data=body, method="POST", headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "HTTP-Referer": "https://hehulab.org", "X-Title": "HehuLab Studio"})
        with urllib.request.urlopen(req, timeout=180) as r:
            said = json.loads(r.read())
        data = (said.get("data") or [{}])[0]
        ai_paid("seedream", float((said.get("usage") or {}).get("cost") or 0) or (0.018 if model.endswith("-flash") else 0.035))
        raw = base64.b64decode(data["b64_json"]) if data.get("b64_json") else urllib.request.urlopen(data["url"], timeout=60).read()
        src = Path(it["out"] + ".src.img")
        src.write_bytes(raw)
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-q:v", "2", it["out"]])
        return it["out"]

    model, done = None, set()
    for m in seedream_models():
        try:
            done = {one(items[0], m)}
            model = m
            break
        except Exception as e:
            msg = str(e)[:200]
            try:
                msg = e.read().decode(errors="ignore")[:300]  # HTTPError: the real reason
            except Exception:
                pass
            DRAW_ERROR[0] = f"Seedream {m}: {msg}"
            log(f"   ⚠️ Seedream drawing with {m}: {msg}")
    if not model:
        return set()
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        futs = {pool.submit(one, it, model): it for it in items[1:]}
        for f in concurrent.futures.as_completed(futs):
            try:
                done.add(f.result())
            except Exception as e:
                log(f"   ⚠️ Seedream drawing: {str(e)[:200]}")
    SEEDREAM_USED[0] += len(done)
    log(f"   🎨 Seedream ({model.split('/')[-1]}) drew {len(done)} of {len(items)} picture(s)")
    return done


def openai_draw(items, style="photo"):
    """Draws with OpenAI's image API, 4 at a time. Returns the set of outs drawn ({} if there is no key)."""
    key = _ssm("/hehulab/openai_key")
    if not key or not items:
        return set()
    import base64
    import concurrent.futures
    import urllib.error
    import urllib.request
    chosen = _ssm("/hehulab/openai_image_model")
    models = [chosen] + [m for m in OPENAI_IMAGE_MODELS if m != chosen] if chosen else list(OPENAI_IMAGE_MODELS)
    look = OPENAI_STYLE.get(style, OPENAI_STYLE["photo"])

    def one(it, model):
        body = json.dumps({"model": model, "prompt": look + it["prompt"].strip() + " Wide 16:9 scene. One single picture filling the frame: never a collage, split screen, panels or several pictures side by side. No text, no letters, no logo.",
                           "size": "1536x1024", "quality": "high", "n": 1}).encode()
        req = urllib.request.Request("https://api.openai.com/v1/images/generations", data=body, method="POST",
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=180) as r:
            data = json.loads(r.read())["data"][0]
        ai_paid("openai", 0.15)
        raw = base64.b64decode(data["b64_json"]) if data.get("b64_json") else urllib.request.urlopen(data["url"], timeout=60).read()
        png = Path(it["out"] + ".src.png")
        png.write_bytes(raw)
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(png), "-q:v", "2", it["out"]])
        return it["out"]

    model = None
    for m in models:  # find a model name this account may use (names change over time)
        try:
            done = {one(items[0], m)}
            model = m
            break
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="ignore")[:300]
            DRAW_ERROR[0] = f"OpenAI {m}: HTTP {e.code} {msg}"
            log(f"   ⚠️ OpenAI drawing with {m}: HTTP {e.code} {msg}")
            if e.code in (401, 429) or "billing" in msg or "quota" in msg:
                return set()  # wrong key or no credit: the free drawer takes over
        except Exception as e:
            DRAW_ERROR[0] = f"OpenAI {m}: {str(e)[:200]}"
            log(f"   ⚠️ OpenAI drawing with {m}: {e}")
            return set()
    if not model:
        return set()
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        futs = {pool.submit(one, it, model): it for it in items[1:]}
        for f in concurrent.futures.as_completed(futs):
            try:
                done.add(f.result())
            except Exception as e:
                log(f"   ⚠️ OpenAI drawing: {str(e)[:200]}")
    OPENAI_USED[0] += len(done)
    log(f"   🎨 OpenAI ({model}) drew {len(done)} of {len(items)} picture(s)")
    return done


LOOKS = ("photo", "cartoon", "bible", "book")


def picture_look(job):
    """🎨 Dec 17: the creator's picture style (Realistic / Cartoon / Bible painting / Kids picture book)."""
    return job.get("look") if job.get("look") in LOOKS else ("cartoon" if job.get("style") == "anim" else "photo")


def draw_pictures(items, work, style="photo"):
    """items: [{"prompt", "out", "seed"}] -> set of outs drawn. OpenAI first, then our FLUX for the rest."""
    if not items:
        return set()
    done = seedream_draw(items, style)  # 🎨 Dec 21: Seedream first (cheapest), then OpenAI, then our FLUX
    rest = [it for it in items if it["out"] not in done]
    if rest:
        done |= openai_draw(rest, style)
    rest = [it for it in items if it["out"] not in done]
    if not rest:
        return done
    return done | flux_draw(rest, work, style)


def color_sync(src, ref, out, strength=0.75):
    """🎨 Dec 18: give a picture the colors and light of the look picture (color transfer in YCbCr: the mean and spread of
    the light and of the two color channels move toward the look picture's). Faces and details stay. -> True if done."""
    try:
        import numpy as np
        from PIL import Image
        a = np.asarray(Image.open(src).convert("RGB").convert("YCbCr")).astype(np.float32)
        b = np.asarray(Image.open(ref).convert("RGB").resize((512, 340)).convert("YCbCr")).astype(np.float32)
        ma, sa = a.reshape(-1, 3).mean(0), a.reshape(-1, 3).std(0) + 1e-3
        mb, sb = b.reshape(-1, 3).mean(0), b.reshape(-1, 3).std(0) + 1e-3
        # a day picture stays day: its own brightness stays; the colors move only 30% toward the look's color cast,
        # but contrast and color richness (the spread) follow the look picture
        target = np.array([ma[0], ma[1] + (mb[1] - ma[1]) * 0.3, ma[2] + (mb[2] - ma[2]) * 0.3])
        moved = (a - ma) * np.clip(sb / sa, 0.6, 1.6) + target  # (never stretch or squash the colors too far)
        mixed = np.clip(a + (moved - a) * strength, 0, 255).astype(np.uint8)
        Image.fromarray(mixed, "YCbCr").convert("RGB").save(out, quality=95)
        return True
    except Exception as e:
        log(f"⚠️ color sync: {str(e)[-200:]}")
        return False


def refine_pictures(items, work, style="photo"):
    """✨ Dec 18: our own FLUX on the GPU repaints each picture LIGHTLY (strength 0.28): richer light, texture and detail,
    the same people, place and composition. items: [{"init", "prompt", "out", "seed"}] -> set of outputs made."""
    for it in items:
        it["strength"] = 0.28
    return flux_draw(items, work, style)


def flux_draw(items, work, style="photo"):
    """Our own FLUX.1-schnell on the GPU (free). The model loads once for all of them."""
    try:
        py = setup_img()
        f = work / "img_job.json"
        f.write_text(json.dumps({"items": items, "style": style}, ensure_ascii=False))
        token = sh(["aws", "ssm", "get-parameter", "--name", "/hehulab/hf_token", "--with-decryption",
                    "--query", "Parameter.Value", "--output", "text"]).strip()
        out = sh([str(py), str(HERE / "img_job.py"), str(f)],
                 env=dict(os.environ, HF_TOKEN=token, HF_HUB_ENABLE_HF_TRANSFER="1", HF_HOME="/opt/img/hf"))
        return {l.split()[1] for l in out.splitlines() if l.startswith("IMG ")}
    except Exception as e:
        DRAW_ERROR[0] = str(e)[-300:]
        log(f"⚠️ drawing pictures: {str(e)[-300:]}")
        return set()


def do_draw_test(jobs, jid, job, work):
    """🧪 Owner job (Dec 15): how well does our AI draw Habesha / East African faces? 10 pictures + one sheet."""
    jobs.status(jid, status="running", progress=10, message="Drawing the test pictures")
    items = [{"prompt": t, "out": str(work / f"test_{n + 1:02d}.jpg"), "seed": 11 + n} for n, t in enumerate(job["prompts"])]
    drawn = draw_pictures(items, work, job.get("style", "photo"))
    keys = []
    for it in items:
        if it["out"] in drawn:
            k = f"{jobs.p}jobs/{jid}/out/{Path(it['out']).name}"
            s3.upload_file(it["out"], jobs.b, k, ExtraArgs={"ContentType": "image/jpeg"})
            keys.append(k)
    if not keys:
        raise RuntimeError("no pictures were drawn")
    return keys, f"{len(keys)} of {len(items)} pictures drawn — judge the faces, hair and dress"


def setup_up():
    """🖼️ Program folder for the presenter cutout (BiRefNet, MIT) and the 4K sharpener (Real-ESRGAN, BSD-3)."""
    py = Path("/opt/up/bin/python")
    if py.exists() and Path("/opt/up/.ready").exists():
        return py
    log("📦 Installing the cutout + 4K program (about 3 minutes, once per machine)...")
    if not py.exists():
        sh(["uv", "venv", "-p", "3.11", "/opt/up"])
    sh(["uv", "pip", "install", "--python", str(py), "torch", "torchvision", "transformers>=4.45,<5", "timm", "kornia",
        "einops", "spandrel", "pillow", "numpy"])
    Path("/opt/up/.ready").write_text("ok")
    return py


def presenter_mask(frame, work):
    """✂️ Her outline (white) from her still news photo — used for every frame of her talking video."""
    try:
        mask = work / "presenter_mask.png"
        sh([str(setup_up()), str(HERE / "up_job.py"), "mask", str(frame), str(mask)])
        return mask if mask.exists() else None
    except Exception as e:
        log(f"⚠️ presenter cutout: {str(e)[-300:]}")
        return None


def sh_stream(cmd, on_line):
    """Like sh(), but every output line goes to on_line() while the program runs (for live progress)."""
    pr = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
    tail = []
    for line in pr.stdout:
        tail = (tail + [line])[-30:]
        try:
            on_line(line.strip())
        except Exception:
            pass
    if pr.wait() != 0:
        raise RuntimeError(f"{cmd[0]} failed: {''.join(tail)[-1500:]}")


UHD_LIMIT_MIN = float(os.environ.get("UHD_LIMIT_MIN", "40"))  # ⏱️ Dec 19: the AI 4K sharpening never takes longer


def upscale_4k(video, work, jobs=None, jid=None, limit=None):
    """📺 The finished video in 4K (3840x2160), sharpened by AI. Returns the new file, or None if it failed.
    ⚡ Dec 19: batched on the GPU + GPU encoder + live progress + a time limit (then the fast way, still 4K)."""
    try:
        out = work / "video_4k.mp4"
        info = {"fast": False}

        def seen(line):
            p = line.split()
            if not p:
                return
            if p[0] == "ENCODER":
                log(f"📺 4K encoder: {'GPU (NVENC)' if 'nvenc' in p[1] else 'processor'}")
            elif p[0] == "PROGRESS" and len(p) >= 4:
                done, total, left = int(p[1]), int(p[2]), int(float(p[3]))
                log(f"📺 4K: {done:,} of {total:,} frames · about {max(1, round(left / 60))} min left")
                if jobs and jid:
                    jobs.status(jid, progress=96, message=f"Making it 4K · {round(100 * done / max(1, total))}% · about {max(1, round(left / 60))} min left")
            elif p[0] == "TOO_SLOW":
                info["fast"] = True
                log(f"⚠️ 4K: the AI sharpening would take longer than {UHD_LIMIT_MIN:.0f} min, so the whole video is made 4K the fast way")
            elif p[0] == "UPSCALED" and p[-1] == "fast":
                info["fast"] = True

        sh_stream([str(setup_up()), str(HERE / "up_job.py"), "upscale", str(video), str(out), str(UHD_LIMIT_MIN if limit is None else limit)], seen)
        return (out, info["fast"]) if out.exists() else None
    except Exception as e:
        log(f"⚠️ 4K: {str(e)[-300:]}")
        return None


def add_corner(seg, talking, out, mask=None):
    """The presenter at the bottom left during a scene. With her cutout (Dec 14): only HER, standing on the news
    picture like TV, sharpened, with a soft shadow — no second studio background. Without it: the old framed box."""
    bw, bh = int(300 * S), int(400 * S)  # (sizes of the old 720 screen, scaled to Full HD)
    crop = "crop=ih*3/4:ih:(iw-ih*3/4)/2:0"
    if mask:
        secs = media_seconds(talking)
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(seg), "-i", str(talking), "-loop", "1", "-t", f"{secs:.3f}",
            "-i", str(mask), "-filter_complex",
            f"[1:v]{crop},scale={bw}:{bh}:flags=lanczos,unsharp=5:5:0.7,setsar=1,fps={FPS},format=rgba[pv];"
            f"[2:v]{crop},scale={bw}:{bh}:flags=lanczos,format=gray,fps={FPS}[m];"
            f"[pv][m]alphamerge,split[p1][p2];"
            f"[p2]colorchannelmixer=rr=0:gg=0:bb=0:aa=0.5,boxblur=10:2[sh];"
            f"[0:v][sh]overlay={int(34 * S)}:H-h-4:eof_action=pass[b];[b][p1]overlay={int(24 * S)}:H-h:eof_action=pass[v]",
            "-map", "[v]", "-map", "0:a", *ENC, str(out)])
        return
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(seg), "-i", str(talking), "-filter_complex",
        f"[1:v]{crop},scale={bw}:{bh}:flags=lanczos,unsharp=5:5:0.6,setsar=1,fps={FPS},"
        f"pad={bw + 8}:{bh + 8}:4:4:color=white@0.9[p];"
        f"[0:v][p]overlay={int(24 * S)}:H-h-{int(24 * S)}:eof_action=pass[v]", "-map", "[v]", "-map", "0:a", *ENC, str(out)])


# ---------- ffmpeg pieces ----------
def media_seconds(path):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]).strip())


ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2"]
_GPU_ENC = {}


def final_encoder():
    """💰 Dec 26: the finished film is written by the GPU's own video chip (measured: in this last step 2/3 of the time is writing the video).
    Only for whole films: the scene pieces stay libx264, because pieces are joined without writing them again (also old ones, in an edit)."""
    if "enc" not in _GPU_ENC:
        t = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=black:s={W}x{H}:r={FPS}:d=1",
                            "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
        _GPU_ENC["enc"] = ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "21", "-b:v", "0"] if t.returncode == 0 else CPU_FINAL
        log(f"🎞️ The film is written by the {'GPU' if t.returncode == 0 else 'processor'}")
    return _GPU_ENC["enc"]


CPU_FINAL = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]


def write_film(before, after):
    """ffmpeg …before… <encoder> …after… : with the GPU, and once more with the processor if the GPU can't."""
    enc = final_encoder()
    try:
        sh([*before, *enc, *after])
    except RuntimeError as e:
        if enc is CPU_FINAL:
            raise
        log(f"⚠️ the GPU could not write the film, the processor does it: {str(e)[-200:]}")
        _GPU_ENC["enc"] = CPU_FINAL
        sh([*before, *CPU_FINAL, *after])


FIT = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"


def audio_input(narration, seconds):
    """ffmpeg input args for the scene's sound: our voice, padded with quiet to the scene length."""
    if narration:
        return ["-i", str(narration)], f"[1:a]apad,atrim=0:{seconds:.3f},asetpts=N/SR/TB[a]"
    return ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"], f"[1:a]atrim=0:{seconds:.3f},asetpts=N/SR/TB[a]"


def segment_from_clip(clip, narration, seconds, out, slow=1.0):
    """An AI clip, held on its last frame if the scene is longer. slow = up to this much slower first (a kept clip under a longer voice)."""
    ain, af = audio_input(narration, seconds)
    k = min(slow, max(1.0, seconds / max(0.5, media_seconds(clip)))) if slow > 1 else 1.0
    vf = f"[0:v]{f'setpts={k:.4f}*PTS,' if k > 1.01 else ''}{FIT},fps={FPS},tpad=stop_mode=clone:stop_duration={seconds:.3f},trim=0:{seconds:.3f},setpts=PTS-STARTPTS[v]"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(clip), *ain, "-filter_complex", f"{vf};{af}",
        "-map", "[v]", "-map", "[a]", *ENC, "-t", f"{seconds:.3f}", str(out)])


def battle_sound_on(seg, shot, start, seconds, have, out):
    """🔊 Dec 30: guns, the explosion, fire … softly under the narrator, at the same moment as in the picture (battle_sound.py, made by our own code)."""
    import battle_sound
    wav = battle_sound.make(shot, Path(str(out) + ".wav"))
    if not wav:
        return seg
    start = min(max(0.0, start), max(0.0, have - seconds))
    slow = min(1.6, max(1.0, seconds / max(0.5, have - start - 0.1)))
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(seg), "-ss", f"{start:.3f}", "-i", str(wav), "-filter_complex",
        f"[1:a]aresample=48000,atempo={1 / slow:.4f},volume=0.30,apad,atrim=0:{seconds:.3f},asetpts=N/SR/TB,afade=t=in:d=0.08,afade=t=out:st={max(0.0, seconds - 0.4):.3f}:d=0.4,pan=stereo|c0=c0|c1=c0[b];"
        "[0:a]aresample=48000,aformat=channel_layouts=stereo[v];[v][b]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[a]",
        "-map", "0:v", "-map", "[a]", "-c:v", "copy", *ENC[ENC.index("-c:a"):], "-t", f"{seconds:.3f}", str(out)])
    return out


def segment_from_footage(src, start, narration, seconds, out, closer=False):
    """🎞️ Dec 27 (Fik): a free REAL clip as a scene, from the second the customer picked, without its own sound. A clip that is too short starts
    a little earlier, then plays a little slower (at most 1.6×); only then its last picture stays."""
    have = media_seconds(src)
    start = min(max(0.0, float(start or 0)), max(0.0, have - seconds))
    rest = max(0.5, have - start)
    slow = min(1.6, max(1.0, seconds / max(0.5, rest - 0.1)))
    ain, af = audio_input(narration, seconds)
    near = "crop=iw/1.28:ih/1.28:(iw-ow)/2:(ih-oh)*0.62," if closer else ""  # 🎞️ Dec 31: the same 3D film a second time, from closer
    vf = (f"[0:v:0]setpts={slow:.4f}*(PTS-STARTPTS),{near}{FIT},fps={FPS},format=yuv420p,tpad=stop_mode=clone:stop_duration={seconds:.3f},"
          f"trim=0:{seconds:.3f},setpts=PTS-STARTPTS[v]")
    sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.3f}", "-t", f"{min(rest, seconds + 1):.3f}", "-i", str(src), *ain, "-filter_complex", f"{vf};{af}",
        "-map", "[v]", "-map", "[a]", *ENC, "-t", f"{seconds:.3f}", str(out)])


MOVES = ("zoom_in", "zoom_out", "pan_left", "pan_right", "birdseye", "still")  # 🎥 Dec 18: camera moves on a picture (free)


def usable_picture(path):
    """🖼️ Dec 26 (Fik's film, scenes 13, 43, 45: "can't be opened"): the film program opens more picture formats than the face finder and the
    thumbnails. A picture they can't read becomes a normal PNG, so heads are protected and it can be a thumbnail too."""
    try:
        import cv2
        if cv2.imread(str(path)) is not None:
            return path
        out = Path(path).with_name(Path(path).stem + "_ok.png")
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-frames:v", "1", "-pix_fmt", "rgb24", str(out)])
        if cv2.imread(str(out)) is not None:
            log(f"   🖼️ {Path(path).name}: an unusual picture format ({Path(path).read_bytes()[:12]!r}) → made normal")
            return out
    except Exception as e:
        log(f"   ⚠️ {Path(path).name}: {str(e)[:120]}")
    return path


def face_focus(picture):
    with FACE_LOCK:  # (OpenCV's face finder is not made for several scenes at once)
        return _face_focus(picture)


def _face_focus(picture):
    """👤 Dec 19 (Fik: "I don't want heads cut ever"): where the faces are in a picture, as parts of its size:
    {"top", "bottom", "left", "right"} around ALL faces found (front and side faces), or None. Free (OpenCV, a second)."""
    try:
        import cv2
        img = cv2.imread(str(picture))
        if img is None:
            return None
        h, w = img.shape[:2]
        k = 800 / max(w, h)
        g = cv2.equalizeHist(cv2.cvtColor(cv2.resize(img, (int(w * k), int(h * k))), cv2.COLOR_BGR2GRAY))
        found = []
        for name in ("haarcascade_frontalface_default.xml", "haarcascade_profileface.xml"):
            cas = cv2.CascadeClassifier(cv2.data.haarcascades + name)
            for flip in (False, True) if "profile" in name else (False,):
                im = cv2.flip(g, 1) if flip else g
                for (x, y, fw, fh) in cas.detectMultiScale(im, 1.1, 6, minSize=(int(g.shape[0] * 0.05),) * 2):
                    x = g.shape[1] - x - fw if flip else x
                    found.append((x, y, fw, fh))
        if not found:
            return None
        gh, gw = g.shape[:2]
        top = min(y for _, y, _, fh in found) - 0.35 * max(fh for *_, fh in found)  # + the hair / head above the face
        return {"top": max(0.0, top / gh), "bottom": max(y + fh for _, y, _, fh in found) / gh,
                "left": min(x for x, *_ in found) / gw, "right": max(x + fw for x, _, fw, _ in found) / gw}
    except Exception as e:
        log(f"⚠️ face focus: {str(e)[-150:]}")
        return None


def segment_from_picture(picture, narration, seconds, out, move="zoom_in"):
    """A still picture with a slow camera move (the cheap scene: no AI video).
    🎥 Dec 18 (Fik): zoom in / zoom out / pan left / pan right / 🦅 bird's-eye (a slow rise: starts close, pulls back
    and drifts up) / still. 👤 The picture is cut to the screen keeping its TOP (heads were cut off in Ebed-Melech)."""
    frames = int(math.ceil(seconds * FPS))
    ain, af = audio_input(narration, seconds)
    n = max(frames, 1)
    # 🎞️ Dec 12 (Fik: "the zoom is shaking a bit"): zoompan moves in whole pixels of its input — on a 3x picture the
    # steps are 1/3 pixel (invisible), and the move follows the frame number (on), so it is even from start to end.
    K = 3
    # 👤 Dec 19: find the faces; cut the picture to the screen so they are inside, and keep every camera move above them
    cy0, cx0, top_c, left_c, right_c = 0.15, 0.5, None, None, None
    f = face_focus(picture)
    if f:
        try:
            from PIL import Image
            iw0, ih0 = Image.open(picture).size
            sc_ = max(W * K / iw0, H * K / ih0)
            ex, ey = iw0 * sc_ - W * K, ih0 * sc_ - H * K
            fy0 = f["top"] * ih0 * sc_ - 0.06 * H * K  # a little room above the highest head
            cy0 = min(1.0, max(0.0, fy0 / ey)) if ey > 1 else 0.0
            mid = (f["left"] + f["right"]) / 2 * iw0 * sc_
            cx0 = min(1.0, max(0.0, (mid - W * K / 2) / ex)) if ex > 1 else 0.5
            y_off, x_off = cy0 * max(ey, 0), cx0 * max(ex, 0)
            top_c = max(0.0, (f["top"] * ih0 * sc_ - y_off) / (H * K))
            left_c = max(0.0, (f["left"] * iw0 * sc_ - x_off) / (W * K))
            right_c = min(1.0, (f["right"] * iw0 * sc_ - x_off) / (W * K))
            if top_c < 0.04 and move in ("zoom_in", "birdseye"):
                move = "zoom_out"  # a head at the very top: never zoom closer (it would be cut), pull back instead
        except Exception as e:
            log(f"⚠️ face framing: {str(e)[-150:]}")
            top_c = None
    yk = "(ih-ih/zoom)*0.30" if top_c is None else f"min((ih-ih/zoom)*0.30,max(0,ih*{top_c:.3f}-ih*0.05))"
    xk = "iw/2-(iw/zoom/2)" if left_c is None else \
        f"max(0,min(iw-iw/zoom,iw*{(left_c + right_c) / 2:.3f}-iw/zoom/2))"
    z, x, y = {
        "zoom_in": (f"1+0.10*on/{n}", xk, yk),
        "zoom_out": (f"1.12-0.12*on/{n}", xk, yk),
        "pan_left": ("1.12", f"(iw-iw/zoom)*(1-on/{n})", yk),
        "pan_right": ("1.12", f"(iw-iw/zoom)*on/{n}", yk),
        "birdseye": (f"1.28-0.26*on/{n}", xk, yk if top_c is not None else f"(ih-ih/zoom)*(0.55-0.35*on/{n})"),
        "still": ("1", "0", "0"),
    }.get(move if move in MOVES else "zoom_in")
    vf = (f"[0:v]scale={W * K}:{H * K}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={W * K}:{H * K}:(iw-{W * K})*{cx0:.3f}:(ih-{H * K})*{cy0:.3f},"  # 👤 the faces inside (or the top kept)
          f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={FPS},"
          f"setsar=1,trim=0:{seconds:.3f},setpts=PTS-STARTPTS[v]")
    sh(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(picture), *ain, "-filter_complex", f"{vf};{af}",
        "-map", "[v]", "-map", "[a]", *ENC, "-t", f"{seconds:.3f}", str(out)])


def add_points(seg, points, date, seconds, out):
    """📝 Dec 18 (Fik, documentaries): a date caption at the top left ("May 23, 1998") and up to 5 short points that pop
    up at the side one at a time while the narrator speaks (each stays until the scene ends)."""
    ass = Path(str(out) + ".ass")
    esc = lambda t: str(t).replace("{", "(").replace("}", ")").replace("\n", " ").strip()
    end = max(1.0, seconds - 0.1)
    rows = []
    date_size, pt_size = int(H * 0.05), int(H * 0.042)
    if date:
        date_size, dtxt = fit_text(esc(date), date_size, W * 0.55, 1)
        rows.append("Dialogue: 0,0:00:00.30,0:00:%05.2f,Date,{\\fs%d\\fad(300,300)}%s" % (end, date_size, dtxt))
    pts = [esc(p) for p in (points or []) if esc(p)][:5]
    y = H * CARD_TOP
    for k, p in enumerate(pts):
        t0 = 0.6 + k * max(0.8, (seconds - 1.2) / max(1, len(pts)))
        if t0 >= end - 0.5:
            break
        size_k, ptxt = fit_text("• " + p, pt_size, W * 0.34, 2)  # 📏 each point: 2 lines at most, inside the safe frame
        if y + size_k * 1.3 * (ptxt.count("\\N") + 1) > H * 0.86:
            break
        rows.append("Dialogue: 0,0:00:%05.2f,0:00:%05.2f,Pt,{\\fs%d\\fad(350,300)\\pos(%d,%d)}%s"
                    % (t0, end, size_k, int(W * 0.62), int(y), ptxt))
        y += size_k * 1.3 * (ptxt.count("\\N") + 1) + H * 0.025
    if not rows:
        return seg
    ass.write_text(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
        "Style: Date,%s,%d,&H0040C9FF,&H00000000,&H80140A05,1,3,12,0,7,%d,%d,%d\n"
        "Style: Pt,%s,%d,&H00FFFFFF,&H00000000,&H90140A05,1,3,10,0,7,0,%d,0\n\n[Events]\n"
        "Format: Layer, Start, End, Style, Text\n%s\n"
        % (W, H, FONT, int(H * 0.05), int(W * 0.03), int(W * 0.03), int(H * 0.05), FONT, int(H * 0.042), int(W * 0.03), "\n".join(rows)),
        encoding="utf-8")
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(seg), "-vf", f"subtitles='{ass}'", *ENC, str(out)])
    return out


def add_clock(seg, clock, date, seconds, look, out):
    """🕔 Dec 30 (Fik: "please clock"): the hour on the screen, top left: a small clock whose hands run to the hour, the time in big numbers, a short
    line under it ("Friday, December 25"). The customer types it; we never make up an hour. Under the old date line when a scene has one."""
    esc = lambda x: str(x or "").replace("{", "(").replace("}", ")").replace("\n", " ").replace("\\", "/").strip()
    when, label = esc(clock.get("time")), esc(clock.get("label"))
    if not when:
        return seg
    th, _ = gfx_colors(look)
    size, when = fit_text(when, int(H * 0.088), W * 0.30, 1)
    lsize, label = fit_text(label, int(H * 0.044), W * 0.36, 1) if label else (0, "")
    r_, x0, y0 = int(H * 0.044), int(W * 0.05), int(H * (0.125 if date else 0.05))
    tw = max(text_width(when, size), text_width(label, lsize) if label else 0)
    w_, h_ = int(r_ * 2 + H * 0.075 + tw + H * 0.02), int(H * 0.125 + (H * 0.052 if label else 0))
    end, t0 = max(1.0, seconds - 0.1), 0.25
    cx, cy, tx = x0 + int(H * 0.03) + r_, y0 + h_ // 2, x0 + int(H * 0.055) + r_ * 2
    m = re.search(r"(\d{1,2})\s*[:.]\s*(\d{2})", when) or re.search(r"(\d{1,2})()", when)
    hh, mm = (int(m[1]) % 12, min(59, int(m[2] or 0))) if m else (10, 10)
    main, box = ass_color(th["main"]), ass_color(th["box"])
    k = 0.5523 * r_
    ring = f"m {r_} 0 b {r_ + k:.0f} 0 {2 * r_} {r_ - k:.0f} {2 * r_} {r_} b {2 * r_} {r_ + k:.0f} {r_ + k:.0f} {2 * r_} {r_} {2 * r_} b {r_ - k:.0f} {2 * r_} 0 {r_ + k:.0f} 0 {r_} b 0 {r_ - k:.0f} {r_ - k:.0f} 0 {r_} 0"
    hand = lambda l_, t_: f"m 0 0 l {t_} 0 {t_} {l_} 0 {l_}"
    row = lambda layer, style, tags, words: f"Dialogue: {layer},{ts(t0)},{ts(end)},{style},,0,0,0,,{{{tags}}}{words}"
    clip = f"\\clip({x0},{y0},{x0},{y0 + h_})\\t(0,450,0.35,\\clip({x0},{y0},{x0 + w_},{y0 + h_}))\\t({int((end - t0) * 1000) - 350},{int((end - t0) * 1000)},2.4,\\clip({x0},{y0},{x0},{y0 + h_}))"
    ev = [row(1, "D", f"\\an7\\pos({x0},{y0})\\bord0\\shad0\\c{box}\\1a&H38&{clip}\\p1", f"m 0 0 l {w_} 0 {w_} {h_} 0 {h_}"),
          row(2, "D", f"\\an7\\pos({x0},{y0})\\bord0\\shad0\\c{main}{clip}\\p1", f"m 0 0 l {int(H * 0.007)} 0 {int(H * 0.007)} {h_} 0 {h_}"),
          row(3, "D", f"\\an7\\pos({cx - r_},{cy - r_})\\bord{max(2, int(H * 0.005))}\\shad0\\3c{main}\\1a&HFF&{clip}\\p1", ring)]
    for l_, t_, deg in ((int(r_ * 0.52), int(H * 0.0065), hh * 30 + mm * 0.5), (int(r_ * 0.80), int(H * 0.0045), mm * 6)):  # the hands run one hour to the time
        spin = 30 if l_ < r_ * 0.6 else 360
        ev.append(row(4, "D", f"\\an2\\pos({cx},{cy})\\org({cx},{cy})\\bord0\\shad0\\c&HFFFFFF&\\frz{-(deg - spin):.0f}\\t(250,1450,0.45,\\frz{-deg:.0f}){clip}\\p1", hand(l_, t_)))
    ty = y0 + int(h_ * (0.37 if label else 0.5))
    ev.append(row(5, "G", f"\\an4\\pos({tx},{ty})\\fs{size}\\b1\\bord0\\shad0\\c&HFFFFFF&{clip}", when))
    if label:
        ev.append(row(5, "G", f"\\an4\\pos({tx},{y0 + int(h_ * 0.76)})\\fs{lsize}\\bord0\\shad0\\c{main}{clip}", label))
    ass = Path(str(out) + ".ass")
    ass.write_text(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
        "Style: D,%s,20,&H00FFFFFF,&H00000000,&H00000000,0,1,0,0,7,0,0,0\nStyle: G,%s,40,&H00FFFFFF,&H00000000,&H00000000,1,1,0,0,7,0,0,0\n\n[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n%s\n" % (W, H, FONT, FONT, "\n".join(ev)), encoding="utf-8")
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(seg), "-vf", f"subtitles='{ass}'", *ENC, str(out)])
    return out


# ---------- 📊 Dec 19 (Fik): ready-made screen graphics — the AI reads the narration and puts them on the screen ----------
# One graphic per scene (scene "gfx"), drawn by the subtitle engine (Ge'ez + Latin fonts): 📝 points · 🔢 counting number ·
# 📊 bar chart · 📅 timeline · 📍 place pin · 💬 big quote. Colors come from the customer's choice (job "gfx_look").
GFX_THEMES = {
    "ocean": {"main": "#FF3B3B", "box": "#102542"},   # 🎨 Dec 25 (Fik): automatic = the LOGO's own color ("_main"); no logo → red
    "gold": {"main": "#FFC93C", "box": "#102542"},    # HehuLab blue + gold (was "ocean")
    "sunset": {"main": "#FF8A3D", "box": "#2B1438"},
    "forest": {"main": "#7BD389", "box": "#0F2A1D"},
    "news": {"main": "#E63946", "box": "#111111"},
    "bright": {"main": "#FF4FA3", "box": "#1B1B3A"},  # a different color for each point / bar
    "clean": {"main": "#FFFFFF", "box": "#000000"},
}
BRIGHT = ["#FF4FA3", "#FFC93C", "#4FD1FF", "#7BD389", "#FF8A3D", "#B68CFF"]


def ass_color(hexc, alpha=0):
    h = str(hexc or "#FFFFFF").lstrip("#")
    h = (h + "FFFFFF")[:6] if len(h) != 6 else h
    return "&H%02X%s%s%s&" % (alpha, h[4:6], h[2:4], h[0:2])


def gfx_colors(look):
    look = look or {}
    th = dict(GFX_THEMES.get(look.get("theme") or "ocean", GFX_THEMES["ocean"]))
    cols = [c for c in (look.get("colors") or []) if re.fullmatch(r"#[0-9a-fA-F]{6}", str(c))]
    if look.get("theme") == "custom" and cols:  # 🎨 the customer's own (brand) colors
        th = {"main": cols[0], "box": cols[1] if len(cols) > 1 else "#102542"}
    if (look.get("theme") or "ocean") == "ocean" and look.get("_main"):
        th["main"] = look["_main"]
    multi = look.get("theme") == "bright"
    return th, (lambda k: BRIGHT[k % len(BRIGHT)] if multi else th["main"])


def say_time(text, say, seconds, default):
    """⏱️ When the narrator says `say`: its place in the scene's words × the scene's length (the voice reads evenly)."""
    t, sy = str(text or ""), str(say or "").strip()
    pos = -1
    if sy:
        pos = t.find(sy)
        if pos < 0:
            for w in sorted(sy.split(), key=len, reverse=True):
                if len(w) >= 3 and t.find(w) >= 0:
                    pos = t.find(w)
                    break
    if pos < 0 or not t:
        return default
    return min(max(0.4, seconds * pos / max(1, len(t))), max(0.5, seconds - 1.2))


def fmt_number(v, unit=""):
    v = float(v)
    s_ = f"{v:,.0f}" if abs(v) >= 100 or v == int(v) else f"{v:,.1f}"
    return (s_ + (" " + unit if unit else "")).strip()


def ts(t):
    t = max(0.0, t)
    return "%d:%02d:%05.2f" % (int(t // 3600), int(t % 3600 // 60), t % 60)


def typed(lines, start=380, total=None):
    """📺 Dec 23 (Fik: "one letter at a time, like the big news companies"): each letter softly fades in out of a blur,
    one after another (40 ms apart, at most 1.2 s for the whole line), then stays."""
    chars = [c for c in lines.replace("\\N", "\n")]
    n = max(1, sum(1 for c in chars if c != "\n"))
    total = min(1200, 40 * n) if total is None else total
    out, k = [], 0
    for c in chars:
        if c == "\n":
            out.append("\\N")
            continue
        a = start + int(total * k / n)
        out.append(f"{{\\alpha&HFF&\\blur5\\t({a},{a + 200},\\alpha&H00&\\blur0)}}{c}" if c.strip() else c)
        k += 1
    return "".join(out)


def _tms(t):  # "0:00:03.40" → seconds
    h, m, x = t.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def count_up(layer, t0, end, tags, when):
    """📺 Dec 23: a year counts up to itself (1962 → 1974 in half a second), like TV documentaries; other dates type in."""
    m = re.search(r"(1[5-9]\d\d|20\d\d)", when or "")
    if not m:
        return [f"Dialogue: {layer},{ts(t0)},{ts(end)},G,,0,0,0,,{{{tags}}}{typed(when, 0)}"]
    y, out, steps = int(m.group(1)), [], 12
    for k in range(steps):
        a, b = t0 + k * 0.042, t0 + (k + 1) * 0.042
        val = when[:m.start()] + str(y - steps + k + 1) + when[m.end():]
        out.append(f"Dialogue: {layer},{ts(a)},{ts(b)},G,,0,0,0,,{{{tags.replace(chr(92) + 'fad(', chr(92) + 'xfad(')}}}{val}")
    out.append(f"Dialogue: {layer},{ts(t0 + steps * 0.042)},{ts(end)},G,,0,0,0,,{{{tags}}}{when}")
    return [o.replace(chr(92) + "xfad(400,700)", "").replace(chr(92) + "xfad(250,250)", "") for o in out]


def motion_polish(ev):
    """📺 Dec 23 (broadcast motion): every panel WIPES in fast and slows down at the end (ease-out), the gold line draws
    itself, and at the end it wipes out again; every plain caption line rises a little and its letters fade in one by one."""
    out, rects = [], []
    PANEL_STARTS.clear()
    pat = re.compile(r"^(Dialogue: \d+),([^,]+),([^,]+),(\w),(.*?)\{(.*?)\}(.*)$")
    for e in ev:
        m = pat.match(e)
        if not m:
            out.append(e)
            continue
        head, a, b, style, mid, tags, rest = m.groups()
        dur = int((_tms(b) - _tms(a)) * 1000)
        mv = re.search(r"\\move\((-?\d+),(-?\d+),(-?\d+),(-?\d+),0,(\d+)\)", tags)
        shape = re.match(r"m 0 0 l (\d+) 0 \d+ (\d+) 0 \d+", rest.strip())
        if style == "D" and mv and shape and "\\clip" not in tags and dur > 900:
            fx, fy, x, y, _ = (int(v) for v in mv.groups())
            w_, h_ = int(shape.group(1)), int(shape.group(2))
            x1 = x if fx < x else x + w_  # the side it comes from
            box = lambda xa, xb: f"\\clip({xa},{y - 2},{xb},{y + h_ + 2})"
            tags = (tags.replace(mv.group(0), f"\\pos({x},{y})") + box(x1, x1)
                    + f"\\t(0,520,0.35,{box(x, x + w_)})" + f"\\t({dur - 480},{dur},2.4,{box(x1, x1)})")
            tags = re.sub(r"\\fad\((\d+),(\d+)\)", r"\\fad(120,250)", tags)
            if h_ > 30:  # the box itself (not its thin gold line): the words inside go out WITH it
                rects.append((x, y, w_, h_, x1, _tms(b)))
                PANEL_STARTS.append(_tms(a))
        elif style == "G" and "\\move" not in tags and "\\p1" not in tags and "{" not in rest and 0 < len(rest) <= 160 and dur > 900:
            pm = re.search(r"\\pos\((-?\d+),(-?\d+)\)", tags)
            if pm:
                x, y = int(pm.group(1)), int(pm.group(2))
                tags = tags.replace(pm.group(0), f"\\move({x},{y + 12},{x},{y},0,450)")
            rest = typed(rest, 120)
        out.append(f"{head},{a},{b},{style},{mid}{{{tags}}}{rest}")
    # 📺 Dec 24 (Fik: "the words stayed when the box went"): every word inside a box is cut by the same wipe at the end
    synced = []
    for e in out:
        m = pat.match(e)
        if m and m.group(4) == "G" and "\\clip" not in m.group(6):
            head, a, b, style, mid, tags, rest = m.groups()
            pm = re.search(r"\\(?:pos|move)\((-?\d+),(-?\d+)(?:,(-?\d+),(-?\d+))?", tags)
            if pm:
                px_ = int(pm.group(3) or pm.group(1)); py_ = int(pm.group(4) or pm.group(2))
                for x, y, w_, h_, x1, pend in rects:
                    if x - 30 <= px_ <= x + w_ + 30 and y - 30 <= py_ <= y + h_ + 30 and abs(pend - _tms(b)) < 0.3:
                        dur = int((_tms(b) - _tms(a)) * 1000)
                        if dur > 600:
                            full_ = f"\\clip({x - 40},{y - 60},{x + w_ + 40},{y + h_ + 60})"
                            gone = f"\\clip({x1},{y - 60},{x1},{y + h_ + 60})"
                            tags = tags + full_ + f"\\t({dur - 480},{dur},2.4,{gone})"
                            e = f"{head},{a},{b},{style},{mid}{{{tags}}}{rest}"
                        break
        synced.append(e)
    return synced


BROADCAST_FADES = (("\\fad(250,250)", "\\fad(400,700)"), ("\\fad(200,200)", "\\fad(400,700)"),
                   ("\\fad(300,300)", "\\fad(400,700)"), ("\\fad(200,0)", "\\fad(300,0)"))


CARD_TOP = 0.20  # 🏷️ Dec 24 (Fik: "the logo covers the place card"): every right-side card starts UNDER the corner logo
LOGO_BOX = (200, 110)  # the corner logo fits in this box (was 270 px wide — a round logo was 270 px high too)
GLASS = {"light": 0x80, "medium": 0x66, "solid": 0x26}  # 📺 Dec 23: box strength (ASS alpha: 0x80 ≈ 50%, 0x66 ≈ 60%, 0x26 ≈ 85% solid)
PANEL_STARTS = []  # 🔊 Dec 24: the moment each box starts to wipe in (the whoosh plays exactly then)
GFX_LOCK = threading.Lock()  # ⏱️ Dec 25: several scenes are joined at the same time — the lists above / below belong to one at a time
FACE_LOCK = threading.Lock()
PANELS = []  # the boxes of the last gfx_events call: (x, y, w, h, t0, t1) — add_gfx blurs the picture behind them


# 🔠 Dec 27 (Fik: "graphic title bigger and text bigger, example title 16, text 14"): first 16 : 14 on every graphic, the same evening a bigger title. Checked: UK TV ads want
# letters of at least 30 lines on a 1080 screen (Clearcast), AMI-tv at least 48 px. Our old text was 27 px. (In share of the height; the subtitle
# engine's size counts the space above and below the letters too, so 0.054 = letters of ~31 lines.)
G_TITLE, G_TEXT = 0.075, 0.056  # 16:27 (Fik: "the title bigger, the text a little smaller; look at it on a TV and on a phone")


def gfx_events(g, text, seconds, look):
    """The subtitle-engine lines for one graphic."""
    PANELS.clear()
    esc = lambda x: str(x).replace("{", "(").replace("}", ")").replace("\n", " ").replace("\\", "/").strip()
    th, col = gfx_colors(look)
    side = (look or {}).get("side") == "left"
    pw = int(W * 0.35)  # (28% from Dec 23 to 27; the bigger letters need the room)
    # 📺 Dec 23 (Fik, broadcast rules — EBU R95): every graphic inside the 5% "graphics safe" frame
    x0 = int(W * 0.05) + 24 if side else int(W * 0.95) - pw - 24
    end = max(1.0, seconds - 0.1)
    box = ass_color(th["box"], 0x40)
    ev = []
    kind = g.get("type")
    if kind == "points":
        items = [x for x in (g.get("items") or []) if esc(x.get("text") if isinstance(x, dict) else x)][:5]
        y = H * CARD_TOP
        first = None
        # 📺 one letter size for every point (the smallest that fits all), like a news panel
        words_ = [esc(it.get("text") if isinstance(it, dict) else it) for it in items]
        one = min([fit_text(t, int(H * G_TEXT), pw - H * 0.06, 3)[0] for t in words_] or [int(H * G_TEXT)])
        tall = lambda z: sum(fit_text(t, z, pw - H * 0.06, 3)[1].count("\\N") + 1 for t in words_) * z * 1.3 + len(words_) * H * 0.03
        while one > H * 0.034 and tall(one) > H * (0.80 - CARD_TOP):  # five long points: a little smaller, never a lost point
            one -= 2
        for k, it in enumerate(items):
            txt = esc(it.get("text") if isinstance(it, dict) else it)
            t0 = say_time(text, it.get("say") if isinstance(it, dict) else "", seconds, 0.6 + k * max(0.8, (seconds - 1.2) / max(1, len(items))))
            size, lines = fit_text(txt, one, pw - H * 0.06, 3)
            hgt = size * 1.3 * (lines.count("\\N") + 1)
            if y + hgt > H * 0.80:
                break
            ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},G,,0,0,0,,{{\\an7\\fs{size}\\move({x0 + 50},{int(y)},{x0},{int(y)},0,300)\\fad(250,250)"
                      f"\\3c{box}\\4c{box}}}{{\\c{ass_color(col(k))}}}● {{\\c&HFFFFFF&}}{typed(lines)}")
            first = t0 if first is None else min(first, t0)
            y += hgt + H * 0.03
        if first is not None:  # one soft panel behind all the points
            ph = int(y - H * CARD_TOP + H * 0.01)
            # 📺 the panel SLIDES IN from the screen edge (0.45 s), nearly solid (85% — a filled bar keeps its contrast on
            # any picture), with an accent bar in the main color on top, like a news channel; slow fade out
            px, py0 = x0 - 24, int(H * CARD_TOP) - 22
            from_x = -pw - 60 if side else W + 10
            PANELS.append((px, py0 - 14, pw + 48, ph + 36, first + 0.45, end))
            ev.insert(0, f"Dialogue: 0,{ts(first)},{ts(end)},D,,0,0,0,,{{\\an7\\move({from_x},{py0},{px},{py0},0,450)\\c{ass_color(th['box'], 0x26)}\\fad(150,700)\\p1}}"
                         f"m 0 0 l {pw + 48} 0 {pw + 48} {ph + 22} 0 {ph + 22}{{\\p0}}")
            ev.insert(1, f"Dialogue: 1,{ts(first)},{ts(end)},D,,0,0,0,,{{\\an7\\move({from_x},{py0 - 14},{px},{py0 - 14},0,450)\\c{ass_color(th['main'])}\\fad(150,700)\\p1}}"
                         f"m 0 0 l {pw + 48} 0 {pw + 48} 14 0 14{{\\p0}}")
    elif kind == "count":
        a, b = float(g.get("from") or 0), float(g.get("to") or 0)
        t0 = say_time(text, g.get("say"), seconds, 0.6)
        label = esc(g.get("label") or "")
        unit = esc(g.get("unit") or "")
        cy = int(H * 0.30)
        if label:
            size, lines = fit_text(label, int(H * G_TEXT), pw, 2)
            cy = max(cy, int(H * 0.16 + size * 1.3 * (lines.count("\\N") + 1) + H * 0.02))
            ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},G,,0,0,0,,{{\\an7\\fs{size}\\pos({x0},{int(H * 0.16)})\\fad(250,250)\\3c{box}\\4c{box}}}{lines}")
        steps, dur = 24, 1.6
        big = fit_text(fmt_number(b, unit), int(H * 0.14), pw, 1)[0]
        for k in range(steps + 1):  # the number counts up (or down) in 1.6 seconds, then stays
            v = a + (b - a) * (k / steps) ** 0.6
            s0 = t0 + dur * k / steps
            s1 = end if k == steps else t0 + dur * (k + 1) / steps
            if s0 >= end:
                break
            ev.append(f"Dialogue: 2,{ts(s0)},{ts(s1)},N,,0,0,0,,{{\\an7\\fs{big}\\pos({x0},{cy})\\c{ass_color(th['main'])}\\3c{box}\\4c{box}}}{fmt_number(v, unit)}")
    elif kind == "bar":
        bars = [x for x in (g.get("bars") or []) if isinstance(x, dict) and x.get("label") is not None][:6]
        if bars:
            t0 = say_time(text, g.get("say"), seconds, 0.6)
            title = esc(g.get("title") or "")
            top, bottom = int(H * 0.22), int(H * 0.62)
            if title:
                size, lines = fit_text(title, int(H * G_TITLE), pw, 2)
                top = int(H * 0.12 + size * 1.3 * (lines.count("\\N") + 1) + 98)
                bottom = max(bottom, top + int(H * 0.36))
                ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},G,,0,0,0,,{{\\an7\\fs{size}\\pos({x0},{int(H * 0.12)})\\fad(250,250)\\3c{box}\\4c{box}}}{lines}")
            PANELS.append((x0 - 20, top - 74, pw + 40, bottom - top + 178, t0, end))
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(end)},D,,0,0,0,,{{\\an7\\pos({x0 - 20},{top - 74})\\c{ass_color(th['box'], 0x50)}\\fad(250,250)\\p1}}"
                      f"m 0 0 l {pw + 40} 0 {pw + 40} {bottom - top + 178} 0 {bottom - top + 178}{{\\p0}}")
            mx = max(float(x.get("value") or 0) for x in bars) or 1.0
            slot = pw / len(bars)
            bw = int(slot * 0.62)
            for k, bx in enumerate(bars):
                val = float(bx.get("value") or 0)
                hgt = max(4, int((bottom - top) * val / mx))
                bx0 = int(x0 + k * slot + (slot - bw) / 2)
                g0 = t0 + 0.15 * k
                ev.append(f"Dialogue: 1,{ts(g0)},{ts(end)},D,,0,0,0,,{{\\an7\\pos({bx0},{bottom - hgt})\\c{ass_color(col(k))}"
                          f"\\clip({bx0},{bottom},{bx0 + bw},{bottom})\\t(0,700,\\clip({bx0},{bottom - hgt},{bx0 + bw},{bottom}))\\p1}}"
                          f"m 0 0 l {bw} 0 {bw} {hgt} 0 {hgt}{{\\p0}}")
                vs = fit_text(max((fmt_number(float(x.get('value') or 0), esc(x.get('unit') or '')) for x in bars), key=len), int(H * G_TEXT), slot - 6, 1)[0]
                ev.append(f"Dialogue: 2,{ts(g0 + 0.6)},{ts(end)},G,,0,0,0,,{{\\an2\\fs{vs}\\pos({bx0 + bw // 2},{bottom - hgt - 8})\\fad(200,200)\\bord0\\shad0}}"
                          f"{fmt_number(val, esc(bx.get('unit') or ''))}")
                ls, ll = fit_text(esc(bx["label"]), int(H * 0.046), slot - 6, 2)
                ev.append(f"Dialogue: 2,{ts(g0)},{ts(end)},G,,0,0,0,,{{\\an8\\fs{ls}\\pos({bx0 + bw // 2},{bottom + 10})\\fad(200,200)\\bord0\\shad0}}{ll}")
    elif kind == "timeline":
        items = [x for x in (g.get("items") or []) if isinstance(x, dict) and (x.get("when") or x.get("what"))][:5]
        if items:
            y = int(H * 0.58)
            xa, xb = int(W * 0.08), int(W * 0.92)
            t_line = say_time(text, items[0].get("say"), seconds, 0.5)
            ev.append(f"Dialogue: 0,{ts(t_line)},{ts(end)},D,,0,0,0,,{{\\an7\\pos({xa},{y - 3})\\c{ass_color(th['main'])}"
                      f"\\clip({xa},{y - 6},{xa},{y + 6})\\t(0,900,\\clip({xa},{y - 6},{xb},{y + 6}))\\p1}}m 0 0 l {xb - xa} 0 {xb - xa} 6 0 6{{\\p0}}")
            step = (xb - xa) / len(items)
            for k, it in enumerate(items):
                cx = int(xa + step * (k + 0.5))
                t0 = say_time(text, it.get("say"), seconds, t_line + 0.4 + k * max(0.7, (seconds - t_line - 1.5) / len(items)))
                r = 14
                ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},D,,0,0,0,,{{\\an7\\pos({cx - r},{y - r + 0})\\c{ass_color(col(k))}\\fad(200,0)\\p1}}"
                          f"m {r} 0 b {r * 1.55} 0 {r * 2} {r * 0.45} {r * 2} {r} b {r * 2} {r * 1.55} {r * 1.55} {r * 2} {r} {r * 2} "
                          f"b {r * 0.45} {r * 2} 0 {r * 1.55} 0 {r} b 0 {r * 0.45} {r * 0.45} 0 {r} 0{{\\p0}}")
                ws, wl = fit_text(esc(it.get("when") or ""), int(H * G_TITLE), step - 10, 1)
                ev += count_up(2, t0, end, f"\\an2\\fs{ws}\\pos({cx},{y - 26})\\c{ass_color(col(k))}\\fad(0,250)\\3c{box}\\4c{box}", wl)
                hs, hl = fit_text(esc(it.get("what") or ""), int(H * G_TEXT), step - 10, 3)
                ev.append(f"Dialogue: 2,{ts(t0)},{ts(end)},G,,0,0,0,,{{\\an8\\fs{hs}\\pos({cx},{y + 26})\\fad(200,200)\\3c{box}\\4c{box}}}{hl}")
    elif kind == "place":
        name = esc(g.get("name") or "")
        when = esc(g.get("when") or "")
        if name or when:  # 📅 Dec 23 (Fik, RSF): the date pops up with the place, top right, on a frosted card
            t0 = min(say_time(text, g.get("say"), seconds, 0.5), max(0.4, seconds - 4.5))  # ⏱️ Dec 24: at least ~4 s on screen
            r, py = int(H * 0.03), int(H * CARD_TOP)
            ds = int(H * (G_TEXT if name else 0.07))  # a date alone is bigger
            if when:
                py += int(ds * 1.5)
            nm_size, nm_lines = fit_text(name, int(H * G_TITLE), pw - r * 3, 2) if name else (0, "")
            # 📐 Dec 24 (Fik: "the box should align with the text"): the card is as wide as its words, not always 28%
            sub_ = esc(g.get("sub") or "")
            cw = max([text_width(x, nm_size) + r * 3 for x in nm_lines.split("\\N") if x] + [text_width(when, ds) if when else 0]
                     + [text_width(sub_, int(H * G_TEXT)) + r * 3 if sub_ and name else 0])
            pwc = int(max(W * 0.10, min(pw, cw + 16)))
            x0c = x0 if side else int(W * 0.95) - pwc - 24
            pw_, x0_ = pw, x0
            pw, x0 = pwc, x0c
            card_h = int((ds * 1.5 if when else 0) + (nm_size * 1.3 * (nm_lines.count("\\N") + 1) if name else 0)
                         + (H * 0.012 + (lambda f_: f_[0] * 1.3 * (f_[1].count("\\N") + 1))(fit_text(sub_, int(H * G_TEXT), pw - r * 3, 2)) if sub_ and name else 0) + 40)
            px, py0 = x0 - 24, int(H * CARD_TOP) - 22
            from_x = -pw - 60 if side else W + 10
            PANELS.append((px, py0 - 14, pw + 48, card_h + 14, t0 + 0.45, end))
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(end)},D,,0,0,0,,{{\\an7\\move({from_x},{py0},{px},{py0},0,450)\\c{ass_color(th['box'], 0x26)}\\fad(150,700)\\p1}}"
                      f"m 0 0 l {pw + 48} 0 {pw + 48} {card_h} 0 {card_h}{{\\p0}}")
            ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},D,,0,0,0,,{{\\an7\\move({from_x},{py0 - 14},{px},{py0 - 14},0,450)\\c{ass_color(th['main'])}\\fad(150,700)\\p1}}"
                      f"m 0 0 l {pw + 48} 0 {pw + 48} 14 0 14{{\\p0}}")
            if when:  # 📺 the year counts up to itself
                ev += count_up(2, t0 + 0.35, end, f"\\an7\\fs{ds}\\pos({x0},{int(H * CARD_TOP)})\\c{ass_color(th['main'])}\\fad(0,250)\\3c{box}\\4c{box}", when)
        if name:
            ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},D,,0,0,0,,{{\\an7\\pos({x0},{py})\\c{ass_color(th['main'])}\\move({x0},{py - 40},{x0},{py},0,350)\\fad(200,200)\\p1}}"
                      f"m {r} {int(r * 3.2)} l {int(r * 0.25)} {int(r * 1.45)} b 0 {int(r * 1.1)} 0 {int(r * 0.6)} {int(r * 0.25)} {int(r * 0.3)} "
                      f"b {int(r * 0.7)} {-int(r * 0.15)} {int(r * 1.3)} {-int(r * 0.15)} {int(r * 1.75)} {int(r * 0.3)} "
                      f"b {r * 2} {int(r * 0.6)} {r * 2} {int(r * 1.1)} {int(r * 1.75)} {int(r * 1.45)} l {r} {int(r * 3.2)}{{\\p0}}")
            size, lines = fit_text(name, int(H * G_TITLE), pw - r * 3, 2)
            ev.append(f"Dialogue: 2,{ts(t0 + 0.2)},{ts(end)},G,,0,0,0,,{{\\an7\\fs{size}\\pos({x0 + r * 3},{py})\\fad(250,250)\\3c{box}\\4c{box}}}{lines}")
            sub = esc(g.get("sub") or "")
            if sub:
                ss, sl = fit_text(sub, int(H * G_TEXT), pw - r * 3, 2)
                ev.append(f"Dialogue: 2,{ts(t0 + 0.4)},{ts(end)},G,,0,0,0,,{{\\an7\\fs{ss}\\pos({x0 + r * 3},{py + int(size * 1.3 * (lines.count(chr(92) + 'N') + 1)) + 6})"
                          f"\\c{ass_color(th['main'])}\\fad(250,250)\\3c{box}\\4c{box}}}{sl}")
            pw, x0 = pw_, x0_
    elif kind == "quote":
        q = esc(g.get("text") or "")
        if q:
            t0 = say_time(text, g.get("say"), seconds, 0.5)
            qw = int(W * 0.66)
            size, lines = fit_text(q, int(H * 0.066), qw, 3)
            cx, cy = W // 2, int(H * 0.38)
            nl0 = lines.count("\\N") + 1
            qh = int(size * 1.35 * nl0 + (H * 0.095 if g.get("who") else H * 0.03))
            PANELS.append((cx - qw // 2 - 60, cy - int(size * 0.7 * nl0) - 30, qw + 120, qh + 40, t0, end))
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(end)},D,,0,0,0,,{{\\an7\\pos({cx - qw // 2 - 60},{cy - int(size * 0.7 * nl0) - 30})\\c{ass_color(th['box'], 0x40)}\\fad(300,300)\\p1}}"
                      f"m 0 0 l {qw + 120} 0 {qw + 120} {qh + 40} 0 {qh + 40}{{\\p0}}")
            ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},G,,0,0,0,,{{\\an5\\fs{size}\\pos({cx},{cy})\\fad(300,300)\\3c{box}\\4c{box}}}"
                      f"{{\\c{ass_color(th['main'])}\\fs{int(size * 1.5)}}}“ {{\\c&HFFFFFF&\\fs{size}}}{lines}{{\\c{ass_color(th['main'])}\\fs{int(size * 1.5)}}} ”")
            who = esc(g.get("who") or "")
            if who:
                nl = lines.count("\\N") + 1
                ev.append(f"Dialogue: 1,{ts(t0 + 0.4)},{ts(end)},G,,0,0,0,,{{\\an8\\fs{int(H * G_TEXT)}\\pos({cx},{cy + int(size * 0.75 * nl) + 24})\\c{ass_color(th['main'])}"
                          f"\\fad(300,300)\\3c{box}\\4c{box}}}— {who}")
    elif kind == "lower":  # 📺 Dec 23: the TV name strip (lower third) — bottom left inside the safe frame, 6 seconds
        name = esc(g.get("name") or "")
        if name:
            t0 = say_time(text, g.get("say"), seconds, 0.5)
            t1 = min(end, t0 + 6.0)
            lw = int(W * 0.42)
            ns, nl = fit_text(name, int(H * G_TITLE), lw - 60, 1)
            role = esc(g.get("role") or "")
            rs, rl = fit_text(role, int(H * G_TEXT), lw - 60, 1) if role else (0, "")
            lh = int(ns * 1.35 + (rs * 1.35 if role else 0) + 30)
            # always at the BOTTOM (TV standard); bottom-left, or bottom-right when the person stands on the left
            right = (look or {}).get("_faces") == "left"
            lx, ly = (int(W * 0.95) - lw - 8 if right else int(W * 0.05) + 8), int(H * 0.95) - lh - 8
            PANELS.append((lx, ly, lw, lh, t0 + 0.45, t1))
            fx = W + 40 if right else -lw - 40
            ev.append(f"Dialogue: 0,{ts(t0)},{ts(t1)},D,,0,0,0,,{{\\an7\\move({fx},{ly},{lx},{ly},0,450)\\c{ass_color(th['box'], 0x26)}\\fad(150,700)\\p1}}"
                      f"m 0 0 l {lw} 0 {lw} {lh} 0 {lh}{{\\p0}}")
            ev.append(f"Dialogue: 1,{ts(t0)},{ts(t1)},D,,0,0,0,,{{\\an7\\move({fx},{ly},{lx},{ly},0,450)\\c{ass_color(th['main'])}\\fad(150,700)\\p1}}"
                      f"m 0 0 l 14 0 14 {lh} 0 {lh}{{\\p0}}")
            ev.append(f"Dialogue: 2,{ts(t0 + 0.3)},{ts(t1)},G,,0,0,0,,{{\\an7\\fs{ns}\\pos({lx + 34},{ly + 14})\\fad(300,700)\\3c{box}\\4c{box}}}{typed(nl, 150, 500)}")
            if role:
                ev.append(f"Dialogue: 2,{ts(t0 + 0.6)},{ts(t1)},G,,0,0,0,,{{\\an7\\fs{rs}\\pos({lx + 34},{ly + 14 + int(ns * 1.35)})\\c{ass_color(th['main'])}\\b0\\fad(300,700)\\3c{box}\\4c{box}}}{typed(rl, 200, 700)}")
    # 📺 Dec 23 (broadcast rules): slow, simple fades everywhere (in 0.4 s, out 0.7 s) and nearly solid panels (85%)
    for a_, b_ in BROADCAST_FADES:
        ev = [e.replace(a_, b_) for e in ev]
    alpha = GLASS.get((look or {}).get("glass") or "medium", 0x66)  # 📺 the customer's box strength (frosted when not solid)
    bgr = ass_color(th["box"])[4:10]  # "&H00BBGGRR&" → BBGGRR
    for x in (0x26, 0x40, 0x48, 0x50):
        old = ass_color(th["box"], x)
        # ASS: \c takes NO alpha (an alpha byte there broke the box) — the see-through part goes in \1a
        ev = [e.replace("\\c" + old, f"\\c&H{bgr}&\\1a&H{alpha:02X}&").replace("\\3c" + old, f"\\3c&H{bgr}&")
               .replace("\\4c" + old, f"\\4c&H{bgr}&") for e in ev]
    return motion_polish(ev)


PAGE_KINDS = ("steps", "map")


def page_graphic(g, text, seconds, look, out):
    """-> (the graphic's own little film, [the second it starts])."""
    import ad_film
    end = max(1.0, seconds - 0.1)
    if g["type"] == "steps":
        items = g["items"]
        at = [say_time(text, it.get("say"), seconds, 0.6 + k * max(0.8, (seconds - 2) / max(1, len(items)))) for k, it in enumerate(items)]
        at = [min(t, max(0.5, end - 1.2 - 0.4 * (len(at) - 1 - k))) for k, t in enumerate(at)]  # (the last step is still read)
        t0 = max(0.2, min(at) - 0.6)
        part = {"type": "steps", "title": g.get("title", ""), "mark": g.get("mark"), "metal": g.get("metal"), "rows": [{"name": it["text"], "value": "", "at": round(t - t0, 2)} for it, t in zip(items, at)]}
    else:
        t0 = min(say_time(text, g.get("say"), seconds, 0.5), max(0.1, seconds - 6.5))
        part = {"type": "map", "title": g.get("title", ""), "places": g["places"], "distance": g.get("distance"), "unit": g.get("unit"), "metal": g.get("metal"), "lang": g.get("lang")}
    color = gfx_colors(look)[0]["main"]
    film = ad_film.scene_graphic(ad_film.setup_browser(sh, log), part, end - t0, {"color": color, "side": look.get("side") or "right", "glass": {"light": 0.25, "solid": 0.85}.get(look.get("glass"), 0.4)}, Path(str(out) + ".page"), look.get("_lang") or "ti")
    return film, [t0]


def add_gfx(seg, g, text, seconds, look, out, people=None):
    """📊 One screen graphic on a finished scene piece (the scene's own narration decides when each part appears).
    people = does the picture plan say there are people in this scene (True / False / None = not known)."""
    look = dict(look or {})
    bar, side0 = (g or {}).get("type") == "bar", look.get("side")
    moving = bar or (g or {}).get("type") in gfx_motion.KINDS or (g or {}).get("type") == "steps"  # 📈 Dec 25: graph, circle, counting number (no box) · 📊 Dec 26: bars, when they are big in the middle
    if moving or look.get("side") not in ("left", "right"):  # 📺 Dec 23: the panel goes on the side WITHOUT faces (never covers a person)
        try:
            fr = Path(str(out) + ".face.jpg")
            sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{min(1.0, seconds / 2):.2f}", "-i", str(seg), "-frames:v", "1", str(fr)])
            ff = face_focus(fr)
            if ff:
                look["_faces"] = "right" if (ff["left"] + ff["right"]) / 2 > 0.5 else "left"
                if look["_faces"] == "right" and (look.get("side") not in ("left", "right") or moving):
                    look["side"] = "left"
                elif moving:
                    look["side"] = "right"
        except Exception as e:
            log(f"   ⚠️ face side: {str(e)[:120]}")
    middle = moving and {"middle": True, "corner": False}.get(g.get("spot"), not look.get("_faces") and people is not True)
    if bar and not middle:  # the small bars at the side, as before
        moving = False
        look["side"] = side0 if side0 in ("left", "right") else look.get("side")
    page = None
    if (g or {}).get("type") in PAGE_KINDS:  # 🥇🗺️ Dec 27: steps with metal markers · the moving map
        try:
            page, box_starts = page_graphic(g, text, seconds, look, out)
            ev, boxes = ["page"], []
        except Exception as e:  # never lose the scene: the same words as an ordinary graphic
            log(f"⚠️ {'map' if g['type'] == 'map' else 'steps'} graphic: {str(e)[-200:]} → an ordinary one")
            g = {"type": "points", "items": g.get("items")} if g["type"] == "steps" else {"type": "place", "name": " → ".join(p["name"] for p in g.get("places") or [])[:50], "say": g.get("say")}
    if page:
        pass
    elif moving:  # 📈 nobody in the picture → big in the middle; people → the top corner away from them
        ev, box_starts = gfx_motion.events(sys.modules[__name__], g, text, seconds, look, middle=middle)
        boxes = []
    else:
        with GFX_LOCK:
            ev = gfx_events(g or {}, text, seconds, look)
            boxes, box_starts = list(PANELS), list(PANEL_STARTS)
    if not ev:
        return seg
    ass = Path(str(out) + ".ass")
    ass.write_text(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: G,%s,%d,&H00FFFFFF,&H00FFFFFF,&H20102542,&H80000000,1,0,0,0,100,100,0,0,1,3,2,7,0,0,0,1\n"
        "Style: N,%s,%d,&H00FFFFFF,&H00FFFFFF,&H20102542,&H80000000,1,0,0,0,100,100,0,0,1,4,3,7,0,0,0,1\n"
        "Style: D,%s,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n\n"
        "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n%s\n"
        % (W, H, FONT, int(H * 0.04), FONT, int(H * 0.1), FONT, "\n".join(ev)), encoding="utf-8")
    # 🐞 Dec 23 (RSF job 1223-222431-74fa41 failed: "name 'look' is not defined"): this blur + whoosh had landed in
    # add_points (the documentary points) instead of here
    # 🧊 Dec 23: frosted glass — the picture BEHIND each box is softly blurred (only while the box is there), so a lighter
    # box still keeps the words readable; solid boxes need no blur
    chain, last = [], "0:v"
    if (look.get("glass") or "medium") != "solid":
        for k, (x, y, w_, h_, t0, t1) in enumerate(boxes[:4]):
            x, y = max(0, int(x)), max(0, int(y))
            w_, h_ = max(16, min(int(w_), W - x) // 2 * 2), max(16, min(int(h_), H - y) // 2 * 2)
            chain.append(f"[{last}]split[m{k}][c{k}];[c{k}]crop={w_}:{h_}:{x}:{y},boxblur=18:2[b{k}];"
                         f"[m{k}][b{k}]overlay={x}:{y}:enable='between(t,{t0 + 0.1:.2f},{max(t0 + 0.2, t1 - 0.5):.2f})'[v{k}]")  # (gone before the box wipes out)
            last = f"v{k}"
    if not page:
        chain.append(f"[{last}]subtitles='{ass}'[vout]")
    # 🔊 Dec 23 (Fik: "the noise is not there"): a clear whoosh when EACH box arrives + soft ticks while its letters appear
    # (made here, no music license), under the voice — was one very quiet whoosh (0.22)
    # Dec 27 (Fik: "the sheeeee is loud"): deeper and softer (was lowpass 4200, 0.32)
    starts = sorted({round(t, 2) for t in box_starts} or {round(max(0.0, p[4] - 0.45), 2) for p in boxes})[:4]
    use_snd = look.get("sound") is not False and bool(starts)
    if use_snd:
        wz = Path(str(out) + ".whoosh.wav")
        sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anoisesrc=d=0.7:c=pink:a=0.7:r=48000",
            "-f", "lavfi", "-i", "aevalsrc='0.5*sin(2*PI*2600*t)*exp(-mod(t,0.06)*260)*lt(t,0.6)':s=48000:d=0.7",
            "-filter_complex", "[0:a]highpass=f=150,lowpass=f=1500,afade=t=in:d=0.2,afade=t=out:st=0.25:d=0.4,volume=0.2[w];"
            "[1:a]adelay=300,volume=0.07[k];[w][k]amix=inputs=2:duration=longest:normalize=0,aformat=channel_layouts=mono", str(wz)])
        n_s = len(starts)
        chain.append(f"[1:a]asplit={n_s}" + "".join(f"[s{k}]" for k in range(n_s)) + ";"
                     + "".join(f"[s{k}]adelay={int(t * 1000)}|{int(t * 1000)}[z{k}];" for k, t in enumerate(starts))
                     + "[0:a]" + "".join(f"[z{k}]" for k in range(n_s)) + f"amix=inputs={n_s + 1}:duration=first:normalize=0[aout]")
    if page:
        t_ = box_starts[0]
        chain.append(f"[{2 if use_snd else 1}:v]format=yuva420p,fade=t=in:st=0:d=0.35:alpha=1,setpts=PTS-STARTPTS+{t_:.3f}/TB[pg];[0:v][pg]overlay=0:0:eof_action=pass[vout]")
    try:
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(seg), *(["-i", str(wz)] if use_snd else []), *(["-i", str(page)] if page else []),
            "-filter_complex", ";".join(chain), "-map", "[vout]", "-map", "[aout]" if use_snd else "0:a?", *ENC, str(out)])
    except Exception as e:  # never lose the graphic because of the blur or the sound
        if page:
            raise
        log(f"   ⚠️ frosted box / whoosh: {str(e)[:160]} — plain graphic")
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(seg), "-vf", f"subtitles='{ass}'", *ENC, str(out)])
    return out


def segment_card(narration, seconds, out):
    """No picture and no AI video: a plain dark card (the words show as subtitles)."""
    ain, af = audio_input(narration, seconds)
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=0x16305a:s={W}x{H}:r={FPS}", *ain,
        "-filter_complex", f"[0:v]trim=0:{seconds:.3f},setsar=1[v];{af}", "-map", "[v]", "-map", "[a]", *ENC,
        "-t", f"{seconds:.3f}", str(out)])


def _rrect(w, h, r):
    """A rounded box as a subtitle-engine drawing."""
    w, h, r = int(w), int(h), int(min(r, w / 2, h / 2))
    k = int(r * 0.45)
    return (f"m {r} 0 l {w - r} 0 b {w - k} 0 {w} {k} {w} {r} l {w} {h - r} b {w} {h - k} {w - k} {h} {w - r} {h} "
            f"l {r} {h} b {k} {h} 0 {h - k} 0 {h - r} l 0 {r} b 0 {k} {k} 0 {r} 0")


def pic_size(path):
    """(width, height) of a picture or video (ffprobe), or (0, 0)."""
    try:
        o = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0", str(path)])
        w, h = o.strip().splitlines()[0].strip(",").split(",")[:2]
        return int(w), int(h)
    except Exception:
        return 0, 0


ASS_HEAD = ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\nScaledBorderAndShadow: yes\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
            "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: T,%s,60,&H00FFFFFF,&H00FFFFFF,&HA0000000,&H90000000,1,0,0,0,100,100,0,0,1,3,2,8,0,0,0,1\n"
            "Style: P,%s,60,&H00FFFFFF,&H00FFFFFF,&HFF000000,&HFF000000,1,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1\n"
            "Style: D,%s,20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n") % (W, H, FONT, FONT, FONT)


def card_words(rows, seconds, top_of, main, last=0.2):
    """The words of an opening / closing card, one under the other: each rises a little while it fades in; "line" = the
    gold line that opens from its middle. rows = [(kind, text, size, color, start)], top_of = the y of the first row."""
    ev, y, end = [], top_of, max(1.0, seconds - last)
    for kind, txt, size, color, t0 in rows:
        if kind == "line":
            lw = int(W * 0.16)
            ev.append(f"Dialogue: 1,{ts(t0)},{ts(end)},D,,0,0,0,,{{\\an7\\pos({(W - lw) // 2},{int(y)})\\c{ass_color(main)}"
                      f"\\clip({W // 2},0,{W // 2},{H})\\t(0,600,0.5,\\clip({(W - lw) // 2},0,{(W + lw) // 2},{H}))\\fad(0,500)\\p1}}"
                      f"m 0 0 l {lw} 0 {lw} 7 0 7{{\\p0}}")
            y += 7 + int(H * 0.032)
            continue
        n = txt.count("\\N") + 1
        ev.append(f"Dialogue: 2,{ts(t0)},{ts(end)},T,,0,0,0,,{{\\an8\\fs{size}\\c{ass_color(color)}{'' if kind == 'big' else chr(92) + 'b0'}"
                  f"\\move({W // 2},{int(y) + 34},{W // 2},{int(y)},0,600)\\fad(600,500)}}{txt}")
        y += size * 1.06 * n + H * 0.03
    return ev


def segment_bookend(picture, big, small, seconds, out, work, look=None):
    """🎬 Dec 17 (Fik): the film's OPENING / CLOSING card. No voice: the opening / ending music plays here.
    ✨ Dec 24 (Fik approved the new look): the picture zooms slowly behind (the closing one darker and softer), the logo
    pops in, the gold line opens, the title rises, then the small line, the sources and "channel · year" in gold.
    look = {"logo": path, "channel": "...", "sources": "...", "gfx": graphics colors, "end": closing card?}"""
    look = look or {}
    main = gfx_colors(look.get("gfx"))[0]["main"]
    esc = lambda t: re.sub(r"\s+", " ", str(t or "").replace("{", "(").replace("}", ")").replace("\\", "/")).strip()
    base = Path(str(out) + ".base.mp4")
    if picture:
        segment_from_picture(picture, None, seconds, base)
    else:
        segment_card(None, seconds, base)
    big, small, sources, channel = (esc(x) for x in (big, small, look.get("sources"), look.get("channel")))
    # 📏 everything is measured first, then the whole block sits in the middle of the screen (never over the edges)
    lg_h, lw_, lh_ = 0, 0, 0
    if look.get("logo"):
        iw, ih = pic_size(look["logo"])
        if iw and ih:
            k = min(W * 0.26 / iw, H * 0.20 / ih)
            lw_, lh_ = max(2, int(iw * k) // 2 * 2), max(2, int(ih * k) // 2 * 2)
            lg_h = lh_ + int(H * 0.035)
    scale = 1.0
    for _ in range(8):  # smaller letters until everything fits
        rows, room = [], 0.0
        fast = min(1.0, seconds / 5.0)
        if big:
            z, t = fit_text(big, int(H * 0.115 * scale), W - 300, 2)
            rows.append(("big", t, z, "#FFFFFF", 0.7 * fast))
        if big and (small or sources or channel):
            rows.append(("line", "", 0, main, 0.4 * fast))
        if small:
            z, t = fit_text(small, int(H * 0.052 * scale), W - 360, 5)
            rows.append(("small", t, z, "#F1F5FB", 1.0 * fast))
        if sources:
            z, t = fit_text(sources, int(H * 0.042 * scale), W - 420, 4)
            rows.append(("small", t, z, "#D5DEEA", 1.3 * fast))
        if channel:
            z, t = fit_text(channel, int(H * 0.046 * scale), W - 420, 1)
            rows.append(("small", t, z, main, 1.4 * fast))
        room = lg_h + sum(7 + H * 0.032 if k == "line" else z * 1.06 * (t.count("\\N") + 1) + H * 0.03 for k, t, z, c, t0 in rows)
        if room <= H * 0.82:
            break
        scale *= 0.88
    top = max(H * 0.06, (H - room) / 2)
    ass = Path(str(out) + ".ass")
    ass.write_text(ASS_HEAD + "\n".join(card_words(rows, seconds, top + lg_h, main)) + "\n", encoding="utf-8")
    dark = 0.5 if look.get("end") else 0.62
    vf = f"[0:v]{'gblur=sigma=9,' if look.get('end') and picture else ''}colorchannelmixer=rr={dark}:gg={dark}:bb={dark}[b0]"
    inputs, last = ["-i", str(base)], "[b0]"
    if lg_h:  # the logo pops in: grows a little too big, then settles
        inputs += ["-loop", "1", "-r", str(FPS), "-t", f"{seconds:.3f}", "-i", str(look["logo"])]
        z = "(if(lt(t,0.35),0.3+0.8*t/0.35,if(lt(t,0.55),1.1-0.1*(t-0.35)/0.2,1)))"
        vf += (f";[1:v]format=rgba,scale=w='max(2,trunc({lw_}*{z}/2)*2)':h='max(2,trunc({lh_}*{z}/2)*2)':eval=frame,"
               f"fade=t=in:st=0:d=0.3:alpha=1,fade=t=out:st={max(0.1, seconds - 0.7):.3f}:d=0.5:alpha=1[lg];"
               f"{last}[lg]overlay=x='(W-w)/2':y='{int(top + lh_ / 2)}-h/2':eval=frame:eof_action=pass[b1]")
        last = "[b1]"
    vf += (f";{last}subtitles='{ass}',fade=t=in:st=0:d={0.5 * fast:.2f},fade=t=out:st={max(0.0, seconds - 0.6):.3f}:d=0.6[v]")
    sh(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", vf, "-map", "[v]", "-map", "0:a?", *ENC,
        "-t", f"{seconds:.3f}", str(out)])


def segment_logo_card(logo, name, narration, seconds, out, gfx=None):
    """The saved (spoken) intro / outro: the logo pops in on a dark card, the gold line opens, the channel name rises."""
    main = gfx_colors(gfx)[0]["main"]
    ain, af = audio_input(narration, seconds)
    inputs = ["-f", "lavfi", "-i", f"color=c=0x0b1a33:s={W}x{H}:r={FPS}"]
    vf = f"[0:v]trim=0:{seconds:.3f},setsar=1[bg]"
    last = "[bg]"
    clean = re.sub(r"\s+", " ", str(name or "").replace("{", "(").replace("}", ")").replace("\\", "/")).strip()
    iw, ih = pic_size(logo) if logo else (0, 0)
    mid = H / 2
    if iw and ih:
        k = min(W * 0.5 / iw, H * 0.42 / ih)
        lw_, lh_ = max(2, int(iw * k) // 2 * 2), max(2, int(ih * k) // 2 * 2)
        mid = H / 2 - (H * 0.08 if clean else 0)
        inputs += ["-loop", "1", "-r", str(FPS), "-t", f"{seconds:.3f}", "-i", str(logo)]
        z = "(if(lt(t,0.35),0.3+0.8*t/0.35,if(lt(t,0.55),1.1-0.1*(t-0.35)/0.2,1)))"
        vf += (f";[2:v]format=rgba,scale=w='max(2,trunc({lw_}*{z}/2)*2)':h='max(2,trunc({lh_}*{z}/2)*2)':eval=frame,"
               f"fade=t=in:st=0:d=0.3:alpha=1[lg];[bg][lg]overlay=x='(W-w)/2':y='{int(mid)}-h/2':eval=frame:eof_action=pass[v1]")
        last = "[v1]"
        mid += lh_ / 2 + H * 0.05
    if clean:
        # the name goes through the subtitle engine (libass): it picks a font per letter, so Tigrinya + English mix fine
        z, t = fit_text(clean, int(H * (0.06 if logo else 0.1)), W - 300, 2)
        ass = Path(str(out) + ".ass")
        ass.write_text(ASS_HEAD + "\n".join(card_words([("line", "", 0, main, 0.4), ("big", t, z, "#FFFFFF", 0.6)], seconds + 1, mid, main)) + "\n",
                       encoding="utf-8")
        vf += f";{last}subtitles='{ass}'[v2]"
        last = "[v2]"
    vf += f";{last}fade=t=in:st=0:d=0.4,fade=t=out:st={max(0.0, seconds - 0.6):.3f}:d=0.6[v]"
    # input order: 0 = background, 1 = voice (from audio_input), 2 = logo
    sh(["ffmpeg", "-y", "-loglevel", "error", inputs[0], inputs[1], inputs[2], inputs[3], *ain, *inputs[4:],
        "-filter_complex", f"{vf};{af}", "-map", "[v]", "-map", "[a]", *ENC, "-t", f"{seconds:.3f}", str(out)])


OWN_CLIP_MAX = 60.0  # seconds (a longer one: its first minute — the page says so)


def segment_own_clip(src, seconds, out):
    """📼 Dec 24 (Fik: YouTubers bring their own intro): the customer's own intro / outro VIDEO, as it is — fitted to our
    frame (never stretched or cut: soft bars when the shape differs), with its own sound at a normal level."""
    has_audio = bool(sh(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", str(src)]).strip())
    vf = (f"[0:v]fps={FPS},split[a0][b0];[a0]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=30,"
          f"colorchannelmixer=rr=0.5:gg=0.5:bb=0.5[bg];[b0]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
          f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,tpad=stop_mode=clone:stop_duration=1,trim=0:{seconds:.3f},setpts=PTS-STARTPTS[v]")
    if has_audio:
        ain, af = [], (f"[0:a:0]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-18:TP=-2:LRA=11,aresample=48000,apad,atrim=0:{seconds:.3f},"
                       f"afade=t=out:st={max(0.0, seconds - 0.25):.3f}:d=0.25,asetpts=PTS-STARTPTS[a]")
    else:
        ain, af = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"], f"[1:a]atrim=0:{seconds:.3f}[a]"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), *ain, "-filter_complex", f"{vf};{af}", "-map", "[v]", "-map", "[a]",
        *ENC, "-t", f"{seconds:.3f}", str(out)])


# ---------- 🔔 Dec 24 (Fik): the small "Subscribe" graphic ----------
SUB_WORDS = {"en": ("Subscribe", "Subscribed"), "ti": ("ሰብስክራይብ ግበሩ", "የቐንየልና"), "am": ("ሰብስክራይብ ያድርጉ", "እናመሰግናለን"),
             "so": ("Subscribe dheh", "Mahadsanid"), "sw": ("Subscribe", "Asante")}  # (ti: approved by Fik)
SUB_SECONDS = 6.0
SUB_CLICK = 1.9
NO_SUB_WORDS = ("ሞት", "ሞተ", "ሞቱ", "ሞይት", "ሞይቶ", "ቀተለ", "ቀቲሎ", "ቅትለ", "ቅቱላ", "ቀተልቲ", "ተቐቲ", "ተቀቲ", "ህልቂት", "ጃምላ", "ሬሳ", "መቓብር", "ዓሌታዊ ምጽናት", "ምጽናት",
                "ዓመጽ", "ጥሜት", "ሓዘን", "ብኽያት", "ገደለ", "ገደሉ", "ግድያ", "ጭፍጨፋ", "ሙታን",
                "kill", "massacre", "dead", "death", "died", "genocid", "murder", "corpse", "funeral", "famine", "rape", "mourn",
                "dhimasho", "dilay", "kifo", "waliuawa", "mauaji")


def sad_scene(sc):
    words = (str(sc.get("text") or "") + " " + str(sc.get("sub") or "")).lower()
    return sc.get("mood") == "sad" or any(w in words for w in NO_SUB_WORDS)


def subscribe_times(scenes, dur):
    """🔔 Dec 25 (Fik: "it only showed up one time"): under 3 minutes once, under 8 twice, longer three times — near the start,
    in the middle and near the end. Each one follows the same rules (never on a card, a sad scene or a name strip)."""
    total, first = sum(dur), subscribe_at(scenes, dur)
    out = [] if first is None else [first]
    for part in () if total < 180 else (0.6,) if total < 480 else (0.5, 0.88):
        t = subscribe_at(scenes, dur, goal=total * part, near=total * 0.12)
        if t is not None and all(abs(t - x) > 45 for x in out):
            out.append(t)
    return sorted(out)


def subscribe_at(scenes, dur, goal=None, near=None):
    """When the Subscribe graphic comes in: about 20 s into the video, never over a card, a sad / death scene or another
    graphic at the bottom left; when the whole story is sad, on the closing card. None = nowhere good."""
    spans, t = [], 0.0
    for sc, d in zip(scenes, dur):
        spans.append((t, t + d, sc))
        t += d
    total, best = t, None
    if total < SUB_SECONDS + 4:
        return None
    later = goal is not None
    goal = goal if later else min(20.0, total * 0.35)
    k = 2.0
    while k + SUB_SECONDS <= total - 0.5:
        over = [sc for a, b, sc in spans if a < k + SUB_SECONDS and b > k]
        if not any((sc.get("card") and sc["card"] != "sting") or sad_scene(sc) or (sc.get("gfx") or {}).get("type") == "lower" for sc in over):
            score = abs(k - goal) + (12 if any(sc.get("gfx") for sc in over) else 0) + (15 if any(sc.get("card") for sc in over) else 0)  # (the 1.5 s news break: only when nothing better)
            if (abs(k - goal) <= near if later else k <= max(60.0, total * 0.6)) and (best is None or score < best[0]):
                best = (score, k)
        k += 0.5
    if best:
        return round(best[1], 2)
    if later:
        return None
    for a, b, sc in reversed(spans):
        if sc.get("card") in ("end", "logo") and a > total / 2 and b - a >= SUB_SECONDS - 1.5:
            return round(max(a + 0.4, b - SUB_SECONDS - 0.3), 2)
    return None


def subscribe_events(spec, t0):
    """The graphic's lines for the subtitle engine + its box (x, y, w, h). spec = {"lang", "channel", "side", "gfx"}."""
    th = gfx_colors(spec.get("gfx"))[0]
    ask, done = SUB_WORDS.get(spec.get("lang"), SUB_WORDS["en"])
    name = re.sub(r"\s+", " ", str(spec.get("channel") or "").replace("{", "(").replace("}", ")").replace("\\", "/")).strip()[:40]
    t1, pad, bs = t0 + SUB_SECONDS, 26, int(H * 0.043)
    wide = lambda t, z: sum(z * (0.6 if "\u1200" <= ch <= "\u139f" else 0.24 if ch == " " else 0.55) for ch in t)  # (as this font really is)
    bw, bh = int(max(wide(ask, bs), wide(done, bs)) + 72), int(bs * 1.5)
    bell = int(bh * 0.8)
    w = max(bw + bell + pad * 3, int(W * 0.17))
    ns = nl = 0
    if name:
        ns, nl = int(H * 0.042), name
        while ns > 20 and wide(name, ns) > W * 0.24:
            ns -= 1
        w = max(w, int(wide(name, ns)) + pad * 2)
    nh = int(ns * 1.25) if name else 0
    h = 8 + pad + nh + bh + pad - 4
    x = int(W * 0.95) - w if spec.get("side") == "right" else int(W * 0.05)
    y = H - int(H * 0.115) - h
    off = x + w if spec.get("side") == "right" else x  # it wipes in from its own side of the screen
    full, gone = f"\\clip({x},{y},{x + w},{y + h})", f"\\clip({off},{y},{off},{y + h})"

    def wipe(a, b):  # (a, b) = the line's own start / end: only the parts there at the start or the end wipe
        out = ""
        if a <= t0 + 0.01:
            out += gone + f"\\t(0,450,0.5,{full})"
        else:
            out += full
        if b >= t1 - 0.01:
            d = int((b - a) * 1000)
            out += f"\\t({d - 420},{d},1.8,{gone})"
        return out

    ev = []
    add = lambda layer, a, b, st, tags, body: ev.append(f"Dialogue: {layer},{ts(a)},{ts(b)},{st},,0,0,0,,{{{tags}{wipe(a, b)}}}{body}")
    add(0, t0, t1, "D", f"\\an7\\pos({x},{y})\\c{ass_color(th['box'])}\\1a&H80&\\p1", _rrect(w, h, 12))
    add(1, t0, t1, "D", f"\\an7\\pos({x},{y})\\c{ass_color(th['main'])}\\p1", f"m 0 0 l {w} 0 {w} 7 0 7")
    if name:
        add(2, t0, t1, "P", f"\\an7\\fs{ns}\\pos({x + pad},{y + 7 + pad - 10})", nl)
    bx, by = x + pad, y + 8 + pad - 4 + nh
    cx, cy, tc = bx + bw / 2, by + bh / 2, t0 + SUB_CLICK
    press = int((SUB_CLICK - 0.1) * 1000)
    # the red button (our own flat design) — pressed in when the cursor clicks — then the calm "done" button
    # (drawings and letters are both centered on the button, so they shrink around the same point)
    add(2, t0, tc + 0.1, "D", f"\\an5\\pos({cx:.0f},{cy:.0f})\\c{ass_color('#E02B2B')}\\t({press},{press + 100},\\fscx93\\fscy93)\\p1", _rrect(bw, bh, bh / 2))
    add(3, t0, tc + 0.1, "P", f"\\an5\\fs{bs}\\pos({cx:.0f},{cy:.0f})\\t({press},{press + 100},\\fscx93\\fscy93)", ask)
    add(2, tc + 0.1, t1, "D", f"\\an5\\pos({cx:.0f},{cy:.0f})\\c{ass_color('#EEF2F7')}\\fscx93\\fscy93\\t(0,160,\\fscx100\\fscy100)\\p1", _rrect(bw, bh, bh / 2))
    add(3, tc + 0.1, t1, "P", f"\\an5\\fs{bs}\\c{ass_color('#102542')}\\pos({cx:.0f},{cy:.0f})", done)
    # the bell: white, turns gold and rings after the click
    b = bell / 100.0
    pts = lambda *v: " ".join(str(int(n * b)) for n in v)
    shape = (f"m {pts(50, 6)} b {pts(56, 6, 58, 11, 57, 15)} b {pts(74, 19, 80, 34, 80, 50)} b {pts(80, 66, 84, 70, 92, 78)} l {pts(8, 78)} "
             f"b {pts(16, 70, 20, 66, 20, 50)} b {pts(20, 34, 26, 19, 43, 15)} b {pts(42, 11, 44, 6, 50, 6)} "
             f"m {pts(38, 83)} l {pts(62, 83)} b {pts(61, 97, 39, 97, 38, 83)}")
    lx, ly = x + w - pad - bell, by + (bh - bell) // 2
    org = f"\\org({lx + bell // 2},{ly + int(6 * b)})"
    add(2, t0, tc + 0.3, "D", f"\\an7\\pos({lx},{ly})\\c&HFFFFFF&\\p1", shape)
    ring, ms = "", 0
    for deg in (18, -16, 14, -12, 9, -6, 3, 0):
        ring += f"\\t({ms},{ms + 130},\\frz{deg})"
        ms += 130
    add(2, tc + 0.3, t1, "D", f"\\an7\\pos({lx},{ly})\\c{ass_color(th['main'])}{org}{ring}\\p1", shape)
    # the cursor: comes from below, clicks, leaves
    arrow = "m 0 0 l 0 44 l 11 34 l 19 52 l 27 48 l 19 31 l 34 31"
    ax, ay = int(bx + bw * 0.62), int(by + bh * 0.45)
    ev.append(f"Dialogue: 5,{ts(t0 + 0.7)},{ts(tc + 0.9)},D,,0,0,0,,{{\\an7\\move({ax + 130},{ay + 150},{ax},{ay},0,850)\\bord3\\3c{ass_color('#102542')}\\fad(150,250)"
              f"\\t({press - 700},{press - 600},\\fscx82\\fscy82)\\t({press - 600},{press - 480},\\fscx100\\fscy100)\\p1}}{arrow}")
    return ev, (x, y, w, h)


def subscribe_sound(out):
    """A soft click and a small bell (made here: no sound license needed)."""
    d = SUB_SECONDS
    c, r = SUB_CLICK, SUB_CLICK + 0.35
    bell = "+".join(f"{a}*sin(2*PI*{f}*(t-{r}))*exp(-(t-{r})*{k})" for a, f, k in ((0.5, 1568, 4), (0.3, 2637, 6), (0.15, 3951, 9)))
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
        f"aevalsrc='gte(t,{c})*lt(t,{c}+0.05)*0.35*sin(2*PI*1900*(t-{c}))*exp(-(t-{c})*130)+gte(t,{r})*0.13*({bell})':s=48000:d={d}",
        "-af", "aformat=channel_layouts=stereo", str(out)])


# 🎚️ how each style is read (Fik, Dec 8): news steady · documentary slower and calmer with longer pauses ·
# story with more feeling · ad a little faster. "pad" = quiet after each scene's voice.
# Dec 13 (Fik: "a bit faster and lively, break after periods and commas") — for EVERY kind at once:
# speed = gentle tempo-up that keeps the pitch; comma = short pause at ፣ , ፤ ; gap = pause after ። ? !
STYLE_TUNE = {
    "news": {"cfg_add": 0.05, "temp_add": 0.0, "emo_add": 0.1, "gap": 0.45, "comma": 0.2, "speed": 1.1, "pad": 0.4},
    "docu": {"cfg_add": -0.1, "temp_add": -0.05, "emo_add": 0.0, "gap": 0.6, "comma": 0.25, "speed": 1.05, "pad": 0.9},
    "movie": {"cfg_add": 0.0, "temp_add": 0.05, "emo_add": 0.2, "gap": 0.5, "comma": 0.22, "speed": 1.08, "pad": 0.6},
    "ad": {"cfg_add": 0.15, "temp_add": 0.0, "emo_add": 0.25, "gap": 0.35, "comma": 0.15, "speed": 1.12, "pad": 0.3},
    "anim": {"cfg_add": 0.05, "temp_add": 0.05, "emo_add": 0.25, "gap": 0.5, "comma": 0.22, "speed": 1.05, "pad": 0.6},
}
# 🌬️ Dec 30 (Fik compared two narrators; only the length of their stops was measured, no recording is used): run = longest part in letters read in
# one breath (docu ~5 s, storytelling ~3.5 s), long = the wait after a question or "!". The lines above are the snapshot:
# deploy/pauses.sh old brings them back without a deploy (config/pauses.json).
NEW_PAUSES = {"docu": {"comma": 0.35, "gap": 0.6, "run": 40}, "movie": {"comma": 0.4, "gap": 0.65, "run": 27, "long": 1.2}}


def pauses_switch():
    try:
        return "old" if (Jobs(BUCKET, "studio/").get("studio/config/pauses.json", {}) or {}).get("pauses") == "old" else "new"
    except Exception as e:
        log(f"⚠️ pauses switch: {str(e)[:120]}")
        return "new"


def style_tune(style):
    """The pace and the stops of a kind of video, new or the snapshot."""
    t = STYLE_TUNE.get(style, STYLE_TUNE["news"])
    style = style or "docu"  # 🎙️ Voice only has no kind of video: it breathes like the documentary
    return {**t, **NEW_PAUSES[style]} if style in NEW_PAUSES and pauses_switch() == "new" else t


def other_pauses(it):
    """The same voice part with the other stops (snapshot ↔ new): an edit keeps a voice that was read before the switch. None = this kind has only one way."""
    t = it.get("tune") or {}
    for style, new in NEW_PAUSES.items():
        old = {k: STYLE_TUNE[style][k] for k in ("comma", "gap")}
        for a, b in ((new, old), (old, new)):
            if t.get("pad") == STYLE_TUNE[style]["pad"] and {k: t.get(k) for k in ("comma", "gap", "run", "long") if t.get(k) is not None} == a:
                return {**it, "tune": {**{k: v for k, v in t.items() if k not in a}, **b}}
    return None


# 🎨 Animation (Dec 13): every scene's picture moves in a cartoon way
ANIM_LOOK = ("2D cartoon animation, smooth playful character movement, bright friendly colors, "
             "children's animated film style")
GENTLE = ("Very gentle, minimal motion: only a slow camera push-in, soft light and a little natural movement "
          "(leaves, breathing, blinking). Every character and animal keeps exactly the same shape, colors and kind as in "
          "the picture; nothing transforms.")
NARRATED = ", the characters do not talk, mouths closed, a narrator tells the story, original characters only"
# 🎥 Dec 22: real movement of the subject in every AI clip (not only a camera drift)
MOVES_ALIVE = ("Clear, natural, continuous movement of the main subject during the whole clip: vehicles drive along "
               "their road or track, people walk and use their hands, animals move, water flows and waves roll, smoke "
               "and steam drift, leaves and cloth sway in the wind. ")


def motion_words(sc):
    """The movement line of one AI clip: the planner's what_moves when there is one, else the general one."""
    w = re.sub(r"\s+", " ", str(sc.get("what_moves") or "")).strip().rstrip(".")
    return (f"Movement: {w}, clearly visible during the whole clip. " if w else "") + MOVES_ALIVE
STING_SECONDS = 1.5


# 👩 Dec 21 (Fik): our 3 voices Hana, Zuri, Ayana. The customer picks the GIRL, the kind of video picks the STYLE
# (no style box): news → news card · ads + kids animation → lively · documentary, movie, series, story, voice → story.
NEW_VOICES = ("w1", "w2", "w3", "w4", "w5", "m1", "m2", "m3", "m4", "m5")  # 🎙️ Dec 27: 5 women + 5 men, invented people (cards by deploy/voices_all.sh)
GIRLS = ("hana", "zuri", "ayana", "liban", "dawit", "omari") + NEW_VOICES  # 👨 Dec 23: + the 3 men (Tigrinya)
STYLE_CARD = {"news": "news", "ad": "lively", "anim": "lively"}


def voice_card(job):
    """The voice card to read with: a girl → her card in this kind's style; an older voice id → itself."""
    v = job.get("voice") or "studio_same"  # (the API always sends one now; very old jobs had no voice field)
    return f"jb_{STYLE_CARD.get(job.get('style'), 'story')}_{v}" if v in GIRLS else v


def voice_items(job, items):
    """Adds the girl's card + a back-up (her story card) to every voice item."""
    card = voice_card(job)
    fb = f"jb_story_{job.get('voice')}" if job.get("voice") in GIRLS else None
    if job.get("voice") in NEW_VOICES:  # 🎵 Dec 27 (Fik: "better in terms of speed, rhythm"): read exactly the way he heard and chose it; only the customer's own 🎚️ speed counts, the pauses stay
        items = [{**it, "tune": {**(it.get("tune") or {}), "cfg_add": 0, "temp_add": 0, "emo_add": 0, "speed": min(1.3, max(0.8, float(job.get("speed") or 1)))}} for it in items]
    return [{**it, "voice": card, **({"fallback": fb} if fb and fb != card else {})} for it in items]


def with_speed(tune, job):
    """🎚️ The creator's speed choice (0.9 slower … 1.2 fastest) on top of the style's own pace."""
    t = {**tune, "speed": round(min(1.3, max(0.8, tune.get("speed", 1.0) * float(job.get("speed") or 1.0))), 3)}
    if job.get("comma_mode") in ("split", "whole", "hint"):  # 🧪 owner A/B test of comma pauses (voice_try.sh)
        t["comma_mode"] = job["comma_mode"]
    return t


def segment_sting(logo, name, out):
    """📺 The 1.5-second break between news stories: the logo fades in on the dark card, a light bar sweeps across,
    a soft "whoosh" we make ourselves (filtered noise — no music rights needed). No voice."""
    d = STING_SECONDS
    inputs = ["-f", "lavfi", "-i", f"color=c=0x0b1a33:s={W}x{H}:r={FPS}",
              "-f", "lavfi", "-i", f"anoisesrc=d={d}:c=pink:a=0.6:r=48000",
              "-f", "lavfi", "-i", f"color=c=white@0.18:s=180x{H}:r={FPS},format=rgba"]
    vf = (f"[0:v]trim=0:{d},setsar=1[bg];[2:v]trim=0:{d}[bar];"
          f"[bg][bar]overlay=x='-180+t*({W}+180)/{d}':y=0:shortest=1[v0]")
    last = "[v0]"
    if logo:
        inputs += ["-loop", "1", "-i", str(logo)]
        vf += (f";[3:v]scale={int(W * 0.36)}:{int(H * 0.3)}:force_original_aspect_ratio=decrease,format=rgba,"
               f"fade=t=in:st=0:d=0.35:alpha=1,fade=t=out:st={d - 0.35}:d=0.35:alpha=1,trim=0:{d}[lg];"
               f"{last}[lg]overlay=(W-w)/2:(H-h)/2:shortest=1[v1]")
        last = "[v1]"
    elif name:
        vf += f";{last}" + ass_filter(name, out, size=int(56 * S), align=5, margin=0) + "[v1]"
        last = "[v1]"
    af = (f"[1:a]highpass=f=1200,lowpass=f=7000,afade=t=in:st=0:d=0.45,afade=t=out:st=0.55:d={d - 0.55},"
          f"volume=0.22,aformat=channel_layouts=stereo,atrim=0:{d}[a]")
    sh(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", f"{vf};{last}fade=t=in:st=0:d=0.15[v];{af}",
        "-map", "[v]", "-map", "[a]", *ENC, "-t", f"{d:.3f}", str(out)])


def text_width(text, size):
    """📏 Dec 18: about how wide a line is in pixels (Ge'ez letters are about square, Latin letters narrower)."""
    w = 0.0
    for ch in str(text):
        w += size * (0.95 if "\u1200" <= ch <= "\u139f" or "\u2d80" <= ch <= "\u2ddf" else 0.33 if ch == " " else 0.58)
    return w


def wrap_lines(text, size, width):
    """Break text into lines that fit `width` pixels (at word spaces)."""
    lines, cur = [], ""
    for word in str(text).split():
        nxt = (cur + " " + word).strip()
        if cur and text_width(nxt, size) > width:
            lines.append(cur)
            cur = word
        else:
            cur = nxt
    if cur:
        lines.append(cur)
    return lines or [""]


def fit_text(text, size, width, max_lines):
    """📏 Dec 18 (Fik: "text cutting out"): the biggest size (at most `size`, at least half) at which the text fits in
    `max_lines` lines of `width` pixels — and the lines themselves (joined with \\N for the subtitle engine)."""
    s_ = float(size)
    while True:
        lines = wrap_lines(text, s_, width)
        if (len(lines) <= max_lines and all(text_width(l, s_) <= width for l in lines)) or s_ <= size * 0.5:
            return int(s_), "\\N".join(lines)
        s_ *= 0.92


def ass_filter(text, near, size=30, align=7, margin=40, start=0.0, end=None, box=True):
    """Text drawn with the subtitle engine (picks a font per letter: Tigrinya + English mix fine)."""
    ass = Path(str(near) + f".{abs(hash(text)) % 10**8}.ass")
    clean = str(text).replace("{", "(").replace("}", ")").replace("\n", " ")
    size, clean = fit_text(clean, size, W - 2 * margin - 40, 2)  # 📏 never past the edge
    t0 = f"0:00:{start:05.2f}"
    t1 = "9:00:00.00" if end is None else f"0:00:{end:05.2f}"
    fade = "{\\fad(250,300)}" if end is not None else ""
    ass.write_text(
        "[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
        "Style: S,%s,%d,&H00FFFFFF,&H602A1405,1,%d,%d,0,%d,%d,%d,%d\n\n[Events]\n"
        "Format: Layer, Start, End, Style, Text\nDialogue: 0,%s,%s,S,%s%s\n"
        % (W, H, FONT, size, 3 if box else 1, 10 if box else 0, align, margin, margin, margin, t0, t1, fade, clean),
        encoding="utf-8")
    return f"subtitles='{ass}'"


def add_headline(seg, label, out):
    """The story's headline at the top left for its first 5 seconds ("2/4 · Weather in Asmara")."""
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(seg), "-vf", ass_filter(label, out, size=int(H * G_TITLE), align=7, margin=int(36 * S),
        start=0.3, end=5.0), *ENC, str(out)])


def srt_time(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def balanced_pieces(words, max_words=10, width=2 * 300, size=20):
    """Words -> the fewest subtitle pieces that each fit 2 lines, of nearly equal length (a break after "፡ , ." is
    preferred when it is close to the middle)."""
    n = 1
    while True:
        cut, k = [], 0
        for i in range(n):
            take = round((len(words) - k) / (n - i))
            j = k + take
            for d in (0, -1, 1):  # a nearby punctuation mark is a nicer place to break
                jj = j + d
                if i < n - 1 and k < jj < len(words) and re.search(r"[፡፣፤,.;:!?።]$", words[jj - 1]):
                    j = jj
                    break
            cut.append(" ".join(words[k:j]))
            k = j
        if all(len(c.split()) <= max_words and text_width(c, size) <= width for c in cut) or n >= len(words):
            return [c for c in cut if c]
        n += 1


def make_srt(scenes, durations, mode="spoken"):
    """Subtitles: each scene's words in short pieces spread over its time.
    🔤 Dec 15 (Fik: Tigrinya voice, English subtitles for the church screen): mode "spoken" = the spoken words,
    "en" = the scene's English line ("sub"), "both" = the spoken words with the English under them."""
    lines, t, n = [], 0.0, 1
    for k_, (sc, d) in enumerate(zip(scenes, durations)):
        full_d, d = d, max(1.0, d - PADS.get(k_, 0.0))  # 🎵 no subtitle during a music breath
        spoken = (sc.get("text") or "").split()
        english = (sc.get("sub") or "").split()
        words = english if mode == "en" and english else spoken
        if words:
            # 🔤 Dec 20 (Fik: "the text keeps cutting off" — a 7-word line showed 6 words, then ONE word alone, e.g.
            # "ኣፍልቢ።" / "ድማ ተረፉ።"): the fewest pieces that fit (≤ 10 words, ≤ 2 lines each), cut into EVEN parts,
            # so a short sentence stays whole and a long one splits in the middle, never leaving a word alone
            pieces = balanced_pieces(words)
            if mode == "both" and english and len(spoken) == len(words):
                per = math.ceil(len(english) / len(pieces))  # the English cut into as many pieces, one under each
                pieces = [p + "\n" + " ".join(english[k * per:(k + 1) * per]) for k, p in enumerate(pieces)]
            step = d / len(pieces)
            for k, p in enumerate(pieces):
                a, b = t + k * step, t + (k + 1) * step - 0.05
                lines.append(f"{n}\n{srt_time(a)} --> {srt_time(b)}\n{p}\n")
                n += 1
        t += full_d
    return "\n".join(lines)


def cues_split(srt, a, b):
    """The subtitle lines that are on the screen between a and b, and the others: (inside, outside)."""
    sec = lambda x: int(x[:2]) * 3600 + int(x[3:5]) * 60 + int(x[6:8]) + int(x[9:12]) / 1000
    inside, outside = [], []
    for block in re.split(r"\n\s*\n", srt.strip()):
        m = re.search(r"(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})", block)
        if m:
            (inside if sec(m.group(1)) < b and sec(m.group(2)) > a else outside).append(block)
    return "\n\n".join(inside), "\n\n".join(outside)


def assemble(segments, srt, logo, out, work, shift_subs=False, hide_logo=(), sub=None, ai_at=(), credits=(), straps=()):
    """Join the scenes, then put the logo in the corner and the subtitles at the bottom.
    hide_logo = [(from, to)]: no corner logo there (the opening / closing cards show the big one).
    🔔 sub = the Subscribe graphic {"at": [seconds], "lang", "channel", "side", "gfx"} — subtitles move beside it while it is there."""
    lst = work / "segments.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segments))
    joined = work / "joined.mp4"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    # every Studio video carries a small "Made with AI" mark (our promise on the website and in the terms)
    filters, inputs = [f"[0:v]drawtext=font='DejaVu Sans':text='Made with AI · HehuLab':fontsize={int(18 * S)}:fontcolor=white@0.85:"
                       f"box=1:boxcolor=black@0.35:boxborderw={int(8 * S)}:x=w-tw-{int(24 * S)}:y=h-th-{int(20 * S)}[vm]"], ["-i", str(joined)]
    v, audio, n_in = "[vm]", ["-map", "0:a", "-c:a", "copy"], 1
    if ai_at:  # 🤖 Dec 25: news with an AI picture says so while it shows (just above the small mark)
        when = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in ai_at)
        filters.append(f"[vm]drawtext=font='DejaVu Sans':text='AI illustration':fontsize={int(22 * S)}:fontcolor=white:box=1:boxcolor=black@0.55:"
                       f"boxborderw={int(9 * S)}:x=w-tw-{int(24 * S)}:y=h-th-{int(62 * S)}:enable='{when}'[vi]")
        v = "[vi]"
    geez = [(x, y, w) for x, y, w in credits if re.search(r"[\u1200-\u139f]", w)]  # 🔤 Dec 31: Ge'ez letters + "3D" need two fonts: the subtitle program does that
    if geez:
        f = work / "marks.srt"
        f.write_text("\n\n".join(f"{k + 1}\n{srt_time(max(0, x))} --> {srt_time(y)}\n{w}" for k, (x, y, w) in enumerate(geez)) + "\n", encoding="utf-8")
        filters.append(f"{v}subtitles={f}:force_style='FontName={FONT},FontSize=9.5,PrimaryColour=&H10FFFFFF,OutlineColour=&H8C000000,BorderStyle=3,Outline=1.5,Shadow=0,Alignment=3,MarginR=8,MarginV=23'[vg]")
        v = "[vg]"
    byword = {}  # (one drawing per text: a film with 60 marks is not 60 filters)
    for x, y, w in credits:
        if (x, y, w) not in geez:
            byword.setdefault(w, []).append((x, y))
    for k, (words, when_) in enumerate(byword.items()):
        shown = "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in when_)
        # 🎞️ Dec 27: whose real clip this is, while it shows (the same place)
        f = work / f"credit{k}.txt"
        f.write_text(words, encoding="utf-8")
        filters.append(f"{v}drawtext=font='DejaVu Sans':textfile='{f}':expansion=none:fontsize={int(18 * S)}:fontcolor=white@0.9:box=1:boxcolor=black@0.45:"
                       f"boxborderw={int(8 * S)}:x=w-tw-{int(24 * S)}:y=h-th-{int(58 * S)}:enable='{shown}'[vc{k}]")
        v = f"[vc{k}]"
    box = None
    if sub:
        bells, ev = [float(t) for t in (sub["at"] if isinstance(sub["at"], (list, tuple)) else [sub["at"]])], []
        for t in bells:
            e_, box = subscribe_events(sub, t)
            ev += e_
        sass = work / "subscribe.ass"
        sass.write_text(ASS_HEAD + "\n".join(ev) + "\n", encoding="utf-8")
    if srt:
        def style(left=24, right=24):  # 📏 a safe frame left and right (384-wide grid)
            return (f"FontName={FONT},FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,BorderStyle=3,Outline=1,Shadow=0,"
                    f"MarginV=28,MarginL={left},MarginR={right},WrapStyle=0")
        left = 90 if shift_subs else 24  # the presenter's corner box is at the bottom left: keep the subtitles to its right (90 = about a quarter)
        up = []  # 🏷️ Dec 27: while a name strip is at the bottom, the subtitles stand above it
        for a_, b_ in straps:
            n_, srt = cues_split(srt, a_, b_)
            up.append(n_)
        up = "\n\n".join(x for x in up if x)
        parts = [(srt, style(left))]
        if box:  # 🔔 the lines shown together with the Subscribe graphic keep beside it
            near, far = [], srt
            for t in bells:
                n_, far = cues_split(far, t, t + SUB_SECONDS)
                near.append(n_)
            near = "\n\n".join(x for x in near if x)
            beside = (style(left, int((W - box[0] + 24) / W * 384)) if sub.get("side") == "right"
                      else style(max(left, int((box[0] + box[2] + 24) / W * 384))))
            parts = [(far, style(left)), (near, beside)]
        for k, (words, st) in enumerate(p for p in parts + [(up, style(left).replace("MarginV=28", "MarginV=68"))] if p[0]):
            f = work / f"subs{k or ''}.srt"
            f.write_text(words + "\n", encoding="utf-8")
            filters.append(f"{v}subtitles={f}:force_style='{st}'[vs{k}]")
            v = f"[vs{k}]"
    if sub:
        x, y, w_, h_ = (int(n) // 2 * 2 for n in box)
        when = "+".join(f"between(t,{t + 0.4:.2f},{t + SUB_SECONDS - 0.4:.2f})" for t in bells)
        filters.append(f"{v}split[u0][u1];[u1]crop={w_}:{h_}:{x}:{y},boxblur=16:2[u2];"
                       f"[u0][u2]overlay={x}:{y}:enable='{when}'[u3];[u3]subtitles='{sass}'[vu]")
        v = "[vu]"
        wav = work / "subscribe.wav"
        subscribe_sound(wav)
        inputs += ["-i", str(wav)]
        nb = len(bells)
        filters.append((f"[{n_in}:a]asplit={nb}" + "".join(f"[ub{k}]" for k in range(nb)) + ";")
                       + "".join(f"[ub{k}]adelay={int(t * 1000)}:all=1[us{k}];" for k, t in enumerate(bells))
                       + "[0:a]aformat=sample_rates=48000:channel_layouts=stereo[ua];[ua]" + "".join(f"[us{k}]" for k in range(nb))
                       + f"amix=inputs={nb + 1}:duration=first:normalize=0[aout]")
        audio = ["-map", "[aout]", "-c:a", "aac", "-b:a", "192k"]
        n_in += 1
    if logo:
        inputs += ["-i", str(logo)]
        show = "*".join(f"not(between(t,{a:.3f},{b - 0.02:.3f}))" for a, b in hide_logo)
        filters.append(f"[{n_in}:v]scale={LOGO_BOX[0]}:{LOGO_BOX[1]}:force_original_aspect_ratio=decrease[lg];"
                       f"{v}[lg]overlay=W-w-{int(28 * S)}:{int(28 * S)}" + (f":enable='{show}'" if show else "") + "[vl]")
        v = "[vl]"
    write_film(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filters), "-map", v, *audio],
               ["-pix_fmt", "yuv420p", "-metadata", "comment=AI-generated with HehuLab Studio (hehulab.org)",  # 🤖 honest label inside the file
                "-movflags", "+faststart", str(out)])


# ♻️ Dec 25 (Fik, asked Dec 20: "if it crashed, start right from the crash"): the finished HD film (voice, subtitles, music) is kept before the
# long 4K step. 🔁 Try again of the SAME order then goes straight to 4K; a film that was 4K already goes straight to its thumbnails.
class Keep:
    """♻️ Dec 26 (🏔️ Oregon: AWS can take the machine back in the middle of a film): every voice part, AI clip and drawing goes to S3 the moment it
    is finished (jobs/<id>/keep/), so the next machine only makes what is missing. Its name = a print of everything that decides it.
    Read for every video; written for Oregon and 🐢 No hurry films (one machine, hours of work)."""

    def __init__(self, jobs, jid, save):
        self.jobs, self.pre, self.save, self.n = jobs, f"{jobs.p}jobs/{jid}/keep/", save, 0
        self.have, self.old = {}, set()  # old = files that were made before (not looked at again)
        try:
            for page in s3.get_paginator("list_objects_v2").paginate(Bucket=jobs.b, Prefix=self.pre):
                for o in page.get("Contents", []):
                    name = o["Key"].rsplit("/", 1)[-1]
                    self.have["_".join(name.rsplit(".", 1)[0].split("_")[:2])] = o["Key"]
        except Exception as e:
            log(f"⚠️ kept parts: {str(e)[:150]}")

    def add(self, key):
        """✏️ Dec 30: a voice or a raw AI clip of the video being edited (index.json says where it is): used again when nothing that decides it changed."""
        name = str(key).rsplit("/", 1)[-1]
        self.have.setdefault("_".join(name.rsplit(".", 1)[0].split("_")[:2]), key)

    @staticmethod
    def name(kind, what):
        import hashlib
        return f"{kind}_{hashlib.sha1(json.dumps(what, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:20]}"

    def get(self, name, to):
        """→ the file's name in S3 when it was kept (the file is at `to` then), else None"""
        key = self.have.get(name)
        if not key:
            return None
        try:
            s3.download_file(self.jobs.b, key, str(to))
            self.n += 1
            return key.rsplit("/", 1)[-1]
        except Exception as e:
            log(f"⚠️ kept part {name}: {str(e)[:120]}")
            return None

    def put(self, name, file, more=""):
        if not self.save:
            return
        try:
            key = f"{self.pre}{name}{more}{Path(file).suffix}"
            s3.upload_file(str(file), self.jobs.b, key)
            self.have[name] = key
        except Exception as e:  # never stop a film for its safety copy
            log(f"⚠️ could not keep {name}: {str(e)[:120]}")

    def voices(self, items, work):
        done, left, names = {}, [], {}
        for it in items:
            names[str(it["out"])] = n = self.name("voice", {k: v for k, v in it.items() if k != "out"})
            got = self.get(n, it["out"])
            if not got and other_pauses(it):  # 🌬️ (read before the new stops: kept, never read and paid again)
                got = self.get(self.name("voice", {k: v for k, v in other_pauses(it).items() if k != "out"}), it["out"])
            try:
                done[it["out"]] = float(got.rsplit(".", 1)[0].split("_")[2]) if got else None
            except (IndexError, ValueError):
                done[it["out"]] = None
            if done[it["out"]] is None:
                done.pop(it["out"])
                left.append(it)
        if done:
            log(f"♻️ {len(done)} of {len(items)} voice parts were read already — kept")

        def on_done(ln):
            if ln.startswith("ITEM_DONE "):
                _, f, sec, _pct = ln.split(" ", 3)
                self.put(names[f], f, f"_{sec}")
        if left:
            done.update(run_voice(left, work, **({"on_done": on_done} if self.save else {})))
        return done

    def clips(self, clips, work, ready=None):
        made, left, names = set(), [], {}
        for c in clips:
            names[c["out"]] = c["keep"]
            if self.get(c["keep"], c["out"]) or self.get(c.get("raw"), c["out"]):
                made.add(c["out"])
                self.old.add(c["out"])
                if ready:
                    ready(c["out"])
            else:
                left.append(c)
        if made:
            log(f"♻️ {len(made)} of {len(clips)} AI clips were made already — kept")

        def on_done(ln):
            if ln.startswith("CLIP_DONE "):
                f = ln.split(" ", 2)[1]
                self.put(names[f], f)
                if ready:
                    ready(f)
        if left:
            made |= run_ltx(left, work, **({"on_done": on_done} if self.save or ready else {}))
        return made

    def pictures(self, items, what, make):
        """items like draw_pictures; what(item) = everything that decides the picture; make(the missing ones) → set of outs"""
        done, left = set(), []
        for it in items:
            it_name = self.name("pic", what(it))
            if self.get(it_name, it["out"]):
                done.add(it["out"])
            else:
                left.append((it_name, it))
        if done:
            log(f"♻️ {len(done)} of {len(items)} pictures were made already — kept")
        for k in range(0, len(left), 20 if self.save else max(1, len(left))):  # (20 at a time: a machine that is taken back loses at most 20)
            part = left[k:k + (20 if self.save else len(left))]
            new = make([it for _, it in part])
            for n, it in part:
                if it["out"] in new:
                    self.put(n, it["out"])
            done |= new
        return done

    def clear(self):
        for key in self.have.values():
            if not str(key).startswith(self.pre):
                continue  # ✏️ (a part of the video being edited: never deleted)
            try:
                s3.delete_object(Bucket=self.jobs.b, Key=key)
            except Exception:
                pass


STAGE_SKIP = ("tries", "payment", "quote", "created", "started", "email", "promo", "updated")


def stage_print(job, dur):
    import hashlib
    keep = {k: v for k, v in job.items() if k not in STAGE_SKIP}
    return hashlib.sha1((json.dumps(keep, sort_keys=True, ensure_ascii=False, default=str) + json.dumps([round(d, 1) for d in dur])).encode()).hexdigest()[:20]


def stage_load(jobs, jid, sign, work):
    """What the last try of this order finished: {"hd", "clean", "extra", "uhd"} (files are here already), or None."""
    pre = f"{jobs.p}jobs/{jid}/stage/"
    try:
        info = jobs.get(pre + "stage.json")
        if not info or info.get("print") != sign:
            return None
        out = {"extra": info.get("extra") or {}, "clean": None, "uhd": info.get("uhd")}
        out["hd"] = work / "video_stage.mp4"
        s3.download_file(jobs.b, pre + "video.mp4", str(out["hd"]))
        if info.get("clean"):
            out["clean"] = work / "video_stage_clean.mp4"
            s3.download_file(jobs.b, pre + "clean.mp4", str(out["clean"]))
        if abs(media_seconds(out["hd"]) - info["seconds"]) > 1:
            return None
        log("♻️ the whole HD film was ready in the last try — continuing " + ("after 4K" if out["uhd"] else "with 4K"))
        return out
    except Exception as e:
        log(f"⚠️ last try not used: {str(e)[-150:]}")
        return None


def stage_save(jobs, jid, sign, final, clean, extra):
    pre = f"{jobs.p}jobs/{jid}/stage/"
    try:
        s3.upload_file(str(final), jobs.b, pre + "video.mp4")
        if clean:
            s3.upload_file(str(clean), jobs.b, pre + "clean.mp4")
        jobs.put(pre + "stage.json", {"print": sign, "seconds": media_seconds(final), "clean": bool(clean), "extra": extra})  # (last: only a whole save counts)
    except Exception as e:  # never lose a film because of its safety copy
        log(f"⚠️ could not keep the HD film before 4K: {str(e)[-150:]}")


def stage_clear(jobs, jid):
    for name in ("stage.json", "video.mp4", "clean.mp4"):
        try:
            s3.delete_object(Bucket=jobs.b, Key=f"{jobs.p}jobs/{jid}/stage/{name}")
        except Exception:
            pass


def without_music(parts, quiet):
    """📼 No library music under the customer's own intro / outro video (it has its own sound). quiet = [(from, to)]."""
    for a, b in quiet or []:
        cut = []
        for t in parts:
            if t["end"] <= a or t["start"] >= b:
                cut.append(t)
                continue
            if t["start"] < a:
                cut.append({**t, "end": a})
            if t["end"] > b:
                cut.append({**t, "start": b})
        parts = [t for t in cut if t["end"] - t["start"] > 0.3]
    return parts


MUSIC_VOLUME = {"low": 0.08, "medium": 0.15}  # 🎵 Dec 18 (Fik: "background too much"): was 0.12 / 0.22  # how loud the music is under the voice
XFADE = 1.5  # seconds two songs overlap when the music changes


def music_times(music, n_scenes, starts, ends, intro_i, outro_i):
    """Where each song plays, in seconds: [{"key", "start", "end"}]. `starts`/`ends` are per job scene (stings between
    news stories belong to the next story); the intro/outro cards get the Intro song (or the first/last background)."""
    out = []
    secs = music.get("sections") or ([{"from": 0, "to": n_scenes - 1, "key": music["key"]}] if music.get("key") else [])
    intro_key = (music.get("intro") or {}).get("key")
    if intro_i is not None and (intro_key or secs):
        out.append({"key": intro_key or secs[0]["key"], "start": 0.0, "end": ends["intro"], "card": True})
    for k, sec in enumerate(secs):
        a = starts[sec["from"]] if k else (ends["intro"] if intro_i is not None else 0.0)
        b = starts[secs[k + 1]["from"]] if k + 1 < len(secs) else ends["body"]
        out.append({"key": sec["key"], "start": a, "end": b, "alt": (sec.get("alt") or {}).get("key")})
    # ⚡ Dec 17: a special moment cuts into the mood music for just its scene, a bit louder, then the mood music returns
    for m in sorted(music.get("moments") or [], key=lambda x: x["at"]):
        i = int(m["at"])
        if i not in starts or not m.get("key"):
            continue
        a = starts[i]
        last_scene = int(m.get("to", i))  # 🎵 Dec 17: an automatic cue can cover a few scenes in a row
        later = [starts[j] for j in starts if j > last_scene]
        b = min(later) if later else ends["body"]
        if b - a < 0.5:
            continue
        cut = []
        for t in out:
            if t.get("card") or t["end"] <= a or t["start"] >= b:
                cut.append(t)
                continue
            if t["start"] < a:
                cut.append({**t, "end": a})
            if t["end"] > b:
                cut.append({**t, "start": b})
        cut.append({"key": m["key"], "start": a, "end": b, "moment": True})
        out = sorted(cut, key=lambda x: x["start"])
    outro_key = (music.get("outro") or {}).get("key") or intro_key  # Dec 17: its own ending song when there is one
    if outro_i is not None and (outro_key or secs):
        out.append({"key": outro_key or secs[-1]["key"], "start": ends["body"], "end": ends["all"], "card": True})
    merged = []  # the same song twice in a row plays on without a break
    for t in out:
        if merged and merged[-1]["key"] == t["key"]:
            merged[-1]["end"] = t["end"]
        else:
            merged.append(dict(t))
    return [t for t in merged if t["end"] - t["start"] > 0.3]


def add_music(video, parts, files, volume, out):
    """🎵 Background music: each part's song loops to fill it, fades in/out and overlaps the next one by XFADE seconds
    (a soft crossfade); the whole music bed gets quieter while someone speaks (ducking)."""
    d = media_seconds(video)
    inputs, chains, labels = ["-i", str(video)], [], []
    vol = MUSIC_VOLUME.get(volume, MUSIC_VOLUME["low"])
    for n, t in enumerate(parts):
        a = max(0.0, t["start"] - (XFADE / 2 if n else 0))
        b = min(d, t["end"] + (XFADE / 2 if n + 1 < len(parts) else 0))
        length = max(0.5, b - a)
        fin = 1.0 if n == 0 else XFADE
        fout = min(2.5, length / 3) if n + 1 == len(parts) else XFADE
        src = files[t["key"]]
        try:  # a part longer than its song fades into the folder's second song (no hard restart)
            src = fill_song(src, files.get(t.get("alt")), length, Path(str(video) + f".part{n}.wav"))
        except Exception as e:
            log(f"⚠️ music join: {str(e)[-200:]}")
        inputs += ["-stream_loop", "-1", "-i", str(src)]
        chains.append(f"[{n + 1}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=0:{length:.2f},asetpts=PTS-STARTPTS,"
                      f"volume={vol * (1.4 if t.get('card') else 1.5 if t.get('moment') else 1):.3f},afade=t=in:d={min(fin, length / 2):.2f},"
                      f"afade=t=out:st={max(0, length - fout):.2f}:d={min(fout, length / 2):.2f},"
                      f"adelay={int(a * 1000)}:all=1[m{n}]")
        labels.append(f"[m{n}]")
    bed = "".join(labels) + (f"amix=inputs={len(labels)}:duration=longest:normalize=0[bed]" if len(labels) > 1 else "anull[bed]")
    mix = (";".join(chains) + ";" + bed + ";"
           "[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[v][key];"
           "[bed][key]sidechaincompress=threshold=0.02:ratio=10:attack=15:release=700[duck];"
           "[v][duck]amix=inputs=2:duration=first:normalize=0[a]")
    sh(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", mix, "-map", "0:v", "-map", "[a]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{d:.2f}", "-movflags", "+faststart", str(out)])


def setup_music():
    """🎼 The AI music program (ACE-Step 1.5 via diffusers) in its own folder, so it never disturbs the voice or video."""
    py = Path("/opt/music/bin/python")
    if py.exists() and Path("/opt/music/.ready").exists():
        return py
    log("📦 Installing the AI music program (about 5 minutes, once per machine)...")
    if not py.exists():
        sh(["uv", "venv", "-p", "3.11", "/opt/music"])
    sh(["uv", "pip", "install", "--python", str(py), "torch", "transformers", "accelerate", "soundfile", "boto3"])
    try:
        sh(["uv", "pip", "install", "--python", str(py), "diffusers>=0.39"])
        sh([str(py), "-c", "from diffusers import AceStepPipeline"])
    except Exception:  # not in a release yet on this mirror: take it from the source
        sh(["uv", "pip", "install", "--python", str(py), "git+https://github.com/huggingface/diffusers.git"])
    Path("/opt/music/.ready").write_text("ok")
    log("   ✅ AI music program ready")
    return py


def make_ai_music(ai, seconds, work, seed=7):
    """🎼 A new instrumental song for this video: {"genre", "idea"} -> work/music_ai.wav (or None if it failed)."""
    try:
        py = setup_music()
        out = work / "music_ai.wav"
        f = work / "music_job.json"
        f.write_text(json.dumps({**ai, "seconds": seconds, "out": str(out), "seed": seed}, ensure_ascii=False))
        sh([str(py), str(HERE / "music_job.py"), str(f)], env=dict(os.environ, PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True"))
        return out if out.exists() else None
    except Exception as e:
        log(f"⚠️ AI music: {str(e)[-300:]}")
        return None


def own_song(jobs, jid, job, seconds, work):
    """🎼 Dec 31 (Fik: no more random library songs): the film's own AI song, made right after the voice, so the early Short has music too.
    A 2nd try of the same film, and an edit that keeps its music, use the song that is there already. It fails → once more with another seed. → the file or None"""
    ai, out = job["music"]["ai"], f"{jobs.p}jobs/{jid}/out/"
    f = work / "music_ai.mp3"
    for old, sure in ((jid, bool(jobs.get(out + "music.json"))), (job.get("base"), bool(job["music"].get("film")))):
        if old and sure:
            try:
                s3.download_file(jobs.b, f"{jobs.p}jobs/{old}/out/music.mp3", str(f))
                song = f
                break
            except Exception:
                pass
    else:
        song = None
        for k in (0, 1):
            song = make_ai_music(ai, seconds, work, seed=int(jid[-6:], 16) % 10000 + k * 77)
            if song:
                break
            log("⚠️ the AI song did not work" + (", trying once more" if not k else " a second time"))
        if not song:
            return None
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(song), "-b:a", "192k", str(f)])
    s3.upload_file(str(f), jobs.b, out + "music.mp3", ExtraArgs={"ContentType": "audio/mpeg"})
    jobs.put(out + "music.json", {"ai": ai})
    return song


def make_thumbs(video, scenes, dur, title, logo, work, subs_in=False):
    """🖼️ 4 thumbnail choices (1280x720 JPG): 4 different moments of the video, the title in 4 different layouts,
    plus the logo in the corner. The creator downloads the one they like for YouTube / TikTok."""
    t0, mids = 0.0, []
    for sc, d in zip(scenes, dur):
        if not sc.get("card"):
            mids.append(t0 + d * 0.5)
        t0 += d
    if not mids:
        mids = [t0 * 0.3]
    picks = [mids[min(len(mids) - 1, round(i * (len(mids) - 1) / 3))] for i in range(4)] if len(mids) > 1 else mids * 4
    words = (title or next((sc.get("text") for sc in scenes if sc.get("text") and not sc.get("card")), "") or "").split()
    text = " ".join(words[:7])
    layouts = [  # (align, size, box): bottom band · big top · middle · bottom-left
        (2, 96, True), (8, 104, False), (5, 100, True), (1, 88, True)]
    if subs_in:  # 🖼️ Dec 23 (Fik: "the words are written twice"): the subtitles sit at the bottom — the title goes above them
        layouts = [(8, 96, True), (8, 104, False), (5, 100, True), (7, 88, True)]
    outs = []
    for n, (at, (align, size, box)) in enumerate(zip(picks, layouts), 1):
        frame = work / f"thumb_{n}_raw.jpg"
        out = work / f"thumb_{n}.jpg"
        try:
            sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at:.2f}", "-i", str(video), "-frames:v", "1",
                "-vf", f"scale={W}:{H}", str(frame)])
            vf = [f"eq=saturation=1.25:contrast=1.08{',zoompan=z=1.12:d=1:s=%dx%d' % (W, H) if n == 3 else ''}"]
            if text:
                vf.append(ass_filter(text, out, size=size, align=align, margin=48, box=box))
            if logo:
                cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(frame), "-i", str(logo), "-filter_complex",
                       f"[0:v]{','.join(vf)}[b];[1:v]scale=-1:90[l];[b][l]overlay=W-w-30:30", "-q:v", "2", str(out)]
            else:
                cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(frame), "-vf", ",".join(vf), "-q:v", "2", str(out)]
            sh(cmd)
            outs.append(out)
        except Exception as e:
            log(f"⚠️ thumbnail {n}: {str(e)[-200:]}")
    return outs


def share_kit(jobs, jid, job, scenes, dur, segs, narr, full, made, reuse, video, logo, mix, work, real=None, said=None):
    """📱🖼️ Dec 25 (Fik: "a 30 sec video to share with our audience" + "the thumbnail looks very ordinary"): promo.py makes
    4 designed thumbnails and one upright 30-second Short. → (thumbnails, short or None, note). Never stops a video."""
    try:
        import promo
        me = sys.modules[__name__]
        starts, at, rows = [], 0.0, {}
        for d in dur:
            starts.append(at)
            at += d

        def picture(i):  # the scene's own picture file — only fetched when it is needed
            if i not in rows:
                sc, src, frame = scenes[i], full.get(i), False
                if not src and sc.get("image"):  # ✏️ a kept scene of an edit
                    try:
                        src = work / f"share_{i}{Path(sc['image']).suffix}"
                        s3.download_file(jobs.b, sc["image"], str(src))
                        src = usable_picture(src)
                    except Exception:
                        src = None
                if not src:  # a scene without a picture file: a moment of the video
                    src, frame = work / f"share_{i}.jpg", True
                    sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{starts[i] + dur[i] * 0.5:.2f}", "-i", str(video), "-frames:v", "1", "-q:v", "2", str(src)])
                rows[i] = {"path": src, "scene": i, "frame": frame, "strong": bool(sc.get("motion") or sc.get("moment"))}
            return rows[i]

        ids = [i for i, sc in enumerate(scenes) if not sc.get("card")]
    except Exception as e:
        log(f"⚠️ share kit: {str(e)[-300:]}")
        return [], None, ""
    thumbs, short, note = [], None, ""
    try:
        once = [i for i in ids if not scenes[i].get("image") or next(k for k in ids if scenes[k].get("image") == scenes[i]["image"]) == i]  # 💰 a shared picture counts once
        flat = [i for i in once if ((scenes[i].get("footage") or {}).get("shot") or {}).get("id") != "map"]  # 🗺️ (a 3D map's still is only a flat plan)
        thumbs = promo.make_thumbs(me, picture, flat or once, job, scenes, logo, work)
    except Exception as e:
        log(f"⚠️ designed thumbnails: {str(e)[-300:]}")
    try:
        jobs.status(jid, progress=98, message="Making your 30-second Short")
        clips = {i: work / f"clip_{i}.mp4" for i in range(len(scenes)) if str(work / f"clip_{i}.mp4") in made}
        films = {i: (f, shot_start(scenes[i]["footage"], media_seconds(f), dur[i])) for i, f in (real or {}).items() if scenes[i]["footage"].get("shot")}  # 🛠️ Dec 31 (Fik: "the 3D, the AI motion, all those on the short video")
        songs = [(p["start"], mix[1][p["key"]]) for p in mix[0]] if mix else []  # (in the order they play)
        short = promo.make_short(me, scenes, dur, segs, {i: n for i, n in enumerate(narr) if n}, picture, {**clips, **films}, job, logo, songs, work, said=said)
    except Exception as e:
        log(f"⚠️ Short: {str(e)[-300:]}")
        note = "The 30-second Short could not be made this time (your video is complete)."
    return thumbs, short, note


class Early:
    """📣 Dec 31 (Fik: "thumbnail and the short video first, so that we can start advertising while the real video is building"): the AI picks the
    strongest sentences before anything is made; their voice, AI clip and 3D film are made before all others. The thumbnails come at once, the Short
    as soon as its scenes are there; it ends with "Coming soon". At the end the same Short is made again with "Watch the full video".
    Everything runs beside the film in its own thread and never stops it. Not for a film under 90 seconds: it is ready about as soon as its Short."""

    def __init__(self, jobs, jid, job, scenes, reuse, work):
        self.jobs, self.jid, self.job, self.sc, self.reuse, self.work = jobs, jid, job, scenes, reuse, work / "early"
        self.scenes, self.said, self.on = set(), None, False
        self.stop, self.last, self.voice = threading.Event(), threading.Event(), threading.Event()
        self.tune, self.tune_file = threading.Event(), None  # 🎼 the film's own song
        self.narr, self.dur, self.done, self.waits_for, self.t = {}, [], set(), None, None
        NOW["early"] = self
        try:
            import promo
            body = [i for i, sc in enumerate(scenes) if sc.get("text") and not sc.get("card")]
            if sum(max(float(scenes[i].get("seconds") or 0), len(scenes[i]["text"]) / 14) for i in body) < 90 or len(reuse) > len(scenes) / 2:  # (a small edit is quick)
                return
            self.work.mkdir(parents=True, exist_ok=True)
            self.had = (jobs.get(f"{jobs.p}jobs/{jid}/status.json", {}) or {}).get("early") or {}  # (made before AWS took a machine back)
            self.said = self.had.get("said") or promo.pick_early(sys.modules[__name__], scenes, job)
            self.scenes, self.on = {x["scene"] for x in self.said}, bool(self.said)
            if self.on:
                jobs.status(jid, early={**self.had, "said": self.said})
                self.t = threading.Thread(target=self.run, daemon=True)
                self.t.start()
        except Exception as e:
            self.scenes, self.said = set(), None
            log(f"⚠️ the Short first: {str(e)[-200:]}")

    # ---- what the film tells
    def voices(self, narr, dur):
        self.narr, self.dur = dict(narr), list(dur)
        self.voice.set()

    def clip_ready(self, out):
        self.done.add(out) if out else self.done.update(self.waits_for or ())

    def all_ready(self):
        self.last.set()

    def finish(self):
        """The film is ready: → the sentences of the Short (None = choose now)"""
        self.last.set()
        if self.t:
            self.t.join(300)
        self.stop.set()
        return self.said

    # ---- beside the film
    def run(self):
        try:
            import promo
            me, now = sys.modules[__name__], dict(self.had)
            job = {**self.job, "gfx_look": dict(self.job.get("gfx_look") or {})}
            logo = None
            if job.get("logo"):
                logo = self.work / f"logo{Path(job['logo']).suffix}"
                s3.download_file(self.jobs.b, job["logo"], str(logo))
            job["gfx_look"].update(_main=gfx_motion.logo_color(logo) or gfx_motion.RED, _logo=gfx_motion.logo_color(logo, real=True), _lang=job.get("lang", "ti"))
            rows, stills = {}, {}

            def picture(i):
                if i not in rows:
                    f = stills.get(i)
                    if not f:
                        f = self.work / f"pic_{i}{Path(self.sc[i]['image']).suffix}"
                        s3.download_file(self.jobs.b, self.sc[i]["image"], str(f))
                        f = usable_picture(f)
                    rows[i] = {"path": f, "scene": i, "frame": False, "strong": bool(self.sc[i].get("motion") or self.sc[i].get("moment"))}
                return rows[i]

            def keep(name, f, kind):
                k = f"{self.jobs.p}jobs/{self.jid}/early/{name}"
                s3.upload_file(str(f), self.jobs.b, k, ExtraArgs={"ContentType": kind})
                return k
            with_pic = [i for i, sc in enumerate(self.sc) if sc.get("image") and not sc.get("card")]
            once = [i for i in with_pic if next(k for k in with_pic if self.sc[k]["image"] == self.sc[i]["image"]) == i]
            if not now.get("thumbs"):
                flat = [i for i in once if not (self.sc[i].get("footage") or {}).get("shot")] or once  # (a 3D scene has only a sample picture now; the thumbnails at the end show it)
                th = promo.make_thumbs(me, picture, flat, job, self.sc, logo, self.work) if flat else []
                now["thumbs"] = [keep(t.name, t, "image/jpeg") for t in th]
                self.jobs.status(self.jid, early={**now, "said": self.said})
                log(f"📣 {len(th)} thumbnails are ready, you can use them now")
            if now.get("short"):
                return
            while not self.voice.wait(3):
                if self.stop.is_set() or self.last.is_set():
                    return
            shots = {i: f"{self.jobs.p}shots3d/{shot_file(self.sc[i]['footage']['shot'])}" for i in self.scenes if (self.sc[i].get("footage") or {}).get("shot")}
            clips = {i: str(self.work.parent / f"clip_{i}.mp4") for i in self.scenes if self.sc[i].get("motion") and i not in self.reuse}
            got = {}
            while not self.last.is_set():  # wait for the scenes of the Short
                if self.stop.is_set():
                    return
                for i, k in shots.items():
                    if i not in got and self.there(k):
                        got[i] = k
                if len(got) == len(shots) and all(c in self.done for c in clips.values()):
                    break
                self.last.wait(10)
            films = {i: c for i, c in clips.items() if Path(c).exists() and (c in self.done or self.last.is_set())}
            for i, k in shots.items():
                if self.there(k):
                    f = self.work / f"shot_{i}.mp4"
                    s3.download_file(self.jobs.b, k, str(f))
                    at = shot_start(self.sc[i]["footage"], media_seconds(f), self.dur[i])
                    films[i], stills[i] = (f, at), self.work / f"still_{i}.jpg"
                    sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{at + min(self.dur[i], 6) * 0.6:.2f}", "-i", str(f), "-frames:v", "1", "-q:v", "2", str(stills[i])])
                    rows.pop(i, None)
            segs = {}
            for i in self.scenes:
                if i not in self.narr and i in self.reuse:  # ✏️ an edit: a scene that stays has its voice in its old piece
                    segs[i] = self.work / f"seg_{i}.mp4"
                    s3.download_file(self.jobs.b, self.reuse[i]["key"], str(segs[i]))
            can = {i for i in self.scenes if (i in self.narr or i in segs) and (self.sc[i].get("image") or i in stills)}
            only = [{**sc, "card": sc.get("card") or ("" if i in can else "-")} for i, sc in enumerate(self.sc)]
            short = promo.make_short(me, only, self.dur, segs, self.narr, picture, films, job, logo, self.song(), self.work, said=self.said, soon=True)
            if short and not self.stop.is_set():
                now["short"] = keep("short.mp4", short, "video/mp4")
                self.jobs.status(self.jid, early={**now, "said": self.said, "at": int(time.time())})
                log("📣 Your Short is ready: you can start advertising while the film is being made")
        except Exception as e:
            if not self.stop.is_set():
                log(f"⚠️ the Short first: {str(e)[-250:]} (it comes with the film)")

    def there(self, key):
        try:
            s3.head_object(Bucket=self.jobs.b, Key=key)
            return True
        except Exception:
            return False

    def song(self):
        """The film's own song under the first sentence."""
        m = self.job.get("music") or {}
        if m.get("ai"):  # 🎼 Dec 31: it is made right after the voice
            self.tune.wait(900)
            return [(0.0, self.tune_file)] if self.tune_file else []
        first = min((self.sc[i].get("_k", 0) for i in self.scenes), default=0)
        part = next((x for x in reversed(m.get("sections") or []) if x.get("from", 0) <= first), None) or m
        if not part.get("key") or part["key"].startswith("@"):
            return []
        try:
            f = self.work / f"song{Path(part['key']).suffix}"
            s3.download_file(self.jobs.b, part["key"], str(f))
            return [(0.0, f)]
        except Exception:
            return []


def music_files(jobs, parts, work, made=None):
    files = dict(made or {})
    for t in parts:
        for k in (t["key"], t.get("alt")):
            if k and k not in files:
                files[k] = work / f"music_{len(files)}{Path(k).suffix}"
                try:
                    s3.download_file(jobs.b, k, str(files[k]))
                except Exception:
                    if k != t["key"]:  # the second song is only a nice-to-have
                        files.pop(k, None)
                        continue
                    raise
    return files


BREATH_KINDS = ("docu", "movie", "series", "anim")  # 🎵 Dec 24: kinds that get music breaths (never news or ads)
BREATH_TITLE, BREATH_EVERY, BREATH_EVERY_PAD = 4.0, 4, 2.5
PADS = {}  # scene → seconds of music breath at its end (subtitles and graphics follow the voice, not the breath)
JOIN = 4.0  # seconds two songs (or a song and itself) fade into each other when a part is longer than its song


def fill_song(first, second, length, out):
    """🎵 Dec 18 (Fik: "if the movie is longer than the music"): song → second song from the same folder → song …
    with a soft JOIN-second crossfade at every change, until the part is filled (was: a hard restart of the same song)."""
    d1 = media_seconds(first)
    if d1 >= length + 1 or d1 < 3 * JOIN:  # long enough already — or a tiny clip (a jingle): it just loops
        return first
    if second and media_seconds(second) < 3 * JOIN:
        second = None
    seq, total = [first], d1
    while total < length + 2 and len(seq) < 12:
        nxt = second if (second and seq[-1] == first) else first
        seq.append(nxt)
        total += media_seconds(nxt) - JOIN
    ins, chain = [], []
    for k, f in enumerate(seq):
        ins += ["-i", str(f)]
        chain.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo[s{k}]")
    last = "s0"
    for k in range(1, len(seq)):
        chain.append(f"[{last}][s{k}]acrossfade=d={JOIN}:c1=tri:c2=tri[x{k}]")
        last = f"x{k}"
    sh(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(chain), "-map", f"[{last}]",
        "-c:a", "pcm_s16le", str(out)])
    return out


# ---------- the two kinds of job ----------
def do_audiobook(jobs, jid, job, work):
    """📚 Dec 22 (Fik): a book → audio. One chapter at a time (a finished chapter is kept in S3, so Try again goes on
    from the next one) → chapter_01.mp3 … + book.mp3 (the whole book, with a short pause between chapters)."""
    texts, names = job["texts"], job.get("chapters") or []
    tune = with_speed(style_tune("docu"), job)  # calm storytelling pace + pauses
    keys, local = [], []
    for k, t in enumerate(texts):
        name = f"chapter_{k + 1:02d}.mp3"
        key, out = f"{jobs.p}jobs/{jid}/out/{name}", work / name
        try:
            s3.head_object(Bucket=jobs.b, Key=key)
            s3.download_file(jobs.b, key, str(out))
            log(f"   ♻️ chapter {k + 1} was made before — kept")
        except Exception:
            jobs.status(jid, status="running", progress=5 + int(85 * k / len(texts)),
                        message=f"Reading chapter {k + 1} of {len(texts)}" + (f": {names[k]}" if k < len(names) else ""))
            item = {"text": t, "voice": job["voice"], "out": str(out), "tune": tune, "lang": job.get("lang", "ti")}
            done = run_voice(voice_items({**job, "style": "story"}, [item]), work)
            if str(out) not in done:
                raise RuntimeError(f"the voice could not be made for chapter {k + 1}")
            s3.upload_file(str(out), jobs.b, key, ExtraArgs={"ContentType": "audio/mpeg"})
        keys.append(key)
        local.append(out)
    jobs.status(jid, status="running", progress=92, message="Putting the whole book together")
    gap = work / "gap.mp3"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", "2", "-q:a", "4", str(gap)])
    lst = work / "book.txt"
    lst.write_text("".join(f"file '{p}'\nfile '{gap}'\n" for p in local))
    whole = work / "book.mp3"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-ac", "1", "-ar", "24000",
        "-b:a", "96k", str(whole)])
    wk = f"{jobs.p}jobs/{jid}/out/book.mp3"
    s3.upload_file(str(whole), jobs.b, wk, ExtraArgs={"ContentType": "audio/mpeg"})
    return [wk] + keys


def do_voice(jobs, jid, job, work):
    """One text -> voice.mp3; several texts (one per news story) -> voice_1.mp3, voice_2.mp3 ... (same order)."""
    if job.get("audiobook"):
        return do_audiobook(jobs, jid, job, work)
    jobs.status(jid, status="running", progress=10, message="Making the voice")
    texts = job.get("texts") or [job["text"]]
    names = ["voice.mp3"] if "texts" not in job else [f"voice_{k + 1}.mp3" for k in range(len(texts))]
    tune = with_speed(style_tune(job.get("style")), job)  # same pace + pauses as videos
    items = [{"text": t, "voice": job["voice"], "out": str(work / n), "tune": tune, "lang": job.get("lang", "ti")}
             for t, n in zip(texts, names)]
    done = run_voice(voice_items(job, items), work)
    keys = []
    for it, n in zip(items, names):
        if it["out"] not in done:
            raise RuntimeError("the voice could not be made" + (f" for part {names.index(n) + 1}" if len(names) > 1 else ""))
        key = f"{jobs.p}jobs/{jid}/out/{n}"
        s3.upload_file(it["out"], jobs.b, key, ExtraArgs={"ContentType": "audio/mpeg"})
        keys.append(key)
    return keys


# ---------- ✏️ Edit my video (Dec 15): every scene is kept as its own piece, so an edit remakes only what changed ----------
SCENE_KEYS = ("text", "image", "draw", "motion", "prompt", "card", "name", "label", "seconds", "big", "small", "gentle",
              "move", "points", "date", "gfx", "own", "sources", "channel", "plain", "like", "footage", "clock")
NEW_KEYS = ("gfx", "own", "sources", "channel", "plain", "like", "footage", "clock")  # only in the print when set, so older pieces keep their print


def scene_print(sc, job):
    """A fingerprint of everything that decides how a scene looks and sounds. Same print = the old piece can be reused."""
    import hashlib
    pres = job.get("presenter") or {}
    look = {k: sc.get(k) for k in SCENE_KEYS if k not in NEW_KEYS or sc.get(k)}  # (Dec 19: older pieces keep their print)
    if sc.get("footage"):  # 🎞️ (the name of the source is written over the whole film, not on the piece)
        look["footage"] = [sc["footage"].get("key"), sc["footage"].get("from"), *(["whole"] if sc["footage"].get("whole") else []), *(["sound"] if sc["footage"].get("sound") else []), *([sc["footage"]["part"]] if sc["footage"].get("part") else [])]
    look.update({"voice": job.get("voice"), "style": job.get("style"), "speed": job.get("speed"), "lang": job.get("lang"),
                 "comma": job.get("comma"),
                 "presenter": [pres.get("id"), pres.get("photo"), pres.get("mode")] if (sc.get("card") == "logo" or pres.get("mode") == "corner") else None,
                 "logo": job.get("logo") if sc.get("card") in ("logo", "sting", "title", "end") else None, "size": [LW, LH, W, H], "v": 4, "sync": job.get("look_sync"),
                 **({"gfx_look": job.get("gfx_look")} if sc.get("gfx") or sc.get("clock") else {}),
                 **({"gfx_logo": job.get("logo"), "people": sc.get("people")} if (sc.get("gfx") or {}).get("type") in ("line", "ring", "count", "bar") else {}),
                 **({"cards": 2, "colors": job.get("gfx_look")} if sc.get("card") in ("title", "end", "logo") else {})})  # ✨ Dec 24: the new card look
    return hashlib.sha1(json.dumps(look, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:20]


def old_pieces(jobs, base):
    """The pieces of the video being edited: {print: [{"key", "dur"}, ...]}."""
    try:
        idx = json.loads(s3.get_object(Bucket=jobs.b, Key=f"{jobs.p}jobs/{base}/segs/index.json")["Body"].read())
    except Exception as e:
        log(f"⚠️ edit: no pieces kept for {base} ({e}) — every scene is made again")
        return {}
    out = {}
    for x in idx.get("pieces", []):
        out.setdefault(x["fp"], []).append(x)
    return out


def do_video(jobs, jid, job, work):
    scenes = [{**sc, "_k": k} for k, sc in enumerate(job["scenes"])]  # _k = the scene's number in the order
    # 🎬 the saved intro / outro become a logo card at the start / end
    if job.get("intro"):
        scenes.insert(0, {"text": job["intro"].get("text", ""), "card": "logo", "name": job["intro"].get("name", ""),
                          "seconds": 4, "motion": False, "image": None})
    if job.get("outro"):
        scenes.append({"text": job["outro"].get("text", ""), "card": "logo", "name": job["outro"].get("name", ""),
                       "seconds": 4, "motion": False, "image": None})
    # 🎬 Dec 17: the film's own opening (after the channel intro) and closing (before the channel outro)
    if job.get("opening"):
        o = job["opening"]
        at = 1 if scenes and scenes[0].get("card") == "logo" else 0
        scenes.insert(at, {"text": "", "card": "title", "big": o.get("big", ""), "small": o.get("small", ""),
                           "image": o.get("image"), "draw": o.get("draw", ""), "seconds": o.get("seconds", 5), "motion": False,
                           "plain": bool(o.get("plain")), "channel": o.get("channel", "")})
    if job.get("closing"):
        c = job["closing"]
        at = len(scenes) - 1 if job.get("outro") else len(scenes)
        scenes.insert(at, {"text": "", "card": "end", "big": c.get("big", ""), "small": c.get("small", ""),
                           "image": c.get("image"), "draw": c.get("draw", ""), "seconds": c.get("seconds", 6), "motion": False,
                           "plain": bool(c.get("plain")), "sources": c.get("sources", ""), "channel": c.get("channel", "")})
    # 🖼️ Dec 24: a card without its own picture borrows one — the opening the first scene's, the closing the last scene's
    story = [sc for sc in scenes if not sc.get("card")]
    for sc in scenes:
        if sc.get("card") in ("title", "end") and not (sc.get("image") or sc.get("draw") or sc.get("plain")) and story:
            near = story[0] if sc["card"] == "title" else story[-1]
            sc["image"] = near.get("image")
            if not sc["image"] and near.get("draw"):
                sc["_like"], sc["like"] = near, near["draw"]  # (drawn on this machine: taken after the drawing)
    # 📼 Dec 24: the customer's own intro / outro video — the very first / very last thing
    for part, at in (("own_intro", 0), ("own_outro", len(scenes) + 1)):
        o = job.get(part)
        if o and o.get("key"):
            scenes.insert(at, {"text": "", "card": "own", "own": o["key"], "seconds": float(o.get("seconds") or 5), "motion": False, "image": None})
    # 📺 news: a 1.5-second logo sting between stories + "2/4 · headline" at the top of each story
    body = [sc for sc in scenes if not sc.get("card")]
    firsts = [sc for k, sc in enumerate(body) if k == 0 or not sc.get("news_no") or sc.get("news_no") != body[k - 1].get("news_no")]  # 📰 Dec 25: where a new
    # story begins (one story with 3 photos = 3 scenes: one number, one headline, no logo break inside it)
    for k, sc in enumerate(firsts):
        if sc.get("headline") and job.get("style") == "news":
            sc["label"] = f"{k + 1}/{len(firsts)} · {sc['headline']}" if len(firsts) > 1 else sc["headline"]
    if job.get("transitions") and job.get("style") == "news" and len(body) > 1:
        with_stings = []
        for sc in scenes:
            if sc is not body[0] and any(sc is f for f in firsts):
                with_stings.append({"text": "", "card": "sting", "seconds": STING_SECONDS, "motion": False, "image": None})
            with_stings.append(sc)
        scenes = with_stings
    tune = with_speed(style_tune(job.get("style", "news")), job)
    prints = [scene_print(sc, job) for sc in scenes]
    reuse = {}  # i -> old piece {"key", "dur"}: unchanged scenes of the video being edited
    base_parts = []
    if job.get("base"):
        old = old_pieces(jobs, job["base"])
        base_parts = [k for l in old.values() for x in l for k in (x.get("parts") or {}).values() if k]
        for i, fp in enumerate(prints):
            while old.get(fp) and old[fp][0].get("nomo"):
                old[fp].pop(0)  # 🎥 Dec 20: a piece whose AI motion failed is never reused
            if old.get(fp):
                reuse[i] = old[fp].pop(0)
        jobs.status(jid, status="running", progress=3, edit_note=f"✏️ {len(reuse)} of {len(scenes)} scenes kept, "
                    f"{len(scenes) - len(reuse)} made new")
    # ♻️ Dec 19 (Fik: "if it crashed, start right from the crash"): scenes this same video already finished in an
    # earlier try (🔁 Try again) are used as they are — only the missing ones are made
    try:
        mine = json.loads(s3.get_object(Bucket=jobs.b, Key=f"{jobs.p}jobs/{jid}/segs/index.json")["Body"].read())
    except Exception:
        mine = {}
    own = {}
    for x in mine.get("pieces", []):
        if not x.get("nomo"):  # 🎥 Dec 20 (Ebed-Melech): a scene whose AI motion failed is made again, never kept
            own.setdefault(x["fp"], []).append(x)
    kept = 0
    for i, fp in enumerate(prints):
        if i not in reuse and own.get(fp):
            reuse[i] = own[fp].pop(0)
            kept += 1
    if kept:
        log(f"♻️ {kept} of {len(scenes)} scenes were already made in the last try — kept, only the rest is made")
        jobs.status(jid, status="running", progress=4, message=f"♻️ {kept} of {len(scenes)} scenes already made — continuing from there")
    jobs.status(jid, status="running", progress=5, message="Making the voice for each scene")
    n_clips = sum(1 for i, sc in enumerate(scenes) if sc.get("motion") and i not in reuse)
    todo3d = [i for i, sc in enumerate(scenes) if (sc.get("footage") or {}).get("shot") and i not in reuse]
    early = Early(jobs, jid, job, scenes, reuse, work)  # 📣 Dec 31: the thumbnails and the Short come first
    if share.ON and NOW["machines"] and job.get("delivery") != "nohurry":  # 🐢 No hurry = this machine alone (cheapest) · 👥 from here on, free GPU machines may help this film
        NOW["film"] = share.Film(NOW["machines"], jid, time.time_ns())
        try:
            NOW["film"].open("soon", clips=n_clips, fast=job.get("delivery") == "fast",
                             **({"west": True, "virginia": float((job.get("quote") or {}).get("shots_min") or 0) > MUCH_3D} if OREGON else {}))
            if todo3d:
                post_shots(NOW["film"], scenes, todo3d, early.scenes)
        except Exception as e:
            log(f"⚠️ sharing the GPUs: {str(e)[:150]}")
            NOW["film"] = None
    # 1) voice per scene (at the style's pace)
    items = [{"text": sc["text"], "voice": job["voice"], "out": str(work / f"voice_{i}.mp3"), "tune": tune,
              "lang": job.get("lang", "ti")}
             for i, sc in enumerate(scenes) if sc.get("text") and i not in reuse]
    keep = Keep(jobs, jid, OREGON or job.get("delivery") == "nohurry")
    for x in base_parts:  # ✏️ Dec 30 (Fik: "it is already made before"): the voices and raw AI clips of the video being edited
        keep.add(x)
    voice_of = {}  # i -> the name its voice is kept under
    for i, it in zip([i for i, sc in enumerate(scenes) if sc.get("text") and i not in reuse], voice_items(job, items)):
        voice_of[i] = Keep.name("voice", {k: v for k, v in it.items() if k != "out"})
    voiced = keep.voices(sorted(voice_items(job, items), key=lambda it: int(Path(it["out"]).stem.split("_")[1]) not in early.scenes), work)  # (the Short's sentences first)
    owned = {}  # 📼 i -> (file, its real length)
    for i, sc in enumerate(scenes):
        if sc.get("card") == "own" and i not in reuse:
            f = work / f"own_{i}{Path(sc['own']).suffix}"
            try:
                s3.download_file(jobs.b, sc["own"], str(f))
                owned[i] = (f, min(OWN_CLIP_MAX, media_seconds(f)))
                if pic_size(f)[0] < 16 or owned[i][1] < 0.5:
                    raise RuntimeError("no picture in it")
            except Exception as e:
                raise CustomerError("Your own intro / outro video could not be opened. You were not charged. "
                                    "Please upload it again as an MP4 file.", owner=str(e)[-200:])
    silent = [i for i, sc in enumerate(scenes) if sc.get("text") and i not in reuse and str(work / f"voice_{i}.mp3") not in voiced]
    if silent:  # 🛑 never a silent scene by surprise (Lost Goat, Dec 17: scene 7 had no voice)
        raise CustomerError(f"Our AI voice could not read {scene_names(scenes, silent)}. You were not charged. "
                            "Your work is saved: open it, change a word or two in that scene and press Make again.",
                            owner=VOICE_ERROR[0])
    narr, dur = [], []
    for i, sc in enumerate(scenes):
        p = str(work / f"voice_{i}.mp3")
        narr.append(p if p in voiced else None)
        if i in reuse:
            dur.append(float(reuse[i]["dur"]))
            continue
        if sc.get("card") == "sting":
            dur.append(STING_SECONDS)
            continue
        if sc.get("card") == "own":
            dur.append(round(owned[i][1], 3))
            continue
        read = 0.0
        if sc.get("card") in ("title", "end"):  # 📖 Dec 18 (the opening verse was cut off): long enough to read it
            read = 2.0 + len((str(sc.get("big") or "") + " " + str(sc.get("small") or "") + " " + str(sc.get("sources") or "")).split()) / 2.2
        if p in voiced and not job.get("keep_lengths"):  # 🗣️ Dec 20/21 (Fik: "make it dynamic" + "a delay between sentences"): every spoken scene follows its
            # voice — an old length from the last video never stretches it (scene 2 kept 23 s for a 3-second sentence)
            dur.append(round(max(voiced[p] + tune["pad"], min(sc["seconds"], voiced[p] + tune["pad"] + 1.5), min(read, 25.0), 3.0), 3))
        elif p in voiced:
            dur.append(round(max(sc["seconds"], min(read, 25.0), voiced[p] + tune["pad"], 2.0), 3))
        else:
            dur.append(round(max(sc["seconds"], min(read, 25.0), 2.0), 3))
        if (sc.get("footage") or {}).get("whole"):  # 🗺️ Dec 30: "show the whole 3D film": the scene is as long as the film, the music plays after the voice
            dur[-1] = max(dur[-1], float(sc["footage"].get("seconds") or 8.0))
    early.voices({i: n for i, n in enumerate(narr) if n}, dur)
    # 1a) 🎵 Dec 24 (Fik: "music after the title, and music in between like movies and documentaries do"): a music
    # BREATH — the voice pauses, the music comes up (the ducking lets go): 4 s after the title line, 2.5 s every 4 scenes
    global PADS
    PADS = {}
    if job.get("music") and job.get("music_breaths", job.get("style") in BREATH_KINDS):
        spoken = [i for i, sc in enumerate(scenes) if not sc.get("card") and sc.get("text")]  # (all of them: in an edit the first CHANGED scene is not the title)
        for k, i in enumerate(spoken[:-1]):
            pad = BREATH_TITLE if k == 0 else BREATH_EVERY_PAD if k % BREATH_EVERY == 0 else 0.0
            if pad and i not in reuse and narr[i] and not (scenes[i].get("footage") or {}).get("whole") and not scenes[i].get("motion"):  # (an AI video scene would freeze on its last frame)
                PADS[i] = pad
                dur[i] = round(dur[i] + pad, 3)
        if PADS:
            log(f"   🎵 music breaths after scene(s) {', '.join(str(i + 1) for i in PADS)}")
    ai_song = None
    if (job.get("music") or {}).get("ai"):
        jobs.status(jid, progress=14, message="Making your own music with AI")
        ai_song = own_song(jobs, jid, job, sum(dur) + 8, work)
    early.tune_file = ai_song
    early.tune.set()
    # 1b) 🎤 the talking presenter: intro/outro cards (and every scene in "corner" mode)
    talk = {}
    pres_mask = None
    pres = job.get("presenter")
    if pres:
        jobs.status(jid, progress=15, message=f"{pres.get('name', 'The presenter')} is learning her lines (lip sync)")
        photo = work / "presenter.jpg"
        lip_items = []
        try:
            s3.download_file(jobs.b, pres["photo"], str(photo))
            frame = work / "presenter_frame.jpg"
            presenter_frame(photo, frame)
            if pres.get("mode") == "corner":  # ✂️ cut her out once, for the corner during every scene
                pres_mask = presenter_mask(frame, work)
            for i, sc in enumerate(scenes):
                wanted = i not in reuse and (sc.get("card") == "logo" or (pres.get("mode") == "corner" and not sc.get("card")))
                if wanted and narr[i]:
                    lip_items.append({"frame": frame, "voice": narr[i], "out": str(work / f"talk_{i}.mp4"), "i": i})
        except Exception as e:
            log(f"⚠️ presenter photo: {e}")
        made_talk = run_lipsync(lip_items, work)
        talk = {it["i"]: it["out"] for it in lip_items if it["out"] in made_talk}
        if lip_items and len(talk) < len(lip_items):
            pres["note"] = f"{len(lip_items) - len(talk)} presenter part(s) could not be made; those show without her."
    # 2) pictures
    pics = []   # pictures fitted to the AI-video size (LW x LH) — for AI motion clips
    full = {}   # 📺 Dec 18: the ORIGINAL full-size picture for still scenes (was the shrunk 1344x768, cut in the middle)
    for i, sc in enumerate(scenes):
        if sc.get("image") and i not in reuse:
            local = work / f"pic_{i}{Path(sc['image']).suffix}"
            s3.download_file(jobs.b, sc["image"], str(local))
            local = usable_picture(local)
            fitted = work / f"pic_{i}_fit.jpg"
            sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(local), "-vf",
                f"scale={LW}:{LH}:force_original_aspect_ratio=increase,crop={LW}:{LH}:(iw-{LW})/2:(ih-{LH})*0.15", "-q:v", "2", str(fitted)])
            pics.append(fitted)
            full[i] = local
        else:
            pics.append(None)
    # 2b) 🎨 scenes with no picture but a description: our AI draws them (cartoon look for animations)
    want = [i for i, sc in enumerate(scenes) if not pics[i] and sc.get("draw") and i not in reuse]
    if want:
        jobs.status(jid, progress=25, message=f"Drawing {len(want)} picture(s) with our AI")
        OPENAI_USED[0] = 0
        drawn = keep.pictures([{"prompt": scenes[i]["draw"], "out": str(work / f"pic_{i}_ai.jpg"), "seed": 7 + i} for i in want],
                              lambda it: [it["prompt"], it["seed"], picture_look(job)], lambda part: draw_pictures(part, work, picture_look(job)))
        jobs.status(jid, drawn_openai=OPENAI_USED[0])  # 👑 how many pictures OpenAI drew (a few cents each)
        for i in want:
            src = work / f"pic_{i}_ai.jpg"
            if str(src) in drawn:
                fitted = work / f"pic_{i}_fit.jpg"
                sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf",
                    f"scale={LW}:{LH}:force_original_aspect_ratio=increase,crop={LW}:{LH}:(iw-{LW})/2:(ih-{LH})*0.15", "-q:v", "2", str(fitted)])
                pics[i] = fitted
                full[i] = src
        missing = [i for i in want if not pics[i]]
        if missing:  # 🛑 Dec 17 (Lost Goat): no drawing = no video, instead of random cartoons (and before the costly motion)
            raise CustomerError(f"Our AI could not draw the picture for {scene_names(scenes, missing)}. You were not charged. "
                                "Your work is saved: press Make again in a few minutes, or add your own pictures for those scenes.",
                                owner=DRAW_ERROR[0])
        if len(drawn) < len(want):
            status_note_draw = f"{len(want) - len(drawn)} picture(s) could not be drawn; those scenes show the words instead."
            jobs.status(jid, draw_note=status_note_draw)
    for i, sc in enumerate(scenes):  # 🖼️ the opening / closing borrows the picture that was just drawn
        if sc.get("_like") and i not in reuse and not pics[i]:
            j = next((k for k, x in enumerate(scenes) if x is sc["_like"]), None)
            if j is not None and pics[j]:
                pics[i], full[i] = pics[j], full.get(j) or pics[j]
    # 2c) 🎨 Dec 18 (Fik: "all scenes as rich as scene 61"): one LOOK picture → ✨ quality sync (GPU, light repaint)
    #     and 🎨 color sync (free) for every picture, so the whole movie has one look
    sync = job.get("look_sync") or {}
    paint = [i for i in sorted(full) if not Path(str(scenes[i].get("image") or "")).name.startswith("real-")]  # 🙋 a real leader's photo stays as it is
    if sync.get("key") and paint:
        ref = work / f"look{Path(sync['key']).suffix}"
        try:
            s3.download_file(jobs.b, sync["key"], str(ref))
            twin = {}  # 💰 Dec 25: scenes that share one picture get ONE repaint (two would jump in the middle)
            for i in paint:
                twin[i] = next((k for k in paint if k < i and scenes[i].get("image") and scenes[k].get("image") == scenes[i]["image"]), i)
            if sync.get("refine"):
                jobs.status(jid, progress=27, message="Making every picture as rich as your look picture")
                done = keep.pictures([{"init": str(full[i]), "prompt": str(scenes[i].get("draw") or scenes[i].get("prompt") or ""),
                                       "out": str(work / f"pic_{i}_rich.jpg"), "seed": 7 + i} for i in paint if twin[i] == i],
                                     lambda it: ["rich", it["prompt"], it["seed"], picture_look(job), scenes[it["seed"] - 7].get("image")],
                                     lambda part: refine_pictures(part, work, picture_look(job)))
                for i in paint:
                    if str(work / f"pic_{twin[i]}_rich.jpg") in done:
                        full[i] = work / f"pic_{twin[i]}_rich.jpg"
            synced = 0
            if sync.get("color", True):
                for i in paint:
                    out = work / f"pic_{i}_col.jpg"
                    if color_sync(full[i], ref, out):
                        full[i] = out
                        synced += 1
                for i in paint:  # the AI-video pictures get the same look
                    if pics[i]:
                        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(full[i]), "-vf",
                            f"scale={LW}:{LH}:force_original_aspect_ratio=increase,crop={LW}:{LH}:(iw-{LW})/2:(ih-{LH})*0.15", "-q:v", "2", str(pics[i])])
            log(f"🎨 look sync: {synced} of {len(full)} pictures matched to your look picture"
                + (" (+ ✨ made richer)" if sync.get("refine") else ""))
        except Exception as e:
            log(f"⚠️ look sync: {str(e)[-300:]}")
    # 3) AI clips
    clips = []
    for i, sc in enumerate(scenes):
        if sc.get("motion") and i not in reuse:
            # 🐐 Dec 17 (Lost Goat): the motion always gets the scene's own description — with only "cartoon animation"
            # it invented other studios' characters. The narrator tells the story, so characters don't talk.
            what = sc.get("prompt") or sc.get("draw") or ""
            # 🎥 Dec 22 (Fik: "I picked 5 AI videos but didn't see movement, especially the train"): the clip was told
            # only "slow, calm camera movement" → a soft drift. Now the subject itself MOVES (what_moves from the planner,
            # else a general "things move naturally"), the camera stays gentle. Every kind.
            act = motion_words(sc)
            prompt = (what + ". " if what else "") + act + {"bible": "Gentle camera movement over a painted Bible illustration, natural light.",
                                                            "book": "Gentle camera movement over a watercolor picture-book illustration."}.get(
                picture_look(job), "Gentle cinematic camera movement, realistic, natural light.")
            if job.get("style") == "anim" or picture_look(job) == "cartoon":  # 🎨 Dec 19: cartoon pictures move like a cartoon in EVERY kind (ads, docu, stories)
                prompt = (what + ". " if what else "") + act + ANIM_LOOK + NARRATED
            if not pics[i] and not what:
                continue  # nothing to show what this scene is: it keeps its card instead of a made-up clip
            if sc.get("gentle"):  # 🌿 Dec 17 (rabbit test: the bird turned into a squirrel while moving)
                prompt = (what + ". " if what else "") + GENTLE
            clips.append({"prompt": prompt, "image": str(pics[i]) if pics[i] else None,
                          "seconds": min(MAX_CLIP_SECONDS, dur[i]), "out": str(work / f"clip_{i}.mp4"),
                          "keep": Keep.name("clip", [i, prompt, round(dur[i], 1), sc.get("image"), sc.get("draw"), sync]),
                          "raw": Keep.name("clip", ["raw", prompt, sc.get("image"), sc.get("draw"), sync])})  # (without the length: new words, same clip)
    clips.sort(key=lambda c: int(Path(c["out"]).stem.split("_")[1]) not in early.scenes)  # (the Short's clip first)
    early.waits_for = {c["out"] for c in clips}
    raw_of = {c["out"]: c["raw"] for c in clips}
    if clips:
        jobs.status(jid, progress=25, message=f"Making {len(clips)} AI video clip(s)")
    made = keep.clips(clips, work, early.clip_ready if early.on else None)
    early.clip_ready(None)  # (all clips are there, or they did not work)
    # 🎥 Dec 24 (Fik: "I picked 3 AI videos, only 2 moved"): a clip that came out almost STILL is made once more with a
    # stronger "move" prompt; the one that moves more is kept (no extra cost to the customer)
    if keep.old and job.get("base"):
        log(f"✏️ {len(keep.old)} AI clip(s) of your video are used again, not made again")
        jobs.status(jid, clips_kept=len(keep.old))
    still = [c for c in clips if c["out"] in made and c["out"] not in keep.old and clip_motion(c["out"]) < STILL_CLIP]
    if still:
        log(f"   🎥 {len(still)} AI clip(s) hardly moved — making them once more with stronger movement")
        again = [{**c, "prompt": STRONG_MOVE + c["prompt"], "out": c["out"].replace(".mp4", "_b.mp4")} for c in still]
        made2 = run_ltx(again, work)
        for c, c2 in zip(still, again):
            if c2["out"] in made2 and clip_motion(c2["out"]) > clip_motion(c["out"]):
                shutil.move(c2["out"], c["out"])
                keep.put(c["keep"], c["out"])
    # 🎥 Dec 20: scenes that should move but got no AI clip — marked, so a later try makes them again
    nomo = {i for i, sc in enumerate(scenes) if sc.get("motion") and i not in reuse and str(work / f"clip_{i}.mp4") not in made}
    if nomo:
        log(f"⚠️ AI motion missing on {len(nomo)} scene(s) ({LTX_ERROR[0][:120] or 'no clip'}) — camera moves instead; Try again makes them again")
    # 3b) 🎞️ Dec 27: the free real clips the customer said yes to (one that can't be read: its still picture with a camera move, never a stop)
    real = {}
    for i, sc in enumerate(scenes):
        if (sc.get("footage") or {}).get("key") and i not in reuse:
            f = work / f"real_{i}{Path(sc['footage']['key']).suffix}"
            if sc["footage"].get("shot"):  # 🛠️ Dec 28: a 3D scene (all of them together, below)
                continue
            try:
                s3.download_file(jobs.b, sc["footage"]["key"], str(f))
                if pic_size(f)[0] < 16 or media_seconds(f) < 1:
                    raise RuntimeError("no picture in it")
                real[i] = f
            except Exception as e:
                log(f"⚠️ scene {i + 1}: the free clip could not be opened ({str(e)[-150:]}) → its still picture")
    if todo3d:  # 🛠️ Dec 31: every different 3D film once, with the other machines
        ready3d, bad3d = shots3d(jobs, jid, scenes, todo3d, work, early.scenes)
        real.update(ready3d)
        for i, why in bad3d.items():
            nomo.add(i)  # (🔁 Try again makes it again)
            log(f"⚠️ scene {i + 1}: the 3D scene could not be made ({why}) → its still picture")
        for i in ready3d:  # 🖼️ thumbnails show the real 3D picture, not the sample
            try:
                still = work / f"still3d_{i}.jpg"
                sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{shot_start(scenes[i]['footage'], media_seconds(ready3d[i]), dur[i]) + dur[i] * 0.6:.2f}", "-i", str(ready3d[i]), "-frames:v", "1", "-q:v", "2", str(still)])
                if still.exists():
                    full[i] = still
                    for k, sc in enumerate(scenes):  # 🎬 (an opening / ending over this scene's picture gets it too)
                        if sc.get("card") in ("title", "end") and sc.get("image") and sc["image"] == scenes[i].get("image"):
                            full[k] = still
            except Exception as e:
                log(f"   (no still of 3D scene {i + 1}: {str(e)[-120:]})")
    if NOW["film"]:  # 👥 the helpers are free now (their GPU time counts in our cost). 🐞 Dec 31: they were sent away BEFORE the 3D films, so one machine drew them all
        film, NOW["film"] = NOW["film"], None
        film.close()
        hs, hn = film.clean()
        if hs:
            jobs.status(jid, helper_seconds=hs, helpers=hn, helper_usd=round(film.usd, 3))
            log(f"👥 {hn} other GPU machine(s) helped for {hs / 60:.0f} minutes together")
    early.all_ready()
    # 4) scenes -> segments
    logo = None
    if job.get("logo"):
        logo = work / f"logo{Path(job['logo']).suffix}"
        s3.download_file(jobs.b, job["logo"], str(logo))
    # 🎨 Dec 25 (Fik: "if the logo is red the graphics should be red… no logo: red"): the automatic color of every graphic
    job["gfx_look"] = {**(job.get("gfx_look") or {}), "_main": gfx_motion.logo_color(logo) or gfx_motion.RED,
                       "_logo": gfx_motion.logo_color(logo, real=True), "_lang": job.get("lang", "ti")}
    segs = []
    saved = {}  # i -> piece already in S3 (made in this try)

    def keep_piece(i, seg, last=False):
        """💾 Dec 19: every finished scene goes to S3 at once, with the list of pieces every 10 scenes."""
        try:
            if i not in reuse and i not in saved:
                key = f"{jobs.p}jobs/{jid}/segs/seg_{i:03d}.mp4"
                s3.upload_file(str(seg), jobs.b, key, ExtraArgs={"ContentType": "video/mp4"})
                saved[i] = {"fp": prints[i], "key": key, "dur": dur[i], **({"nomo": True} if i in nomo else {})}
            if last or OREGON or len(saved) % 10 == 0:  # (🏔️ the list too: this machine can be gone in 2 minutes)
                done = [reuse[k] | {"fp": prints[k]} if k in reuse else saved[k] for k in sorted(set(reuse) | set(saved))]
                jobs.put(f"{jobs.p}jobs/{jid}/segs/index.json", {"pieces": done, "base": job.get("base"), "partial": not last})
        except Exception as e:
            log(f"⚠️ could not keep scene {i + 1} yet: {str(e)[:150]}")

    def real_piece(i, sc, seg):
        try:
            shot = sc["footage"].get("shot") or {}
            start = shot_start(sc["footage"], media_seconds(real[i]), dur[i]) if shot else sc["footage"].get("from")
            segment_from_footage(real[i], start, narr[i], dur[i], seg, sc["footage"].get("part") == "close")
            if sc["footage"].get("sound"):
                try:
                    loud = work / f"seg_{i:03d}_s.mp4"
                    if battle_sound_on(seg, shot, start, dur[i], media_seconds(real[i]), loud) != seg:
                        os.replace(loud, seg)
                except Exception as e:
                    log(f"⚠️ scene {i + 1}: without the battle sounds ({str(e)[-150:]})")
            return True
        except Exception as e:
            log(f"⚠️ scene {i + 1}: the free clip did not work ({str(e)[-150:]}) → its still picture")
            return False

    def make_piece(i):
        """One finished scene: picture or clip + voice + graphics + presenter + headline."""
        sc = scenes[i]
        seg = work / f"seg_{i:03d}.mp4"
        clip = str(work / f"clip_{i}.mp4")
        if i in reuse:  # ✏️ unchanged scene of the video being edited: its old piece, as it was
            try:
                s3.download_file(jobs.b, reuse[i]["key"], str(seg))
                return seg
            except Exception as e:
                raise RuntimeError(f"could not get the kept scene {i + 1} ({e}); please try the edit again")
        if sc.get("card") == "sting":
            segment_sting(logo, (job.get("intro") or {}).get("name") or job.get("title", ""), seg)
            return seg
        if sc.get("card") == "own":
            segment_own_clip(owned[i][0], dur[i], seg)
            return seg
        if sc.get("card") == "logo" and i in talk:
            # the presenter says the intro / outro, full screen, with the channel name at the top
            segment_from_clip(talk[i], narr[i], dur[i], seg)
            if sc.get("name"):
                named = work / f"seg_{i:03d}_n.mp4"
                add_headline(seg, sc["name"], named)
                seg = named
        elif sc.get("card") == "logo":
            segment_logo_card(logo, sc.get("name", ""), narr[i], dur[i], seg, job.get("gfx_look"))
        elif sc.get("card") in ("title", "end"):
            segment_bookend(full.get(i) or pics[i], sc.get("big", ""), sc.get("small", ""), dur[i], seg, work,
                            {"logo": logo, "channel": sc.get("channel"), "sources": sc.get("sources"), "gfx": job.get("gfx_look"), "end": sc["card"] == "end"})
        elif clip in made:
            segment_from_clip(clip, narr[i], dur[i], seg, 1.35 if clip in keep.old else 1.0)
        elif i in real and real_piece(i, sc, seg):
            pass
        elif pics[i]:
            segment_from_picture(full.get(i) or pics[i], narr[i], dur[i], seg, sc.get("move") or "zoom_in")
        else:
            segment_card(narr[i], dur[i], seg)
        if not sc.get("card") and (sc.get("points") or sc.get("date")):  # 📝 points / date on the screen
            seg = add_points(seg, sc.get("points"), sc.get("date"), dur[i], work / f"seg_{i:03d}_p.mp4")
        if not sc.get("card") and sc.get("clock"):  # 🕔 Dec 30: the hour, top left
            try:
                seg = add_clock(seg, sc["clock"], sc.get("date"), dur[i], job.get("gfx_look"), work / f"seg_{i:03d}_k.mp4")
            except Exception as e:
                log(f"⚠️ the clock on scene {i + 1} skipped: {str(e)[-200:]}")
        if not sc.get("card") and sc.get("gfx"):  # 📊 Dec 19: a ready-made screen graphic (points, number, chart...)
            try:
                seg = add_gfx(seg, sc["gfx"], sc.get("text", ""), dur[i] - PADS.get(i, 0.0) * 0.5, job.get("gfx_look"), work / f"seg_{i:03d}_g.mp4", sc.get("people"))
            except Exception as e:
                log(f"⚠️ screen graphic on scene {i + 1} skipped: {str(e)[-200:]}")
        if not sc.get("card") and i in talk:  # corner mode: the presenter in a small box
            cornered = work / f"seg_{i:03d}_c.mp4"
            add_corner(seg, talk[i], cornered, pres_mask)
            seg = cornered
        if sc.get("label"):
            labeled = work / f"seg_{i:03d}_h.mp4"
            add_headline(seg, sc["label"], labeled)
            seg = labeled
        return seg

    # ⏱️ Dec 25 (Fik's film: 14 minutes, one scene after the other): several scenes at the same time (2 processors each)
    together = max(1, min(4, (os.cpu_count() or 2) // 2, len(scenes)))
    made_segs, n_ok = {}, 0
    with concurrent.futures.ThreadPoolExecutor(together) as pool:
        runs = {pool.submit(make_piece, i): i for i in range(len(scenes))}
        try:
            for f in concurrent.futures.as_completed(runs):
                i = runs[f]
                made_segs[i] = f.result()
                n_ok += 1
                keep_piece(i, made_segs[i])
                jobs.status(jid, progress=60 + int(30 * n_ok / len(scenes)), message=f"Putting the scenes together: {n_ok} of {len(scenes)} ready")
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise
    segs = [made_segs[i] for i in range(len(scenes))]
    # ✏️ Dec 30 (Fik's rule: "an edit makes only the part that was touched"): the voice and the raw AI clip of every scene stay with the film
    parts = {i: dict(reuse[i].get("parts") or {}) for i in reuse}
    for i in range(len(scenes)):
        if i in reuse:
            continue
        for kind, f, name in (("voice", work / f"voice_{i}.mp3", voice_of.get(i)), ("clip", work / f"clip_{i}.mp4", raw_of.get(str(work / f"clip_{i}.mp4")))):
            if not name or not f.exists() or (kind == "clip" and str(f) not in made) or (kind == "voice" and str(f) not in voiced):
                continue
            try:
                here = keep.have.get(name)
                if not (here and "/parts/" in here):  # (a kept one stays where it is)
                    here = f"{jobs.p}jobs/{jid}/parts/{name}{f'_{voiced[str(f)]:.3f}' if kind == 'voice' else ''}{f.suffix}"
                    s3.upload_file(str(f), jobs.b, here)
                parts.setdefault(i, {})[kind] = here
            except Exception as e:
                log(f"⚠️ could not keep the {kind} of scene {i + 1}: {str(e)[:120]}")
    # ✏️ keep every scene as its own piece (and its fingerprint), so a later edit remakes only what changed
    try:
        pieces = []
        for i, seg in enumerate(segs):
            key = reuse[i]["key"] if i in reuse else (saved[i]["key"] if i in saved else f"{jobs.p}jobs/{jid}/segs/seg_{i:03d}.mp4")
            if i not in reuse and i not in saved:
                s3.upload_file(str(seg), jobs.b, key, ExtraArgs={"ContentType": "video/mp4"})
            pieces.append({"fp": prints[i], "key": key, "dur": dur[i], **({"scene": scenes[i]["_k"]} if "_k" in scenes[i] else {}), **({"parts": parts[i]} if parts.get(i) else {}),
                           **({"nomo": True} if i in nomo or (i in reuse and reuse[i].get("nomo")) else {})})
        jobs.put(f"{jobs.p}jobs/{jid}/segs/index.json", {"pieces": pieces, "base": job.get("base")})
    except Exception as e:
        log(f"⚠️ could not keep the scene pieces: {e}")
    # 5) subtitles
    srt = make_srt(scenes, dur, job.get("subs") or "spoken") if job.get("subtitles", True) else ""
    final = work / "video.mp4"
    corner = bool(pres and pres.get("mode") == "corner" and (talk or reuse))
    # 🏷️ Dec 24: no small corner logo while a card shows the big one (or the customer's own intro plays)
    hide, quiet, at_ = [], [], 0.0
    for i, sc in enumerate(scenes):
        if sc.get("card") in ("logo", "title", "end", "own"):
            hide.append((at_, at_ + dur[i]))
        if sc.get("card") == "own":
            quiet.append((at_, at_ + dur[i]))
        at_ += dur[i]
    # 🔔 Dec 24: the small Subscribe graphic
    bell, bell_note = None, ""
    if job.get("yt_sub"):
        t_sub = subscribe_times(scenes, dur)
        if not t_sub:
            bell_note = "The Subscribe graphic was left out: there was no calm moment for it in this video."
        else:
            bell = {"at": t_sub, "lang": job.get("lang", "ti"), "channel": (job["yt_sub"] or {}).get("channel", ""),
                    "side": "right" if corner else "left", "gfx": job.get("gfx_look")}
            log(f"   🔔 Subscribe graphic at {', '.join(f'{t:.0f}' for t in t_sub)} s")
    ai_at, credits, straps, at_ = [], [], [], 0.0
    for i, sc in enumerate(scenes):  # 🤖 the scenes of a news video with a picture our AI made
        if job.get("ai_mark") and not sc.get("card") and (not sc.get("image") or re.match(r"(prev|fix)-", Path(str(sc["image"])).name)):
            ai_at.append((at_ + 0.2, at_ + dur[i] - 0.1))
        if (sc.get("gfx") or {}).get("type") == "lower":
            t_ = at_ + say_time(sc.get("text", ""), sc["gfx"].get("say"), dur[i], 0.5)
            straps.append((t_, min(at_ + dur[i], t_ + 6.0)))
        if (sc.get("footage") or {}).get("credit"):  # 🎞️
            credits.append((at_ + 0.2, at_ + dur[i] - 0.1, (MAYBE_MARKS.get(job.get("lang"), MAYBE_MARKS["en"]) if sc["footage"].get("maybe") else SHOT_MARKS.get(job.get("lang"), SHOT_MARKS["en"])) + (" · © OpenStreetMap contributors" if sc["footage"]["shot"].get("id") == "model" else "") if sc["footage"].get("shot") else "Video: " + sc["footage"]["credit"]))
        at_ += dur[i]
    sign = stage_print(job, dur)
    stage = stage_load(jobs, jid, sign, work) if job.get("quality") == "4k" else None  # ♻️ Dec 25: the last try got as far as 4K
    if stage:
        final = stage["hd"]
    else:
        assemble(segs, srt, logo, final, work, shift_subs=corner, hide_logo=hide, sub=bell, ai_at=ai_at, credits=credits, straps=straps)
    # 📺 Dec 15 (Fik): optional YouTube copy — the same video WITHOUT burned-in subtitles (YouTube shows the .srt files)
    clean = None
    if stage:
        clean = stage["clean"]
    elif job.get("youtube_copy") and srt:
        clean = work / "video_youtube.mp4"
        assemble(segs, "", logo, clean, work, shift_subs=False, hide_logo=hide, sub=bell, ai_at=ai_at, credits=credits, straps=straps)
    mix = None  # the music mix, so the YouTube copy gets the same music
    status_extra = {}
    if job.get("music"):  # 🎵 background music from our library
        jobs.status(jid, progress=95, message="Adding the music")
        t0, starts, ends, intro_i, outro_i = 0.0, {}, {}, None, None
        first_body = next((i for i, sc in enumerate(scenes) if not sc.get("card") or sc.get("card") == "sting"), len(scenes))
        for i, sc in enumerate(scenes):
            if sc.get("card") in ("logo", "title", "end", "own"):  # the opening cards before the story / the ending cards after it
                if i < first_body:
                    intro_i = 0
                    ends["intro"] = t0 + dur[i]
                elif outro_i is None:
                    outro_i = i
                    ends["body"] = t0
            elif sc.get("card") == "sting":
                starts.setdefault("next_sting", t0)
            else:
                starts[sc["_k"]] = starts.pop("next_sting", t0)
            t0 += dur[i]
        ends.setdefault("body", t0)
        ends["all"] = t0
        made_music = {}
        if job["music"].get("ai"):  # 🎼 a NEW song made for this video (its intro + outro use it too)
            song = ai_song
            if stage and stage["extra"].get("music_key"):  # ♻️ the song of the last try (never a second, different one)
                song = work / "music_ai.mp3"
                s3.download_file(jobs.b, stage["extra"]["music_key"], str(song))
            song = song or (own_song(jobs, jid, job, ends["all"], work) if stage else None)
            if song:
                made_music["@ai"] = song
                mkey = f"{jobs.p}jobs/{jid}/out/music.mp3"
                status_extra["music_key"] = mkey
                theme_to = (job["music"].get("ai") or {}).get("theme_to")
                if theme_to:  # 📺 Dec 18: the season's theme song — the next episodes reuse it
                    jobs.put(theme_to, {"key": mkey, "season": job["music"]["ai"].get("season"), "job": jid})
        parts = without_music(music_times(job["music"], len(job["scenes"]), starts, ends, intro_i, outro_i), quiet)
        if job["music"].get("ai") and "@ai" not in made_music:
            parts = []  # the AI song could not be made: the video stays without music (said in the note)
            status_extra["music_note"] = "We tried twice, but the AI music could not be made this time, so the video has no music. You can add a song: My videos → Change music (free)."
        if parts:
            # keep a copy without music (and where each part starts), so "Change music" only mixes again
            master = f"{jobs.p}jobs/{jid}/master/"
            if not stage:
                s3.upload_file(str(final), jobs.b, master + "nomusic.mp4")
            jobs.put(master + "times.json", {"starts": {str(k): v for k, v in starts.items()}, "ends": ends,
                                             "intro_i": intro_i, "outro_i": outro_i, "scenes": len(job["scenes"]), "quiet": quiet})
            with_music = work / "video_music.mp4"
            mix = (parts, music_files(jobs, parts, work, made_music), job["music"].get("volume", "low"))
            if not stage:
                add_music(final, *mix, with_music)
                final = with_music
            if clean and not stage:
                clean_music = work / "video_youtube_music.mp4"
                add_music(clean, *mix, clean_music)
                clean = clean_music
            status_extra["music_master"] = True
    keys = [f"{jobs.p}jobs/{jid}/out/video.mp4"]
    jobs.status(jid, real_seconds=round(media_seconds(final)))  # ⏱️ Dec 31: teaches the page how long films really get
    hd_final = final  # thumbnails are made from the HD copy (fast); 4K is only for the video itself
    thumb_src = clean if clean else hd_final  # 🖼️ Dec 23 (Fik, RSF): the copy WITHOUT subtitles when there is one
    if job.get("quality") == "4k" and not stage:
        jobs.status(jid, progress=95, message="Keeping your finished HD film safe")
        stage_save(jobs, jid, sign, final, clean, status_extra)
    made_4k = False
    if stage and stage["uhd"]:  # ♻️ 4K was finished too
        final = work / "video_4k_kept.mp4"
        s3.download_file(jobs.b, keys[0], str(final))
        if clean:
            clean = work / "video_youtube_kept.mp4"
            s3.download_file(jobs.b, f"{jobs.p}jobs/{jid}/out/video_youtube.mp4", str(clean))
        if stage["uhd"].get("note"):
            status_extra["uhd_note"] = stage["uhd"]["note"]
    elif job.get("quality") == "4k":  # 📺 Dec 14: 4K for every video kind
        jobs.status(jid, progress=96, message="Making it 4K (AI sharpening every frame)")
        uhd = upscale_4k(final, work, jobs, jid, limit=15 if job.get("delivery") == "fast" else None)  # 🚀 Fast: shorter 4K
        made_4k = bool(uhd)
        if uhd:
            final, was_fast = uhd
            if was_fast:
                status_extra["uhd_note"] = "4K was finished the fast way (to keep your wait short), so some parts are less sharp."
            if clean:  # the YouTube copy is sharpened too (its own pass)
                (work / "yt").mkdir(exist_ok=True)
                c4 = upscale_4k(clean, work / "yt", None, None, limit=8)  # (2nd copy: short limit, so 4K never doubles the wait)
                clean = c4[0] if c4 else clean
        else:
            status_extra["uhd_note"] = "4K could not be made this time, so you got the HD video — tell us and we refund the 4K extra."
    s3.upload_file(str(final), jobs.b, keys[0], ExtraArgs={"ContentType": "video/mp4"})
    if srt:
        keys.append(f"{jobs.p}jobs/{jid}/out/subtitles.srt")
        s3.put_object(Bucket=jobs.b, Key=keys[1], Body=srt.encode(), ContentType="text/plain; charset=utf-8")
    if clean:  # 📺 the YouTube copy + one subtitle file per language, to upload as YouTube captions
        k = f"{jobs.p}jobs/{jid}/out/video_youtube.mp4"
        s3.upload_file(str(clean), jobs.b, k, ExtraArgs={"ContentType": "video/mp4"})
        keys.append(k)
        files = {job.get("lang", "ti"): make_srt(scenes, dur, "spoken")}
        if any(sc.get("sub") for sc in scenes):
            files["en"] = make_srt(scenes, dur, "en")
        for code, text in files.items():
            k = f"{jobs.p}jobs/{jid}/out/captions_{code}.srt"
            s3.put_object(Bucket=jobs.b, Key=k, Body=text.encode(), ContentType="text/plain; charset=utf-8")
            keys.append(k)
    if job.get("quality") == "4k" and made_4k:  # ♻️ from here on a new try starts after 4K
        info = jobs.get(f"{jobs.p}jobs/{jid}/stage/stage.json")
        if info and info.get("print") == sign:
            jobs.put(f"{jobs.p}jobs/{jid}/stage/stage.json", {**info, "uhd": {"note": status_extra.get("uhd_note", "")}})
    if job.get("upright_copy"):  # 📱 the whole film upright, for TikTok and Facebook
        jobs.status(jid, progress=97, message="Making your TikTok / Facebook copy")
        try:
            k = f"{jobs.p}jobs/{jid}/out/{UPRIGHT}"
            s3.upload_file(str(upright_copy(hd_final, job.get("title", ""), job.get("lang", "ti"), work / UPRIGHT, work, job["gfx_look"]["_main"])),
                           jobs.b, k, ExtraArgs={"ContentType": "video/mp4"})
            keys.append(k)
        except Exception as e:  # never lose the film because of its copy
            log(f"⚠️ upright copy: {str(e)[-300:]}")
            status_extra["upright_note"] = "The TikTok / Facebook copy could not be made this time (your video is complete). Make it again from the video's page, free."
    # 🖼️ 4 thumbnail choices + 📱 a 30-second Short, for every video kind (news, story, ad, docu, animation, series)
    jobs.status(jid, progress=97, message="Designing your thumbnails")
    thumbs, short, short_note = share_kit(jobs, jid, job, scenes, dur, segs, narr, full, made, reuse, thumb_src, logo, mix, work, real, early.finish())
    if not thumbs:  # the designs could not be made: the simple ones
        thumbs = make_thumbs(thumb_src, scenes, dur, job.get("title", ""), logo, work, subs_in=not clean and bool(job.get("subtitles", True)))
    if short:
        k = f"{jobs.p}jobs/{jid}/out/short.mp4"
        s3.upload_file(str(short), jobs.b, k, ExtraArgs={"ContentType": "video/mp4"})
        keys.append(k)
    for th in thumbs:
        k = f"{jobs.p}jobs/{jid}/out/{th.name}"
        s3.upload_file(str(th), jobs.b, k, ExtraArgs={"ContentType": "image/jpeg"})
        keys.append(k)
    if status_extra.get("music_key"):
        keys.append(status_extra["music_key"])
    missing = len(clips) - len(made)
    notes = [f"{missing} AI clip(s) could not be made; those scenes use the picture instead."] if missing else []
    if status_extra.get("music_note"):
        notes.append(status_extra["music_note"])
    if status_extra.get("uhd_note"):
        notes.append(status_extra["uhd_note"])
    if status_extra.get("upright_note"):
        notes.append(status_extra["upright_note"])
    if pres and pres.get("note"):
        notes.append(pres["note"])
    if bell_note:
        notes.append(bell_note)
    if short_note:
        notes.append(short_note)
    jobs.status(jid, ai_clips_made=len(made), ai_drawn=len(want))  # 👑 for the owner's real cost
    if status_extra:
        jobs.status(jid, **status_extra)
    if job.get("quality") == "4k":
        stage_clear(jobs, jid)
    keep.clear()
    return keys, " ".join(notes)


def run_voice_card(job, work):
    """🧪 A new blended voice card + test samples (voice_card.py). Returns {"card": key, "samples": [keys]}."""
    py = setup_tts()
    f = work / "card_job.json"
    f.write_text(json.dumps(job, ensure_ascii=False))
    env = dict(os.environ, BUCKET=BUCKET)
    base = job.get("lang_base") or (Jobs(BUCKET, "studio/").get("studio/config/base.json", {}) or {}).get("base")
    if base:  # 🧠 test the voice on a newer language model (e.g. training/v3/studio/model)
        env["BASE"] = base
    out = sh([str(py), str(HERE / "voice_card.py"), str(f)], env=env)
    res = {"card": "", "samples": []}
    for line in out.splitlines():
        if line.startswith("CARD "):
            res["card"] = line[5:].strip()
        elif line.startswith("SAMPLE "):
            res["samples"].append(line[7:].strip())
    return res


def do_voicecard(jobs, jid, job, work):
    """🧪 Owner job: blend speakers into a new AI voice card and read test sentences with it (and with the base)."""
    jobs.status(jid, status="running", progress=10, message="Listening to every speaker (about 10 minutes)")
    res = run_voice_card({**job, "samples_prefix": f"{jobs.p}jobs/{jid}/out/"}, work)
    if not res["card"]:
        raise RuntimeError("the voice card was not made")
    # 🎙️ the new voice appears on the Owner page (Voices tab), hidden from customers until the owner switches it on
    key = f"{jobs.p}config/voices.json"
    cfg = jobs.get(key, {}) or {}
    rows = [v for v in cfg.get("voices", []) if v.get("id") != job["name"]]
    sample = next((k for k in res["samples"] if k.endswith(f"sample_{job['name']}.mp3")), "")
    rows.append({"id": job["name"], "name": job.get("label") or job["name"], "note": job.get("note", ""),
                 "public": False, "sample": sample})
    jobs.put(key, {"voices": rows})
    return res["samples"], f"Voice card saved: {res['card']}"


def do_styleclips(jobs, jid, job, work):
    """🎙️ Owner job (Dec 21): find the journalist's best storytelling / news / lively clips (style_clips.py) and let the
    AI read a test line in each style, so Fik can listen and pick her style cards."""
    jobs.status(jid, status="running", progress=10, message={"blendtry": "Making and testing the new voices", "stylecards": "Reading every voice in every style and language"}.get(job["kind"], "Listening to all her recordings (about 20 minutes)"))
    py = setup_tts()
    f = work / "style_job.json"
    f.write_text(json.dumps({**job, "out": f"{jobs.p}jobs/{jid}/out/"}, ensure_ascii=False))
    script = {"blendtry": "blend_try.py", "stylecards": "style_cards.py"}.get(job["kind"], "style_clips.py")  # 🎙️ blendtry: her narration, another girl's sound · stylecards: Hana/Zuri/Ayana per style
    out = sh([str(py), str(HERE / script), str(f)], env=dict(os.environ, BUCKET=BUCKET))
    samples = [l[7:].strip() for l in out.splitlines() if l.startswith("SAMPLE ")]
    rep = next((l[7:] for l in out.splitlines() if l.startswith("REPORT ")), "{}")
    jobs.status(jid, report=json.loads(rep))
    if not samples:
        raise RuntimeError("no style clips were made")
    return samples, f"{len(samples)} clips ready"


def do_voicelearn(jobs, jid, job, work):
    """🎧 Owner job (Dec 26, Fik: "let's start build learning"): the journalist's pauses, the film sentences read in different ways, the hard words
    practiced and scored by the listening AI, and blind pairs for Fik (voice_learn.py). Nothing is trained or switched here."""
    jobs.status(jid, status="running", progress=5, message="Listening to the journalist, then practicing hard words (about 45 minutes)")
    py, f = setup_tts(), work / "learn_job.json"
    job = {**job, "out": f"{jobs.p}jobs/{jid}/out/", "film": {**STYLE_TUNE["docu"]}}
    env, samples, rep = voice_env("ti"), [], None
    runs = [("all", env)]
    if env.get("BASE") and env["BASE"] != "training/v2/full/model":  # 🧠 our voice tests always used the first brain, the films use the approved one
        runs.append(("old_brain", {k: v for k, v in env.items() if k != "BASE"}))
    for part, e in runs:
        f.write_text(json.dumps({**job, "part": part, "seed": f"{jid}-{part}"}, ensure_ascii=False))
        out = sh([str(py), str(HERE / "voice_learn.py"), str(f)], env=e)
        samples += [l[7:].strip() for l in out.splitlines() if l.startswith("SAMPLE ")]
        r = json.loads(next((l[7:] for l in out.splitlines() if l.startswith("REPORT ")), "{}"))
        if part == "all":
            rep = r
            jobs.status(jid, progress=90, report=rep, message="Hard words practiced; almost ready")
        else:
            for v, x in (r.get("blind") or {}).items():
                rep["blind"].setdefault(v, {}).update(brain=x["brain"], clear_brain=x["clear"])
    jobs.status(jid, report=rep)
    if not samples:
        raise RuntimeError("the listening lesson made no readings")
    return samples, f"{len(rep.get('pairs') or [])} pairs ready to listen"


def do_avatartest(jobs, jid, job, work):
    """🧑‍💼 Owner test (Dec 27, ads only): one invented face reads the same words in two talking-avatar programs (avatar_job.py)."""
    import importlib
    import avatar_job
    importlib.reload(avatar_job)  # (a newer copy may have come from S3 while this machine was on)
    jobs.status(jid, status="running", progress=5, message="Reading the words with your voice")
    voice, photo, kept = work / "voice.mp3", work / "photo.jpg", {}
    if job.get("sound_from"):  # 🔁 one program again: exactly the voice of the avatar that is ready already (fair, and nothing is read twice)
        old = work / "ready.mp4"
        s3.download_file(jobs.b, job["sound_from"], str(old))
        voice = work / "voice.wav"
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(old), "-vn", str(voice)])
        kept = job.get("ready") or {}
    else:
        it = {"text": job["text"], "voice": job["voice"], "out": str(voice), "tune": STYLE_TUNE["ad"], "lang": job.get("lang", "ti")}
        if str(voice) not in run_voice(voice_items(job, [it]), work):
            raise RuntimeError("the voice could not be made: " + VOICE_ERROR[0])
    s3.download_file(jobs.b, job["photo"], str(photo))

    def upload(path):
        key = f"{jobs.p}jobs/{jid}/out/{Path(path).name}"
        s3.upload_file(str(path), jobs.b, key, ExtraArgs={"ContentType": "video/mp4"})
        return key
    keys, rep = avatar_job.make(job, photo, voice, work, sh, log, lambda p, m, r=None: jobs.status(jid, progress=p, message=m, **({"report": r} if r else {})), upload)
    if not keys:
        jobs.status(jid, report=rep)
        raise RuntimeError("no avatar was made: " + " | ".join(str(x.get("error"))[-140:] for x in rep["programs"].values()))
    if kept:
        rep["programs"] = {**kept, **rep["programs"]}
        keys = [job["sound_from"]] + keys
    jobs.status(jid, report=rep)
    return keys, f"{len(keys)} talking avatar(s) ready"


# 🔤 Dec 31 (Fik: "the map should be Tigrinya only"): the words on a 3D scene in the film's language (Fik checks the Tigrinya)
SHOT_MARKS = {"en": "3D reconstruction · made with AI", "ti": "ብ3D ዳግም ዝተሰርሐ ምስሊ · ብAI", "am": "በ3D እንደገና የተሰራ ምስል · በAI", "so": "Dib-u-dhis 3D ah · AI ayaa sameeyay", "sw": "Imeundwa upya kwa 3D · kwa AI"}
# ❓ Dec 31: a scene about something that did NOT happen (a plan, a fear, a question) must not say "reconstruction"
MAYBE_MARKS = {"en": "Scenario · 3D made with AI", "ti": "ተኽእሎ · ብ3D · ብAI", "am": "ሊሆን የሚችል · በ3D · በAI", "so": "Wax dhici kara · 3D · AI", "sw": "Hali inayowezekana · 3D · AI"}
SHOT_HIT = {"strike": 3.1, "falls": 2.5}  # 💥 the second of the explosion (HIT_T in scene3d_battle.py, HIT in battle_sound.py)
CITY_VERSION = 1  # 🏙️ the same for scene3d_city.py
MAP_VERSION = 4  # 🗺️ (one higher = every 3D map is drawn again: after a change of scene3d_map.py that people see)
WORLD_VERSION = 1  # 🚗✈️🚢 (the same for scene3d_world.py)
BATTLE_VERSION = 1  # 🔥🌉 (the same for scene3d_battle.py)
SHOT_VERSION = 1  # 🛠️ (one higher = every 3D scene is drawn again: only after a change of scene3d_scene.py that people see)


def shot_start(foot, have, seconds):
    """The second of the 3D film where this scene begins: its end (the gate, the attack), or the moment the plan chose (part)."""
    rest, shot = max(0.0, have - seconds - 0.1), foot["shot"]
    start = {"start": 0.0, "mid": rest / 2, "close": rest / 2}.get(foot.get("part"), rest)
    if shot.get("act") in SHOT_HIT:  # 💥 a short scene must still show the explosion
        start = min(start, SHOT_HIT[shot["act"]] - min(1.3, seconds * 0.35))
    return max(0.0, start)


def shot_file(shot):
    """The name of this 3D film in shots3d/: the same choice = the same film."""
    if shot.get("id") == "map":  # 🗺️ the same places = the same film
        import hashlib
        return "map-" + hashlib.sha256(json.dumps(shot, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16] + f"-v{MAP_VERSION}.mp4"
    if shot.get("id") == "model":  # 🏙️ the same square of the same town, seen the same way
        import hashlib
        return "model-" + hashlib.sha256(json.dumps(shot, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16] + f"-v{CITY_VERSION}.mp4"
    if shot.get("id") in ("cars", "plane", "ship", "train", "village", "heli", "tank", "march"):
        return "-".join(str(shot[k]) for k in ("id", "place", "kind", "act", "cam", "force", "light") if shot.get(k)) + f"-v{WORLD_VERSION}.mp4"
    if shot.get("id") in ("battle", "bridge"):  # 🔥🌉 Dec 30
        return "-".join(str(shot[k]) for k in ("id", "act", "cam", "force", "light") if shot.get(k)) + f"-v{BATTLE_VERSION}.mp4"
    return "-".join(str(shot[k]) for k in ("id", "size", "flag", "light", "force", "cam") if shot.get(k)) + f"-v{SHOT_VERSION}.mp4"  # (no cam = the first camera: the films made before stay)


def with_city(jobs, shot, work):
    """🏙️ The model of a town needs its houses and streets: the file the customer saw as a preview (not there = asked from OpenStreetMap now)."""
    if shot.get("id") != "model":
        return shot
    key, f = f"{jobs.p}city/{float(shot['lat']):.5f}_{float(shot['lon']):.5f}_{shot['size']}-v1.json", Path(work) / "city.json"
    try:
        s3.download_file(jobs.b, key, str(f))
    except Exception:
        import city_data
        got = city_data.fetch(float(shot["lat"]), float(shot["lon"]), shot["size"], 90)
        f.write_text(json.dumps(got))
        jobs.put(key, got)
    return {**shot, "file": str(f)}


def shot3d(jobs, jid, shot, work, i, say=None):
    """🛠️ Dec 28 (Fik: 3D motion in the Studio): 8 seconds of 3D film for one scene. The same choice is drawn once and kept for everybody: there is nothing of a customer in it."""
    import importlib
    import scene3d_job
    importlib.reload(scene3d_job)
    key, f = f"{jobs.p}shots3d/{shot_file(shot)}", work / f"shot_{i}.mp4"
    try:
        s3.download_file(jobs.b, key, str(f))
        if media_seconds(f) > 7:
            log(f"🛠️ scene {i + 1}: this 3D scene was made before, nothing to draw")
            return f
    except Exception:
        pass
    part = work / f"shot_{i}"
    part.mkdir(exist_ok=True)
    film, rep = scene3d_job.film({"frames": 336 if shot.get("id") == "map" or shot.get("cam") == "clouds" else 192, "shot": with_city(jobs, shot, part), "plain": True, "limit_min": 75 if shot.get("size") == "war" else 40}, part, sh, log, say or (lambda p, m: jobs.status(jid, message=f"3D scene {i + 1}: {m}")))
    log(f"🛠️ scene {i + 1}: 3D scene drawn in {rep['drawing_s']} s ({rep['frame_s']} s a picture)")
    shutil.move(str(film), str(f))
    shutil.rmtree(part, ignore_errors=True)
    s3.upload_file(str(f), jobs.b, key, ExtraArgs={"ContentType": "video/mp4"})
    return f


def shots_plan(scenes, todo, early=()):
    """→ {3D film: its first scene} (the scenes of the Short first), {3D film: all its scenes}"""
    first, twins = {}, {}
    for i in todo:
        name = shot_file(scenes[i]["footage"]["shot"])
        twins.setdefault(name, []).append(i)
        first.setdefault(name, i)
    return dict(sorted(first.items(), key=lambda x: (not set(twins[x[0]]) & set(early), x[1]))), twins


def post_shots(film, scenes, todo, early=()):
    """🛠️👥 Dec 31 (Fik: "can the 3D run on a different GPU while the AI motion video runs?"): the helpers get the 3D films right at the start; this machine
    reads the voice and makes the AI clips meanwhile."""
    first, _ = shots_plan(scenes, todo, early)
    film.post("shots", [{"id": f"s{i}", "shot": scenes[i]["footage"]["shot"]} for i in first.values()], shots=True)


def shots3d(jobs, jid, scenes, todo, work, early=()):
    """🛠️👥 Dec 31 (Fik: "every scene a 3D model"): all the 3D scenes of a film. todo = scene numbers. One 3D film that stands on several scenes is drawn once;
    more than one film = the other GPU machines draw too. → ({scene: file}, {scene: why it failed})"""
    first, twins = shots_plan(scenes, todo, early)
    n, done, got, bad, film = len(first), [0], {}, {}, NOW["film"]
    names = {f"s{i}": name for name, i in first.items()}  # (the part's id → the 3D film)

    def one(name):
        i = first[name]
        say = lambda p, m: jobs.status(jid, progress=45 + int(14 * min(n, done[0]) / n), message=f"3D film {min(n, done[0] + 1)} of {n}: {m}")
        for try_ in (1, 2) if n > 5 else (1,):  # (a long 3D film: one bad moment of the graphics card must not cost a scene)
            try:
                got[name] = shot3d(jobs, jid, scenes[i]["footage"]["shot"], work, i, say)
                bad.pop(name, None)
                break
            except Exception as e:
                bad[name] = str(e)[-400:]
        done[0] += 1
    if film:
        if not film.about.get("shots"):
            post_shots(film, scenes, todo, early)
        film.open("shots", clips=0)
        done[0] = len(film.finished("shots"))
        mine = [k for k in names if film.take("shots", k) and (one(names[k]) or True)]
        done[0] = max(done[0], len(film.finished("shots") - set(mine)) + len(mine))
        left = set(names) - set(mine)
        if left:
            log(f"👥 {len(left)} of {n} 3D films are drawn by other GPU machines")
            jobs.status(jid, message=f"3D films: {len(mine)} of {n} drawn here, the last ones come from the other machines")

        def fetch(k, note):
            one(names[k])  # (it lies in shots3d/ now: only a download)
        for k in sorted(film.collect("shots", left, fetch, limit=85 * 60)):
            one(names[k])
    else:
        for name in first:
            one(name)
    return ({i: got[name] for name, l in twins.items() if name in got for i in l}, {i: bad.get(name, "not made") for name, l in twins.items() if name not in got for i in l})


def help_shots(film, tasks, work):
    """👥 A helper draws 3D films; each one goes to shots3d/, where the main machine takes it."""
    mine, told, jobs = set(), set(), Jobs(film.m.b, film.m.p)
    take = helper_take(film, "shots", mine)
    try:
        for t in tasks:
            a = take(t["id"])
            if a == "stop":
                break
            if a != "yes":
                continue
            asked = [time.time()]

            def say(p, m):
                """Another customer waits: a 3D film that is not half ready is left to the main machine (else he waits up to 25 minutes)."""
                if p < 50 and time.time() - asked[0] > 45:
                    asked[0] = time.time()
                    if share.should_leave(film.m, film.jid):
                        raise RuntimeError("this machine goes to another customer")
            try:
                shot3d(jobs, film.jid, t["shot"], work, int(t["id"][1:]), say).unlink(missing_ok=True)
                film.done("shots", t["id"], ok=True)
            except Exception as e:
                film.done("shots", t["id"], ok=False, why=str(e)[-200:])
            told.add(t["id"])
    finally:
        for k in mine - told:  # never leave the main machine waiting
            film.done("shots", k, ok=False, why="helper stopped")


def do_scene3d(jobs, jid, job, work):
    """🛠️ Owner test (Dec 28): a short 3D film by Blender on our graphics card (scene3d_job.py). Not for customers yet."""
    import importlib
    import scene3d_job
    importlib.reload(scene3d_job)
    for f in ("scene3d_mark.png", "scene3d_title.png"):  # (only *.py files come with the machine)
        s3.download_file(jobs.b, f"{jobs.p}worker/{f}", str(HERE / f))
    try:
        film, rep = scene3d_job.film({**job, "shot": with_city(jobs, job.get("shot") or {}, work)}, work, sh, log, lambda p, m: jobs.status(jid, status="running", progress=p, message=m))
    except Exception as e:
        jobs.status(jid, report={"error": str(e)[-1800:]})  # (owner_error keeps only the last 300 letters)
        raise
    key = f"{jobs.p}jobs/{jid}/out/{film.name}"
    s3.upload_file(str(film), jobs.b, key, ExtraArgs={"ContentType": "video/mp4"})
    jobs.status(jid, report=rep)
    return [key], "The 3D test is ready"


@contextlib.contextmanager
def counting(jobs, jid, a, b, minutes, words, every=30):
    """⏳ Jan 1 (Fik: "still in 20?"): one long silent step still counts: the percent goes from a to b by the time it should take, with the minutes left."""
    t, stop = time.time(), threading.Event()

    def tell():
        gone = (time.time() - t) / 60
        left = round(minutes - gone)
        jobs.status(jid, progress=a + int((b - a) * min(.97, gone / minutes)), message=f"{words}: " + (f"about {left} minutes left" if left > 1 else "almost ready, a little longer than we thought" if left < -2 else "almost ready"))

    def go():
        while not stop.wait(every):
            try:
                tell()
            except Exception:
                pass  # (only words: never stop an ad for them)
    tell()
    th = threading.Thread(target=go, daemon=True)
    th.start()
    try:
        yield
    finally:
        stop.set()
        th.join(timeout=10)


def do_ad(jobs, jid, job, work):
    """📣 Dec 27 (Fik): the professional ad: voice → the talking avatar (one side) → the moving page with the numbers (other side), wide + upright → our own music.
    The voice and the avatar are kept (ad_kept/<print>), so an edit or 🔁 Try again never reads or draws the same thing twice."""
    import hashlib
    import importlib
    import ad_page
    import ad_film
    import avatar_job
    for m in (ad_page, ad_film, avatar_job):  # (a newer copy may have come from S3 while this machine was on)
        importlib.reload(m)
    ad = job["pro_ad"]
    parts, lang = ad["parts"], job.get("lang", "ti")
    sign = lambda *x: hashlib.sha256(json.dumps([job.get("owner"), *x], ensure_ascii=False).encode()).hexdigest()[:32]

    def kept(name, path):
        try:
            s3.download_file(jobs.b, f"{jobs.p}ad_kept/{name}", str(path))
            return True
        except Exception:
            return False

    def keep(path, name):
        s3.upload_file(str(path), jobs.b, f"{jobs.p}ad_kept/{name}")
    # 1 the voice
    jobs.status(jid, status="running", progress=8, message="Reading your ad")
    files, items = [], []
    tune = with_speed(STYLE_TUNE["ad"], job)
    for i, p in enumerate(parts):
        f = work / f"say_{i}.mp3"
        words = p.get("sounds") or p["say"]  # 🔤 people see Meksova, the voice reads መክሶቫ
        files.append((f, sign("voice", words, p.get("take") or 0, job["voice"], job.get("speed") or 1, lang)) if p["say"] else None)
        if p["say"] and not kept(files[i][1] + ".mp3", f):
            items.append({"text": words, "voice": job["voice"], "out": str(f), "tune": tune, "lang": lang})
    if items:
        done = run_voice(voice_items(job, items), work)
        for it in items:
            if it["out"] not in done:
                raise CustomerError("The voice could not read one line of your ad. Press 🔁 Try again, no new payment.", VOICE_ERROR[0])
            i = int(Path(it["out"]).stem.split("_")[1])
            keep(files[i][0], files[i][1] + ".mp3")
    secs = [media_seconds(f[0]) if f else 0.0 for f in files]
    line = ad_film.timeline(parts, secs)
    talkers = ad_film.groups(line) if ad.get("avatar") else []
    if not talkers:
        line = [{**p, "face": False} for p in line]
    voice = ad_film.speech(line, [f and f[0] for f in files])
    # 2 the avatar
    clips = []
    if talkers:
        photo = work / "avatar_photo"
        s3.download_file(jobs.b, ad["avatar"]["key"], str(photo))
        todo = []
        for g, (a, b) in enumerate(talkers):
            start, end = line[a]["from"], line[b]["to"]
            wav, mp4 = work / f"talk_{g}.wav", work / f"avatar_{g}_kept.mp4"
            ad_film.write_wav(wav, voice[int(start * 48000):int(end * 48000)])
            name = "avatar-" + sign("avatar", ad["avatar"]["key"], [files[i] and files[i][1] for i in range(a, b + 1)], [round(line[i]["to"] - line[i]["from"], 3) for i in range(a, b + 1)]) + ".mp4"
            have = kept(name, mp4)
            clips.append({"from": start, "to": end, "file": mp4, "name": name})
            if not have:
                todo.append((clips[-1], wav))
        if todo:
            talking = sum(c["to"] - c["from"] for c, _ in todo)

            def ready(i, f):
                """kept at once: 🔁 Try again never draws it a second time"""
                todo[i][0]["file"] = f
                keep(f, todo[i][0]["name"])
            try:
                with counting(jobs, jid, 20, 68, 4 + talking * 0.95 + 1.5 * (len(todo) - 1), "Your presenter is learning to say it"):
                    avatar_job.talk(photo, [w for _, w in todo], ad["avatar"]["prompt"], work, sh, log, ready)
            except RuntimeError as e:
                raise CustomerError("Your presenter could not talk this time. Press 🔁 Try again, no new payment. The voice and the finished parts are kept.", str(e))
    # 3 the moving page, filmed in both shapes
    shown = []
    for g, c in enumerate(clips):
        folder = work / f"face_{g}"
        folder.mkdir(exist_ok=True)
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(c["file"]), *(["-vf", "unsharp=5:5:0.6"] if ad.get("face_full") else []), "-q:v", "2", str(folder / "%05d.jpg")])
        shown.append({"from": c["from"], "to": c["to"], "fps": avatar_job.FPS, "n": len(list(folder.glob("*.jpg"))), "dir": folder.as_uri()})

    def as_data(key):
        """a customer's picture inside the page (any format the browser knows)"""
        f = work / ("pic_" + hashlib.sha256(key.encode()).hexdigest()[:10] + Path(key).suffix)
        s3.download_file(jobs.b, key, str(f))
        kind = {".png": "png", ".webp": "webp"}.get(f.suffix, "jpeg")
        return f"data:image/{kind};base64," + __import__("base64").b64encode(f.read_bytes()).decode()
    pics = {p["pic"]: as_data(p["pic"]) for p in parts if p.get("pic")}
    logo_file = work / ("pic_" + hashlib.sha256(job["logo"].encode()).hexdigest()[:10] + Path(job["logo"]).suffix) if job.get("logo") else None
    logo_data = as_data(job["logo"]) if logo_file else None
    color = ad.get("color") or (gfx_motion.logo_color(logo_file) if logo_file else None) or gfx_motion.RED  # (Fik's rule: the logo's own color, no logo = red)
    spec = {"name": ad["name"], "color": color, "side": ad.get("side", "right"), "full": bool(ad.get("face_full")), "motif": ad.get("motif"), "caps": bool(job.get("subtitles", True)), "note": ad.get("note") or "",
            "pill": ad.get("pill"), "logo": logo_data, "pics": pics, "parts": line, "clips": shown,
            "face": (Path(shown[0]["dir"][7:]) / "00001.jpg").as_uri() if shown else None}
    jobs.status(jid, progress=70, message="Filming your ad")
    py = ad_film.setup_browser(sh, log)
    bed = ad_film.music(line, ad.get("music", "upbeat"))
    sound = work / "ad_sound.wav"
    ad_film.write_wav(sound, ad_film.mix(voice, bed))
    keys = []

    def up(path, name, kind):
        k = f"{jobs.p}jobs/{jid}/out/{name}"
        s3.upload_file(str(path), jobs.b, k, ExtraArgs={"ContentType": kind})
        keys.append(k)
    for n, (shape, name) in enumerate((("wide", "video.mp4"), ("tall", UPRIGHT))):
        say = lambda pct, n=n, shape=shape: jobs.status(jid, progress=70 + 12 * n + round(pct * .12), message=f"Filming your ad {'for YouTube (wide)' if shape == 'wide' else 'for Facebook and TikTok (upright)'}: {pct}%")
        final = ad_film.with_sound(ad_film.film(py, spec, shape, work, say=say), sound, work / f"final_{shape}.mp4", -16 if any(secs) else -27)
        if shape == "wide" and job.get("quality") == "4k":
            jobs.status(jid, progress=82, message="Making it 4K")
            uhd = upscale_4k(final, work, None, None, limit=15)
            final = uhd[0] if uhd else final
        up(final, name, "video/mp4")
    jobs.status(jid, progress=96, message="Making the thumbnails")
    try:  # the 4 strongest moments: the opening, two in the middle, the end
        pick = sorted({0, len(line) - 1, *[i for i, p in enumerate(line) if p["type"] in ("price", "count", "photo", "list", "screen", "ring", "bars", "line", "checks")][:2]})
        for i, f in enumerate(ad_film.stills(py, spec, "wide", [line[i]["from"] + (line[i]["to"] - line[i]["from"]) * .8 for i in pick], work)):
            up(f, f"thumb_{i + 1}.jpg", "image/jpeg")
    except Exception as e:
        log(f"⚠️ thumbnails: {str(e)[-200:]}")
    return keys, ""


def run_align(job, work):
    """📐 Line up readings with their texts (align_job.py). Returns the PAIR lines and the manifest line."""
    py = setup_tts()
    f = work / "align_job.json"
    f.write_text(json.dumps(job, ensure_ascii=False))
    out = sh([str(py), str(HERE / "align_job.py"), str(f)], env=dict(os.environ, BUCKET=BUCKET))
    return [l for l in out.splitlines() if l.startswith(("PAIR", "AITEXT", "MANIFEST"))]


def do_align(jobs, jid, job, work):
    """📐 Owner job: cut each reading into sentence clips that match the text, for voice training."""
    jobs.status(jid, status="running", progress=10, message="Lining up the texts with the audio (about 10 minutes)")
    lines = run_align(job, work)
    man = next((l for l in lines if l.startswith("MANIFEST ")), "")
    if not man:
        raise RuntimeError("no clips were made")
    jobs.status(jid, report=lines)
    _, key, n, minutes = man.split(" ")
    return [key], f"{n} sentence clips · {minutes} minutes"


def run_dataset(job, work):
    """📥 Bring a free speech dataset (e.g. Somali, CC BY 4.0) into training/, checked. Returns its printed lines."""
    py = setup_tts()
    sh(["uv", "pip", "install", "--python", str(py), "datasets<4", "soundfile", "librosa"])  # datasets 3.x decodes audio itself
    token = sh(["aws", "ssm", "get-parameter", "--name", "/hehulab/hf_token", "--with-decryption",
                "--query", "Parameter.Value", "--output", "text"]).strip()
    f = work / "dataset_job.json"
    f.write_text(json.dumps({**job, "work": str(work)}, ensure_ascii=False))
    out = sh([str(py), str(HERE / "dataset_job.py"), str(f)], env=dict(os.environ, BUCKET=BUCKET, HF_TOKEN=token))
    return [l for l in out.splitlines() if l.startswith(("REPORT", "SAMPLE", "MANIFEST"))]


def do_dataset(jobs, jid, job, work):
    """📥 Owner job (Dec 13): free Somali (later Swahili) speech for training our own voice."""
    jobs.status(jid, status="running", progress=10, message="Downloading and checking the free speech data (10-30 minutes)")
    lines = run_dataset({**job, "samples_to": f"{jobs.p}jobs/{jid}/out/"}, work)
    jobs.status(jid, report=lines)
    rep = next((json.loads(l[7:]) for l in lines if l.startswith("REPORT ")), {})
    samples = [l.split(" ", 2)[1] for l in lines if l.startswith("SAMPLE ")]
    if not rep.get("kept"):
        raise RuntimeError("no usable clips in this dataset")
    return samples, f"{rep['kept']} clips kept · {rep['hours']} hours · voices: {rep['speakers']}"


def do_edu_voices(jobs, jid, job, work):
    """🧒 Owner job (Dec 15): the kids' website lines (letters, numbers, words, cheers, teacher lines) read by our AI
    voice in a language with no family recordings yet (Somali, Swahili). Writes studio/edu_voices/<lang>/<file>.mp3 +
    <lang>.json {key: file}; edu_voices.sh then copies them to the website's /voices/ai/."""
    import hashlib
    keys, notes = [], []
    tune = {"cfg_add": 0.0, "temp_add": -0.05, "emo_add": 0.05, "gap": 0.25, "comma": 0.2, "speed": 0.95, "pad": 0.2}
    for lang, lines in job["lines"].items():
        texts = sorted(set(lines.values()))
        name = {t: hashlib.sha1(t.encode()).hexdigest()[:12] + ".mp3" for t in texts}
        old = (jobs.get(f"{jobs.p}edu_voices/{lang}.json", {}) or {}) if job.get("fill") else {}
        have = {t for k, t in lines.items() if k in old}  # 🔁 fill: only the lines that are still missing
        todo = [t for t in texts if t not in have]
        jobs.status(jid, status="running", progress=10, message=f"Reading {len(todo)} {lang} lines with our AI voice")
        (work / lang).mkdir(parents=True, exist_ok=True)
        made = set()
        # very short lines (a letter sound like "ba") sometimes come out empty: try again with a full stop, then "!"
        for attempt, ending in enumerate(["", ".", "!"]):
            left = [t for t in todo if t not in made]
            if not left:
                break
            items = [{"text": t if not ending or t[-1:] in ".!?" else t + ending, "voice": job.get("voice", "studio_same"),
                      "out": str(work / lang / name[t]), "tune": tune, "lang": lang} for t in left]
            done = run_voice(items, work)
            made |= {t for t in left if str(work / lang / name[t]) in done}
        for t in made:
            s3.upload_file(str(work / lang / name[t]), jobs.b, f"{jobs.p}edu_voices/{lang}/{name[t]}",
                           ExtraArgs={"ContentType": "audio/mpeg"})
        index = {**{k: v for k, v in old.items() if k in lines}, **{k: name[t] for k, t in lines.items() if t in made}}
        jobs.put(f"{jobs.p}edu_voices/{lang}.json", index)
        still = [t for t in texts if t not in made and t not in have]
        if still:
            log(f"   ⚠️ {lang} still missing: {still[:20]}")
        keys.append(f"{jobs.p}edu_voices/{lang}.json")
        sample = next((name[t] for t in texts if t in made and len(t) > 12), None)
        if sample:  # one longer line to listen to on the order page
            k = f"{jobs.p}jobs/{jid}/out/sample_{lang}.mp3"
            s3.copy_object(Bucket=jobs.b, Key=k, CopySource={"Bucket": jobs.b, "Key": f"{jobs.p}edu_voices/{lang}/{sample}"})
            keys.append(k)
        notes.append(f"{lang}: {len(made | have)} of {len(texts)} lines" + (f" (missing: {', '.join(still[:8])})" if still else ""))
    return [k for k in keys if k.endswith(".mp3")], " · ".join(notes)


QIE_PKGS = ["torch==2.6.0", "torchvision==0.21.0", "diffusers==0.38.0", "transformers>=4.57,<5", "accelerate",
            "bitsandbytes", "safetensors", "sentencepiece", "pillow", "huggingface_hub[hf_transfer]"]  # tested Dec 8
PRESENTER_SRC = {"rodas": "backups/staging-20261125-1240/images/rodas.jpg",
                 **{n: f"backups/staging-20261125-1240/images/teachers/{n}.jpg" for n in ("bilen", "tigre", "kunama", "somali")}}


def do_presenter_photos(jobs, jid, job, work):
    """🎤 Owner job (Dec 14): new, clean news photos of our 5 presenters → versions 3 and 4 on the Owner page."""
    jobs.status(jid, status="running", progress=5, message="Installing the photo editor (about 15 minutes the first time)")
    py = Path("/opt/qie/bin/python")
    if not py.exists():
        sh(["uv", "venv", "-p", "3.11", "/opt/qie"])
    sh(["uv", "pip", "install", "--python", str(py), *QIE_PKGS])
    names = [n for n in job.get("names", list(PRESENTER_SRC)) if n in PRESENTER_SRC]
    for n in names:
        s3.download_file(jobs.b, PRESENTER_SRC[n], str(work / f"{n}.jpg"))
    f = work / "photos_job.json"
    f.write_text(json.dumps({"work": str(work), "names": names, "seeds": [3, 4]}))
    jobs.status(jid, progress=20, message="Making the new presenter photos (about 3 minutes each)")
    out = sh([str(py), str(HERE / "presenter_photos.py"), str(f)],
             env=dict(os.environ, HF_HUB_ENABLE_HF_TRANSFER="1", HF_HOME="/opt/qie/hf"))
    keys, tiles = [], []
    for line in out.splitlines():
        if line.startswith("PHOTO "):
            _, n, seed, path = line.split()[:4]
            k = f"{jobs.p}presenters/src/{n}_{seed}.jpg"
            s3.upload_file(path, jobs.b, k, ExtraArgs={"ContentType": "image/jpeg"})
            tiles.append((path, f"{n} v{seed}"))
    if not tiles:
        raise RuntimeError("no photos were made: " + out[-300:])
    sheet = work / "all_presenters.jpg"
    args, lays = [], []
    for i, (path, label) in enumerate(tiles):
        args += ["-i", path]
        lays.append(f"{(i % 2) * 832}_{(i // 2) * 464}")
    sh(["ffmpeg", "-y", "-loglevel", "error", *args, "-filter_complex",
        "".join(f"[{i}:v]scale=832:464[t{i}];" for i in range(len(tiles))) +
        "".join(f"[t{i}]" for i in range(len(tiles))) + f"xstack=inputs={len(tiles)}:layout={'|'.join(lays)}",
        "-q:v", "3", str(sheet)])
    k = f"{jobs.p}jobs/{jid}/out/all_presenters.jpg"
    s3.upload_file(str(sheet), jobs.b, k, ExtraArgs={"ContentType": "image/jpeg"})
    keys.append(k)
    return keys, f"{len(tiles)} new photos (versions 3 and 4) — pick one for each girl on the Owner page → Presenters"


def machine_minutes():
    try:
        return float(open("/proc/uptime").read().split()[0]) / 60
    except Exception:
        return 0.0


def run_train(job, work):
    """🏋️ Train the Studio language model further (train_studio.py, ~2.5 hours). Returns its SAMPLE/RESULT lines."""
    py = setup_tts()
    f = work / "train_job.json"
    f.write_text(json.dumps(job, ensure_ascii=False))
    out = sh([str(py), str(HERE / "train_studio.py"), str(f)], env=dict(os.environ, BUCKET=BUCKET))
    return [l for l in out.splitlines() if l.startswith(("SAMPLE", "RESULT", "REPORT"))]


def build_parts(parts, data_key):
    """Joins rows files into one training list. A part: {"key", "lang"?, "optional"?}. With "lang", the file is a
    free-dataset manifest (dataset_job.py) and its rows are turned into training rows in that language.
    An optional part that is missing (e.g. its download failed) is skipped."""
    rows = []
    for p in parts:
        try:
            body = s3.get_object(Bucket=BUCKET, Key=p["key"])["Body"].read().decode()
        except Exception:
            if p.get("optional"):
                log(f"⚠️ skipped (not there): {p['key']}")
                continue
            raise
        for l in body.splitlines():
            if not l.strip():
                continue
            m = json.loads(l)
            if p.get("lang"):
                m = {"audio": m["audio"], "text": m["text"], "lang": p["lang"],
                     "speaker": f"{p['lang']}:" + (m.get("speaker") or "free"), "sec": m["seconds"]}
            rows.append(m)
    log("🌍 training list: " + " · ".join(f"{l} {sum(1 for r in rows if r['lang'] == l):,}" for l in sorted({r["lang"] for r in rows})))
    s3.put_object(Bucket=BUCKET, Key=data_key, Body="\n".join(json.dumps(r, ensure_ascii=False) for r in rows).encode())
    return data_key


def do_train(jobs, jid, job, work):
    """🏋️ Owner job: more training for the Studio voices' language model, then a fair old-vs-new test."""
    jobs.status(jid, status="running", progress=2, message="Getting the recordings ready")
    # the machine switches itself off 4 hours after it started: fit the training into the time left
    budget = min(float(job.get("budget_min", 150)), 240 - machine_minutes() - 15)
    if budget < 60:
        raise RuntimeError("not enough machine time left today — start it again when the GPU is off")
    if job.get("parts"):  # 🌍 auto-chain (Dec 13): build the training list now, from the data that exists now
        jobs.status(jid, message="Joining the recordings with the new languages' free data")
        job = {**job, "data_key": build_parts(job["parts"], job["data_key"])}
    lines = run_train({**job, "budget_min": budget, "status_key": f"{jobs.p}jobs/{jid}/status.json"}, work)
    res = next((l.split() for l in lines if l.startswith("RESULT ")), None)
    if not res:
        raise RuntimeError("the training did not finish")
    rep = next((l[7:] for l in lines if l.startswith("REPORT ")), None)
    if rep:  # 👂 old against new, blind (the listening page of voice_learn.sh reads this)
        jobs.status(jid, report=json.loads(rep))
    samples = []
    for src in (l.split(" ", 1)[1].strip() for l in lines if l.startswith("SAMPLE ")):
        # the website may only read studio/…, so copy each sample into this order's own folder
        dst = f"{jobs.p}jobs/{jid}/out/{src.rsplit('/', 1)[-1]}"
        s3.copy_object(Bucket=jobs.b, CopySource={"Bucket": jobs.b, "Key": src}, Key=dst)
        samples.append(dst)
    return samples, f"Old model {res[1]}% clear → new model {res[2]}% clear ({res[3]} steps)"


def upright_copy(video, title, lang, out, work, main=gfx_motion.RED):
    """📱 Dec 25 (Fik: "if they need a TikTok or Facebook copy"): the WHOLE film in an upright frame (1080x1920) for TikTok and
    Facebook / Instagram Reels. Nothing is cut: the film in the middle, its own soft blurred picture around it, the title above."""
    ew, eh = 1080, 1920
    vh = 608
    vy = (eh - vh) // 2
    vf = (f"[0:v]split[a][b];[a]scale=270:480:force_original_aspect_ratio=increase,crop=270:480,boxblur=12:2,scale={ew}:{eh}:flags=bilinear,"
          f"eq=brightness=-0.16:saturation=1.1[bg];[b]scale={ew}:{vh}:flags=lanczos[fg];[bg][fg]overlay=0:{vy}"
          f",drawbox=x=0:y={vy - 6}:w={ew}:h=6:color=0x{main.lstrip('#')}:t=fill,drawbox=x=0:y={vy + vh}:w={ew}:h=6:color=0x{main.lstrip('#')}:t=fill")
    words = re.sub(r"[{}\\]", " ", str(title or "")).strip()
    if words:
        size, lines = fit_text(words, 84, ew - 130, 3)
        ass = work / "upright.ass"
        ass.write_text("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\n\n[V4+ Styles]\n"
                       "Format: Name, Fontname, Fontsize, PrimaryColour, OutlineColour, BackColour, Bold, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV\n"
                       "Style: T,%s,%d,&H00FFFFFF,&H00140F0A,&H80000000,1,1,5,0,2,50,50,%d\n\n[Events]\nFormat: Layer, Start, End, Style, Text\n"
                       "Dialogue: 0,0:00:00.00,9:59:59.00,T,%s\n" % (ew, eh, FONT, size, eh - vy + 60, lines), encoding="utf-8")
        vf += f",subtitles='{ass}'"
    write_film(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-filter_complex", vf + "[v]", "-map", "[v]", "-map", "0:a?"],
               ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                "-metadata", "comment=AI-generated with HehuLab Studio (hehulab.org)", "-movflags", "+faststart", str(out)])
    return out


UPRIGHT = "video_tiktok_facebook.mp4"


def do_upright(jobs, jid, job, work):
    """📱 The upright copy of a video that is already finished. It also appears on that video's own page."""
    jobs.status(jid, status="running", progress=20, message="Making your TikTok / Facebook copy")
    src = work / "src.mp4"
    s3.download_file(jobs.b, f"{jobs.p}jobs/{job['parent']}/out/video.mp4", str(src))
    logo = None
    if job.get("logo"):
        try:
            logo = work / f"logo{Path(job['logo']).suffix}"
            s3.download_file(jobs.b, job["logo"], str(logo))
        except Exception:
            logo = None
    f = upright_copy(src, job.get("film") or "", job.get("lang", "ti"), work / UPRIGHT, work, gfx_motion.logo_color(logo) or gfx_motion.RED)
    keys = []
    for to in (jid, job["parent"]):
        k = f"{jobs.p}jobs/{to}/out/{UPRIGHT}"
        s3.upload_file(str(f), jobs.b, k, ExtraArgs={"ContentType": "video/mp4"})
        keys.append(k)
    outs = (jobs.get(f"{jobs.p}jobs/{job['parent']}/status.json", {}) or {}).get("outputs") or []
    if outs and keys[1] not in outs:
        jobs.status(job["parent"], outputs=outs + [keys[1]])
    return keys[:1], ""


def do_remix(jobs, jid, job, work):
    """🎵 Change music: the parent video's copy without music + the new songs -> a new video.mp4 (about a minute)."""
    jobs.status(jid, status="running", progress=20, message="Changing the music")
    master = f"{jobs.p}jobs/{job['parent']}/master/"
    t = jobs.get(master + "times.json")
    plain = work / "nomusic.mp4"
    s3.download_file(jobs.b, master + "nomusic.mp4", str(plain))
    final = work / "video.mp4"
    music = job.get("music")
    parts = without_music(music_times(music, t["scenes"], {int(k): v for k, v in t["starts"].items()}, t["ends"],
                                      t["intro_i"], t["outro_i"]), t.get("quiet")) if music else []
    if parts:
        add_music(plain, parts, music_files(jobs, parts, work), music.get("volume", "low"), final)
    else:
        shutil.copy(plain, final)  # "no music"
    key = f"{jobs.p}jobs/{jid}/out/video.mp4"
    s3.upload_file(str(final), jobs.b, key, ExtraArgs={"ContentType": "video/mp4"})
    keys = [key]
    srt = f"{jobs.p}jobs/{job['parent']}/out/subtitles.srt"
    try:
        s3.copy_object(Bucket=jobs.b, CopySource={"Bucket": jobs.b, "Key": srt}, Key=f"{jobs.p}jobs/{jid}/out/subtitles.srt")
        keys.append(f"{jobs.p}jobs/{jid}/out/subtitles.srt")
    except Exception:
        pass
    jobs.status(jid, music_master=True)
    return keys, ""


def fresh_helpers(jobs):
    """🔄 Dec 22 (men test failed twice: the machine was still ON with the code from before the deploy): before every job
    the helper programs (voice_job.py, blend_try.py, img_job.py …) are copied again from S3, so a deploy counts at once.
    worker.py itself only changes when the machine starts again."""
    try:
        for o in s3.list_objects_v2(Bucket=jobs.b, Prefix=f"{jobs.p}worker/").get("Contents", []):
            name = o["Key"].rsplit("/", 1)[-1]
            if name.endswith(".py") and name != "worker.py":
                s3.download_file(jobs.b, o["Key"], str(HERE / name))
    except Exception as e:
        log(f"⚠️ fresh helpers: {str(e)[:200]}")


def process(jobs, jid, root):
    work = root / jid
    work.mkdir(parents=True, exist_ok=True)
    job = jobs.get(f"{jobs.p}jobs/{jid}/job.json")
    t = time.time()
    AI_SPENT.clear()
    try:
        note = ""
        if job["kind"] == "voice":
            outs = do_voice(jobs, jid, job, work)
        elif job["kind"] == "remix":
            outs, note = do_remix(jobs, jid, job, work)
        elif job["kind"] == "upright":
            outs, note = do_upright(jobs, jid, job, work)
        elif job["kind"] == "voicecard":
            outs, note = do_voicecard(jobs, jid, job, work)
        elif job["kind"] in ("styleclips", "blendtry", "stylecards"):
            outs, note = do_styleclips(jobs, jid, job, work)
        elif job["kind"] == "voicelearn":
            outs, note = do_voicelearn(jobs, jid, job, work)
        elif job["kind"] == "avatartest":
            outs, note = do_avatartest(jobs, jid, job, work)
        elif job["kind"] == "scene3d":
            outs, note = do_scene3d(jobs, jid, job, work)
        elif job["kind"] == "align":
            outs, note = do_align(jobs, jid, job, work)
        elif job["kind"] == "train":
            outs, note = do_train(jobs, jid, job, work)
        elif job["kind"] == "dataset":
            outs, note = do_dataset(jobs, jid, job, work)
        elif job["kind"] == "draw_test":
            outs, note = do_draw_test(jobs, jid, job, work)
        elif job["kind"] == "edu_voices":
            outs, note = do_edu_voices(jobs, jid, job, work)
        elif job["kind"] == "presenter_photos":
            outs, note = do_presenter_photos(jobs, jid, job, work)
        elif job.get("pro_ad"):
            outs, note = do_ad(jobs, jid, job, work)
        else:
            outs, note = do_video(jobs, jid, job, work)
        jobs.status(jid, status="done", progress=100, outputs=outs, message=note or "Ready",
                    took_seconds=round(time.time() - t), ended=int(time.time()), ai_spent=ai_spent(), **({"gpu_rate": RATE, "made_in": "oregon"} if OREGON else {}))
        log(f"✅ {jid} done in {time.time() - t:.0f} s")
    except CustomerError as e:  # 🛑 a clear reason for the customer, the technical one for the owner
        log(f"❌ {jid}: {e} | {e.owner}")
        jobs.status(jid, status="failed", message=str(e), owner_error=e.owner[-300:], took_seconds=round(time.time() - t), ended=int(time.time()), ai_spent=ai_spent(),
                    **({"gpu_rate": RATE, "made_in": "oregon"} if OREGON else {}))
    except Exception as e:
        log(f"❌ {jid}: {e}")
        if OREGON:  # 🏔️ a problem on a cheap machine is never the customer's problem: a normal one goes on from here
            with HOLD:
                hand_back(jobs, jid, t, str(e))
                NOW["jid"] = None  # (a warning in this moment must not send it back twice)
            return
        jobs.status(jid, status="failed", message="Something went wrong while making it. Press 🔁 Try again — no new payment, "
                    "nothing to set up again.", owner_error=str(e)[-300:],  # (the technical reason: owner only)
                    took_seconds=round(time.time() - t), ended=int(time.time()), ai_spent=ai_spent())
    finally:
        if NOW["film"]:  # (the video stopped half-way: nobody helps it any more)
            NOW["film"].clean()
            NOW["film"] = None
        if NOW.get("early"):
            NOW["early"].stop.set()
        shutil.rmtree(work, ignore_errors=True)


# ---------- 🏔️ Oregon: AWS takes the machine back ----------
def home_line(jobs, jid):
    """Where a film waits when Oregon can't make it: Virginia's own lines (the same rule as virginia_line on the server)."""
    how = (jobs.get(f"{jobs.p}jobs/{jid}/job.json", {}) or {}).get("delivery")
    return "queue_fast/" if how == "fast" else "queue_slow/" if how == "nohurry" else "queue/"


def other_oregon():
    """Is the other Oregon machine still there?"""
    try:
        return any(x.get("place") == "oregon" and w != WORKER_ID for w, x in NOW["machines"].others().items()) if NOW["machines"] else False
    except Exception:
        return False


def hand_back(jobs, jid, since, why, stay=False):
    """This film goes back in line (stay = the other Oregon machine takes it); a normal machine in Virginia goes on where it stopped (finished scenes, voice parts, clips are in S3)."""
    st = jobs.get(f"{jobs.p}jobs/{jid}/status.json", {}) or {}
    if st.get("status") not in ("queued", "running"):
        return False  # (it was finished in this very moment)
    spent = max(0.0, time.time() - since) / 3600 * RATE
    jobs._status(jid, status="queued", message="♻️ Moving to another machine. Nothing is lost, your video goes on from there.",
                 oregon_usd=round(float(st.get("oregon_usd") or 0) + spent, 3), oregon_left=str(why)[-200:], oregon_left_at=time.time())
    if NOW["film"]:
        NOW["film"].close()  # (nobody helps this run any more; the next machine opens a new one)
    s3.put_object(Bucket=jobs.b, Key=f"{jobs.p}{'queue_oregon/' if stay else home_line(jobs, jid)}{jid}", Body=b"")
    log(f"🏔️ {jid} goes back in line for {'the other Oregon machine' if stay else 'Virginia'}: {str(why)[:150]}")
    return True


def aws_says(path):
    """What AWS tells this machine about itself (None = nothing)."""
    import urllib.request
    base = "http://169.254.169.254/latest/"
    try:
        ask = urllib.request.Request(base + "api/token", method="PUT", headers={"X-aws-ec2-metadata-token-ttl-seconds": "300"})
        key = urllib.request.urlopen(ask, timeout=2).read().decode()
        return urllib.request.urlopen(urllib.request.Request(base + path, headers={"X-aws-ec2-metadata-token": key}), timeout=2).read().decode()
    except Exception:  # (404 = no warning)
        return None


def taken_back(jobs, machines, leave=os._exit):
    """The 2-minute warning came: hand the film back at once and stop, so nothing here writes over it any more."""
    HOLD.acquire()  # (never given back: the main program can't change the status any more)
    try:
        stay = other_oregon()
        if NOW.get("jid"):
            hand_back(jobs, NOW["jid"], NOW["since"], "AWS took the cheap machine back", stay)
        if not stay:  # 🏔️ Dec 31 (Fik: "if two of the spot GPU go down, make sure everything goes back to Virginia"): also the films that still wait here
            for o in s3.list_objects_v2(Bucket=jobs.b, Prefix=f"{jobs.p}queue_oregon/").get("Contents", []):
                w = o["Key"].rsplit("/", 1)[-1]
                s3.put_object(Bucket=jobs.b, Key=f"{jobs.p}{home_line(jobs, w)}{w}", Body=b"")
                s3.delete_object(Bucket=jobs.b, Key=o["Key"])
    except Exception as e:
        print("hand back:", str(e)[:200], flush=True)
    else:
        machines.bye()  # (if it did not work, its last sign of life stays: the server then finds the film, oregon_lost)
    leave(0)


def watch_for_warning(jobs, machines):
    def look():
        while True:
            if aws_says("meta-data/spot/instance-action"):
                print("⏰ AWS takes this machine back in 2 minutes", flush=True)
                return taken_back(jobs, machines)
            time.sleep(5)
    threading.Thread(target=look, daemon=True).start()


def oregon_main(jobs, machines, root):
    """🏔️ The films of its own line; 👥 with nothing in line it helps the other Oregon machine (Dec 31, Fik: both on one film). Off after 3 idle minutes."""
    NOW.update(jid=None, since=0)
    machines.west, machines.rate, machines.lines = True, RATE, ("queue_oregon/",)
    machines.say(place="oregon", iid=aws_says("meta-data/instance-id"), rate=RATE)
    watch_for_warning(jobs, machines)
    log(f"🏔️ Oregon machine, ${RATE:.2f} an hour")
    idle_since = time.time()
    while True:
        with HOLD:  # (taken and noted in one step: a warning in between would lose the film)
            jid = jobs.claim(("queue_oregon/",))
            if jid:
                NOW.update(jid=jid, since=time.time())
        if not jid and share.ON:
            try:
                state = help_film(machines, root)
            except Exception as e:
                state = ""
                log(f"⚠️ helping: {str(e)[:200]}")
            if state:
                if state == "worked":
                    safety_off(240)
                else:
                    time.sleep(8)
                idle_since = time.time()
                continue
        if not jid:
            if time.time() - idle_since > IDLE_MINUTES * 60:
                log("💤 no jobs, switching off")
                machines.bye()
                return
            time.sleep(15)
            continue
        machines.say(job=jid, since=NOW["since"])
        Path("/tmp/hehu_main").touch()
        live_for(jobs, jid)
        log(f"🎬 job {jid}")
        fresh_helpers(jobs)
        safety_off(720)
        try:
            process(jobs, jid, root)
        finally:
            LIVE["jid"] = None
            with HOLD:
                NOW.update(jid=None)
            machines.say(job=None)
        safety_off(60)
        idle_since = time.time()


def safety_off(minutes):
    """The machine's own safety switch-off (set to 4 hours at start-up): move it to `minutes` from now."""
    try:
        subprocess.run(["shutdown", "-c"], capture_output=True, timeout=20)
        subprocess.run(["shutdown", "-h", f"+{int(minutes)}"], capture_output=True, timeout=20)
        log(f"🛡️ safety switch-off in {int(minutes)} min")
    except Exception as e:
        log(f"⚠️ safety switch-off: {str(e)[:120]}")


def tag_new_music(jobs, root):
    """🎵 Dec 17: songs the owner uploaded since last time get their feel (🌸 soft / 🙂 medium / 🔥 energetic) and
    drums measured once (music_feel.py). Merged into the newest music index so owner edits are never lost."""
    key = f"{jobs.p}music/index.json"
    idx = jobs.get(key, {"tracks": []}) or {"tracks": []}
    todo = [t for t in idx.get("tracks", []) if t.get("energy") is None]
    if not todo:
        return
    try:
        import music_feel
    except Exception as e:
        log(f"⚠️ music feel: {e}")
        return
    tmp = root / "music_feel"
    tmp.mkdir(parents=True, exist_ok=True)

    def get(t):
        out = tmp / (t["id"] + ".audio")
        s3.download_file(BUCKET, t["key"], str(out))
        return out
    n = music_feel.tag_index({"tracks": todo}, get)
    fresh = jobs.get(key, {"tracks": []}) or {"tracks": []}
    got = {t["id"]: t for t in todo}
    for t in fresh.get("tracks", []):
        if t["id"] in got and t.get("energy") is None:
            for k in ("feel", "drums", "bpm", "energy"):
                if k in got[t["id"]] and not (k in ("feel", "drums") and t.get("feel_by") == "owner"):
                    t[k] = got[t["id"]][k]
    music_feel.relabel(fresh)
    jobs.put(key, fresh)
    shutil.rmtree(tmp, ignore_errors=True)
    log(f"🎵 listened to {n} new song(s)")


def main(bucket, prefix):
    global BUCKET
    BUCKET = bucket
    jobs = Jobs(bucket, prefix)
    root = Path("/opt/dlami/nvme/studio") if Path("/opt/dlami/nvme").exists() else Path("/data/studio")
    root.mkdir(parents=True, exist_ok=True)
    log(f"🖥️ Studio worker ready (driver {gpu_driver()}) · switches off after {IDLE_MINUTES:.0f} idle minutes")
    idle_since, only_helped = time.time(), False
    machines = share.Machines(s3, bucket, prefix, WORKER_ID)
    machines.start()
    NOW["machines"] = machines
    if OREGON:
        return oregon_main(jobs, machines, root)
    try:
        tag_new_music(jobs, root)
    except Exception as e:
        log(f"⚠️ music feel: {str(e)[:200]}")
    slow = None
    while True:
        jid, slow = jobs.claim() or slow, None
        if jid:
            machines.say(job=jid, helps=None)
            Path("/tmp/hehu_main").touch()  # (boot.sh: this machine's log is the video log)
            live_for(jobs, jid)
            log(f"🎬 job {jid}")
            fresh_helpers(jobs)
            safety_off(720)  # 🛡️ Dec 17: a long video (Ebed-Melech, 132 scenes in 4K) must not be cut off by the 4-hour switch-off
            try:
                process(jobs, jid, root)
            finally:
                LIVE["jid"] = None
                machines.say(job=None)
            only_helped = False
            safety_off(60)   # back to a short safety limit; the idle timer still switches off sooner
            idle_since = time.time()
            continue
        if share.ON:  # 👥 nothing in line: help the film of another customer (or the same one: one customer = all machines)
            try:
                state = help_film(machines, root)
            except Exception as e:
                state = ""
                log(f"⚠️ helping: {str(e)[:200]}")
            if state:
                if state == "worked":
                    safety_off(240)
                    only_helped = True
                else:
                    time.sleep(8)
                idle_since = time.time()
                continue
        slow = jobs.claim(("queue_slow/",))  # 🐢 Dec 26: No hurry videos, one after another on a machine that is on anyway
        if slow:
            continue
        if time.time() - idle_since > (min(IDLE_MINUTES, 3) if only_helped else IDLE_MINUTES) * 60:
            warm_until = float((jobs.get(f"{jobs.p}worker/warm.json", {}) or {}).get("until", 0))
            if time.time() < warm_until:  # 🔥 someone is picking pictures: their order is coming
                time.sleep(15)
                continue
            log("💤 no jobs, switching off")
            machines.bye()
            return
        time.sleep(15)


def prepare(bucket, prefix):
    """📀 Dec 19 (ready-made machine): install EVERY program and download every AI model once, then stop —
    deploy/ami_build.sh then saves this machine as our image, so new machines start ready in about 2 minutes."""
    jobs = Jobs(bucket, prefix)
    report = {"at": time.strftime("%Y-%m-%d %H:%M"), "parts": {}}
    hf = dict(os.environ, HF_HUB_ENABLE_HF_TRANSFER="1")
    try:
        hf["HF_TOKEN"] = sh(["aws", "ssm", "get-parameter", "--name", "/hehulab/hf_token", "--with-decryption",
                             "--query", "Parameter.Value", "--output", "text"]).strip()
    except Exception:
        pass
    steps = [
        ("voice", setup_tts),
        ("ai_video", setup_ltx),
        ("lip_sync", setup_lipsync),
        ("music", setup_music),
        ("drawing", lambda: (setup_img(), sh([str(Path("/opt/img/bin/python")), "-c",
                                              "from huggingface_hub import snapshot_download as d; d('black-forest-labs/FLUX.1-schnell')"],
                                             env={**hf, "HF_HOME": "/opt/img/hf"}))),
        ("4k_cutout", lambda: (setup_up(), sh([str(Path("/opt/up/bin/python")), "-c",
                                              "import urllib.request as u; u.urlretrieve('https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth','/opt/up/RealESRGAN_x2plus.pth');"
                                              "from transformers import AutoModelForImageSegmentation as A; A.from_pretrained('ZhengPeng7/BiRefNet', trust_remote_code=True)"]))),
    ]
    for name, fn in steps:
        t = time.time()
        log(f"📀 preparing {name}...")
        try:
            fn()
            report["parts"][name] = {"ok": True, "min": round((time.time() - t) / 60, 1)}
            log(f"   ✅ {name} ready ({(time.time() - t) / 60:.1f} min)")
        except Exception as e:
            report["parts"][name] = {"ok": False, "error": str(e)[-300:]}
            log(f"   ⚠️ {name}: {str(e)[-300:]}")
    try:
        report["ltx_version"] = sh(["git", "rev-parse", "--short", "HEAD"], cwd=LTX).strip()
    except Exception:
        pass
    jobs.put(f"{prefix}worker/ami_prepare.json", report)
    log("📀 prepare finished")


BUCKET = os.environ.get("BUCKET", "hehulab-voices-data")
if __name__ == "__main__":
    if len(sys.argv) > 3 and sys.argv[3] == "prepare":
        prepare(sys.argv[1], sys.argv[2])
    else:
        main(sys.argv[1], sys.argv[2])
