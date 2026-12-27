"""python3 -m pytest test_avatar.py : cutting the voice, joining the shots, one broken program, with pretend programs (no GPU)."""
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import avatar_job as A


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    assert r.returncode == 0, r.stderr[-800:]
    return r.stdout


def secs(p):
    return float(sh(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", str(p)]))


def test_shots():
    rng = np.random.default_rng(1)
    for s in (0.8, 3.0, 4.5, 4.6, 7.3, 9.2, 11.7, 14.0, 31.0):
        x = rng.normal(size=int(16000 * s)).astype(np.float32) * .2
        for q in range(2, int(s), 2):
            x[q * 16000:q * 16000 + 5000] = 0
        cut = A.shots(x, 16000)
        assert all(n % 4 == 1 and 41 <= n <= A.LONGEST for _, n in cut), (s, cut)
        assert cut[0][0] == 0 and all(a + n == b for (a, n), (b, _) in zip(cut, cut[1:])) and sum(n for _, n in cut) >= s * 25 - 1, (s, cut)


def test_make(tmp_path, monkeypatch):
    photo, voice = tmp_path / "p.jpg", tmp_path / "v.mp3"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=1440x2560:d=1", "-frames:v", "1", str(photo)])
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=300:d=10.4", str(voice)])

    def fake(which, items, job, pic, work, sh_, log):
        if which == "longcat" and job.get("broken"):
            raise RuntimeError("CUDA out of memory")
        for it in items:
            sh(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", str(pic), "-i", it["wav"], "-vf", "scale=480:832", "-r", "25", "-shortest", "-pix_fmt", "yuv420p", it["out"]])
        return {"drawing_s": 100, "all_s": 200, "gpu_gb": 30.0}
    monkeypatch.setattr(A, "run", fake)
    for broken in (False, True):
        said = []
        keys, rep = A.make({"broken": broken, "prompt": "x"}, photo, voice, tmp_path, sh, print, lambda *a: said.append(a), lambda p: str(p))
        assert len(keys) == (1 if broken else 2) and rep["seconds"] == 10.4 and said[-1][0] == 100
        assert ("error" in rep["programs"]["longcat"]) == broken
        for k in keys:
            assert abs(secs(k) - 10.4) < 0.1, (k, secs(k))
            assert sh(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", k]).strip() == "720,1280"
