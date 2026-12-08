"""Runs ON the GPU machine: the lip-sync test (HehuLab Studio).
1 our Studio AI voice says a Tigrinya sentence · 2 Rodas photo -> a 5-second LTX clip (she looks at the camera,
small natural movement) · 3 LatentSync (ByteDance, Apache 2.0) makes her lips follow the voice.
Two results: moving (LTX + lips) and still (the photo + lips, cheaper). Timings are logged to work out the cost."""
import json, os, subprocess, sys, time
from pathlib import Path

B, J = sys.argv[1], sys.argv[2]
sys.path.insert(0, "/opt/studio")
import worker  # our Studio worker: setup_tts / run_voice / run_ltx, the same code customers' jobs use
worker.BUCKET = B
T0 = time.time()
W = Path("/opt/dlami/nvme/lip") if Path("/opt/dlami/nvme").exists() else Path("/data/lip")
W.mkdir(parents=True, exist_ok=True)
TEXT = os.environ.get("LIP_TEXT", "ሰላም ኩልኹም። እንቋዕ ብደሓን መጻእኩም። ሎሚ ኣብ ኣስመራ ጽቡቕ ኩነታት ኣየር ኣሎ።")


def log(m):
    print(f"{time.strftime('%H:%M:%S')} [{int((time.time() - T0) / 60)} min] {m}", flush=True)


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError((r.stdout[-1500:] + r.stderr[-2500:]).strip())
    return r.stdout


def up(p, name):
    sh(["aws", "s3", "cp", str(p), f"s3://{B}/{J}/videos/{name}", "--only-show-errors"])


timing = {}
# 1. the voice
t = time.time()
log("🎙️ 1/4 Making the Tigrinya voice (installs the voice the first time, ~10 min)...")
mp3 = W / "voice.mp3"
done = worker.run_voice([{"text": TEXT, "voice": "studio_same", "out": str(mp3)}], W)
if str(mp3) not in done:
    log("❌ JOB FAILED: the voice was not made")
    sys.exit(1)
secs = done[str(mp3)]
timing["voice_s"] = round(time.time() - t)
log(f"   ✅ voice: {secs:.1f} seconds of speech")
wav = W / "voice16k.wav"
sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", "16000", "-ac", "1", str(wav)])
up(mp3, "voice.mp3")

# 2. Rodas -> a landscape frame (her photo in the middle, a soft blurred copy behind) -> 5-second LTX clip
log("🖼️ 2/4 Rodas photo -> 5-second moving clip (LTX, ~15 min the first time)...")
sh(["curl", "-fsSL", "-o", str(W / "rodas.jpg"), "https://raw.githubusercontent.com/Fikretekie/HehuLab/studio-v1/public/images/rodas.jpg"])
frame = W / "rodas_frame.jpg"
sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(W / "rodas.jpg"), "-filter_complex",
    "[0:v]scale=1344:768:force_original_aspect_ratio=increase,crop=1344:768,boxblur=30:3,eq=brightness=-0.15[bg];"
    "[0:v]scale=-2:768[fg];[bg][fg]overlay=(W-w)/2:0", "-q:v", "2", str(frame)])
t = time.time()
idle = W / "idle.mp4"
gpu_mb = int(sh(["nvidia-smi", "--query-gpu=memory.total", "--format=csv,noheader,nounits"]).split()[0])
made = set() if gpu_mb < 40000 else worker.run_ltx([{"prompt": "A young Eritrean woman in a white traditional dress sits in a bright home, holding a tablet, and looks "
                                  "straight at the camera with a gentle smile. She keeps still with small natural head movement "
                                  "and blinks. Warm soft light, realistic, steady camera.",
                        "image": str(frame), "seconds": 5, "out": str(idle)}], W)
timing["ltx_s"] = round(time.time() - t)
if str(idle) in made:
    log(f"   ✅ moving clip made in {timing['ltx_s']} s")
    up(idle, "rodas_idle.mp4")
elif gpu_mb < 40000:
    log(f"   ⏭️ smaller GPU ({gpu_mb // 1024} GB): skipping the moving clip, making the still version")
else:
    log("   ⚠️ the moving clip failed; only the still version will be made")


def pingpong(src, seconds, out):
    """Make a clip as long as the voice: forward, backward, forward… (no jump), 25 frames a second."""
    fwd = W / "fwd.mp4"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf", "fps=25,scale=1280:720", "-an", str(fwd)])
    rev = W / "rev.mp4"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(fwd), "-vf", "reverse", "-an", str(rev)])
    lst = W / "pp.txt"
    lst.write_text("".join(f"file '{fwd if i % 2 == 0 else rev}'\n" for i in range(12)))
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-t", f"{seconds + 0.3:.2f}",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "25", str(out)])


# 3. LatentSync
log("📦 3/4 Installing LatentSync 1.6 (~10 min)...")
t = time.time()
LS = Path("/opt/LatentSync")
if not LS.exists():
    sh(["git", "clone", "-q", "--depth", "1", "https://github.com/bytedance/LatentSync.git", str(LS)])
sh(["uv", "venv", "-p", "3.10", str(LS / ".venv")])
py = str(LS / ".venv/bin/python")
sh(["uv", "pip", "install", "-p", py, "-r", "requirements.txt"], cwd=LS)
env = dict(os.environ, HF_HUB_ENABLE_HF_TRANSFER="1")
sh(["hf", "download", "ByteDance/LatentSync-1.6", "whisper/tiny.pt", "latentsync_unet.pt",
    "--local-dir", "checkpoints"], cwd=LS, env=env)
timing["install_s"] = round(time.time() - t)
log(f"   ✅ installed in {timing['install_s']} s")


def lipsync(video, out_name):
    out = W / out_name
    t = time.time()
    try:
        sh([py, "-m", "scripts.inference", "--unet_config_path", "configs/unet/stage2_512.yaml",
            "--inference_ckpt_path", "checkpoints/latentsync_unet.pt", "--inference_steps", "20", "--guidance_scale", "1.5",
            "--enable_deepcache", "--video_path", str(video), "--audio_path", str(wav), "--video_out_path", str(out)], cwd=LS)
    except RuntimeError as e:
        log(f"   ❌ {out_name} failed: {str(e)[-600:]}")
        return
    took = round(time.time() - t)
    timing[out_name] = took
    up(out, out_name)
    # GPU about $2.24 an hour -> cost of one minute of talking presenter
    per_min = took / secs * 60 / 3600 * 2.24
    log(f"   ✅ {out_name}: {secs:.1f} s of talking made in {took} s  →  about ${per_min:.2f} GPU per minute of presenter")


log("👄 4/4 Lip sync...")
if str(idle) in made:
    pingpong(idle, secs, W / "moving_in.mp4")
    lipsync(W / "moving_in.mp4", "rodas_moving_talking.mp4")
still = W / "still_in.mp4"
sh(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(frame), "-t", f"{secs + 0.3:.2f}", "-r", "25",
    "-vf", "scale=1280:720", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(still)])
lipsync(still, "rodas_still_talking.mp4")
sh(["aws", "s3", "cp", "-", f"s3://{B}/{J}/timing.json"], input=json.dumps(timing))
log("✅ JOB DONE " + json.dumps(timing))
