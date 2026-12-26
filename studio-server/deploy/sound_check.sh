#!/bin/bash
# ✂️ Dec 26 (Fik: "9:44 cutting"): which sentence is read at this moment of a film, and does the voice stop too suddenly?
# Looks at every scene of the film. Read-only: changes nothing, makes no video.      bash ~/sound_check.sh 9:44 [order]
export BUCKET=${BUCKET:-hehulab-voices-data} AWS_REGION=us-east-1
echo "⏳ Getting the sound tool (about 30 seconds, only here in CloudShell)..."
export PYTHONPATH=/tmp/hehu_sound:$PYTHONPATH  # (its own folder: works inside and outside a virtualenv)
if ! python3 -c "import numpy, imageio_ffmpeg" 2>/dev/null; then
  python3 -m pip install -q --disable-pip-version-check --no-cache-dir --upgrade --target /tmp/hehu_sound numpy imageio-ffmpeg 2>&1 | tail -3
  python3 -c "import numpy, imageio_ffmpeg; imageio_ffmpeg.get_ffmpeg_exe()" || { echo "❌ The sound tool could not be installed. Send Claude the lines above."; exit 1; }
fi
python3 -u - "$@" <<'PY'
import json, os, subprocess, sys, tempfile
import boto3, imageio_ffmpeg
import numpy as np
B, P, SR, HOP = os.environ["BUCKET"], "studio/", 16000, 80  # 5 ms steps
s3 = boto3.client("s3", region_name="us-east-1")
get = lambda k: json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read())
want = sys.argv[1] if len(sys.argv) > 1 else "9:44"
m, s = want.replace(".", ":").split(":")
at = int(m) * 60 + int(s)
jid = sys.argv[2] if len(sys.argv) > 2 else "1226-205928-fdd9cb"
job, pieces = get(f"{P}jobs/{jid}/job.json"), get(f"{P}jobs/{jid}/segs/index.json")["pieces"]
front = min(len(pieces) - len(job["scenes"]), sum(1 for k in ("own_intro", "intro", "opening") if job.get(k)))
clock = lambda t: f"{int(t // 60)}:{int(t % 60):02d}"

def stops(x):
    """Where the voice stops: [(second, how long it fades in ms, the pause after it)]."""
    n = len(x) // HOP
    r = 20 * np.log10(np.sqrt((x[:n * HOP].reshape(n, HOP) ** 2).mean(1)) + 1e-7)
    top = np.percentile(r[r > -60], 90) if (r > -60).any() else 0
    quiet, out, i = r < top - 38, [], 0
    while i < n:
        if quiet[i]:
            j = i
            while j < n and quiet[j]:
                j += 1
            if i > 0 and (j - i) * HOP / SR >= 0.12:
                k = i - 1
                while k > 0 and r[k] < top - 12:
                    k -= 1
                out.append((i * HOP / SR, (i - 1 - k) * HOP * 1000 / SR, (j - i) * HOP / SR))
            i = j
        else:
            i += 1
    return out

tmp, t, sudden, shown = tempfile.mkdtemp(), 0.0, [], []
print(f"🎞️ {jid} · {len(pieces)} pieces · looking at {clock(at)}")
for i, p in enumerate(pieces):
    f = f"{tmp}/s.mp4"
    try:
        s3.download_file(B, p["key"], f)
        raw = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error", "-i", f, "-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
        found = stops(np.frombuffer(raw, dtype=np.float32))
    except Exception as e:
        print(f"  piece {i + 1}: {str(e)[:120]}")
        found = []
    n = i - front
    words = job["scenes"][n].get("text", "") if 0 <= n < len(job["scenes"]) else "(intro / title / end card)"
    if 0 <= n < len(job["scenes"]):
        sudden += [(t + a, ms, n + 1) for a, ms, _ in found if ms <= 25]
    if t - 14 <= at <= t + float(p["dur"]) + 14:
        shown.append((n + 1, t, float(p["dur"]), words, found))
    t += float(p["dur"])
    if i % 15 == 14:
        print(f"  ... {i + 1} of {len(pieces)}")
print(f"\n━━━ around {clock(at)} ━━━")
for n, a, d, words, found in shown:
    print(f"\n  {'👉 ' if a <= at < a + d else ''}scene {n} · {clock(a)} to {clock(a + d)}\n  {words}")
    for x, ms, gap in found:
        print(f"     voice stops at {clock(a + x)} · fades {ms:.0f} ms {'✂️ SUDDEN' if ms <= 25 else ''} · then {gap:.2f} s quiet")
print(f"\n━━━ whole film: {len(sudden)} sudden stops ━━━")
print("  " + ", ".join(f"{clock(x)} (scene {n})" for x, _, n in sudden[:40]))
PY
