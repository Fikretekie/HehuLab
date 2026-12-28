"""python3 -m pytest test_scene3d.py : the 3D test job with a pretend Blender (no GPU)."""
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import scene3d_job as S


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    assert r.returncode == 0, r.stderr[-800:]
    return r.stdout


FAKE = '''import os, subprocess, sys
n = int(sys.argv[2]); out = os.environ["OUT"]; os.makedirs(out)
print("DEVICE OPTIX NVIDIA L40S SAMPLES 96")
if os.environ["SPP"] == "1": raise SystemExit("NO_GPU: Blender does not see the graphics card")
subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=1920x1080:r=24", "-frames:v", str(n), out + "/%04d.png"], check=True)
for f in range(1, n + 1): print("FRAME %d 9.5 %d 96" % (f, n - f), flush=True)
print("ALL_DONE 1")
'''


def test_film(tmp_path, monkeypatch):
    (tmp_path / "fake.py").write_text(FAKE)
    monkeypatch.setattr(S, "setup", lambda sh_, log: Path(sys.executable))
    monkeypatch.setattr(S, "way_in", lambda *a: ("CUDA", []))
    said = []
    film, rep = S.film({"frames": 24}, tmp_path, sh, print, lambda p, m: said.append((p, m)), scene=str(tmp_path / "fake.py"))
    x = sh(["ffprobe", "-v", "error", "-show_entries", "stream=width,height,nb_frames,pix_fmt", "-of", "csv=p=0", str(film)]).strip()
    assert x == "1920,1080,yuv420p,48", x  # 1 second + the last picture held 1 second
    assert rep["frame_s"] == 9.5 and rep["samples"] == 96 and "L40S" in rep["device"] and any("Picture 6 of 24" in m for _, m in said)


def test_no_graphics_card(tmp_path, monkeypatch):
    (tmp_path / "fake.py").write_text(FAKE)
    monkeypatch.setattr(S, "setup", lambda sh_, log: Path(sys.executable))
    monkeypatch.setattr(S, "way_in", lambda *a: ("CUDA", []))
    with pytest.raises(RuntimeError, match="NO_GPU"):
        S.film({"frames": 24, "samples": 1}, tmp_path, sh, print, lambda p, m: None, scene=str(tmp_path / "fake.py"))


def test_way_in(tmp_path, monkeypatch):
    """OPTIX dies like on Dec 28 → CUDA is used; both dead → the real reason of both is said."""
    monkeypatch.setattr(S, "PROBE", "import sys, os\nprint('STEP devices', flush=True)\nif sys.argv[1] == 'OPTIX': os.abort()\nassert os.environ['USER'] and os.environ['HOME']\nprint('PROBE_OK L40S')")
    monkeypatch.setattr(S, "HOME", tmp_path)
    for k in ("HOME", "USER"):
        monkeypatch.delenv(k, raising=False)
    kind, why = S.way_in(sys.executable, tmp_path, S.surroundings(), print)
    assert kind == "CUDA" and "STEP devices" in why[0]
    monkeypatch.setattr(S, "PROBE", "raise SystemExit('no card')")
    with pytest.raises(RuntimeError, match="OPTIX: .*no card.*CUDA: .*no card"):
        S.way_in(sys.executable, tmp_path, S.surroundings(), print)


def test_optix_dies_in_the_film(tmp_path, monkeypatch):
    """OPTIX makes 3 pictures and dies → CUDA makes the other ones, the ready ones are kept."""
    (tmp_path / "fake.py").write_text("""import os, subprocess, sys
n = int(sys.argv[2]); out = os.environ["OUT"]; os.makedirs(out, exist_ok=True); print("DEVICE", os.environ["KINDS"]); print("CLEANER oidn-gpu")
for f in range(1, n + 1):
    p = out + "/%04d.png" % f
    if os.path.exists(p): continue
    if os.environ["KINDS"] == "OPTIX" and f == 4: raise RuntimeError("Failed to create OptiX denoiser")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=1920x1080", "-frames:v", "1", p], check=True)
    print("FRAME %d 1.0 %d 96" % (f, n - f), flush=True)
""")
    monkeypatch.setattr(S, "setup", lambda sh_, log: Path(sys.executable))
    monkeypatch.setattr(S, "way_in", lambda *a: ("OPTIX", []))
    film, rep = S.film({"frames": 12}, tmp_path, sh, print, lambda p, m: None, scene=str(tmp_path / "fake.py"))
    assert rep["way"] == "CUDA" and film.exists() and any("Failed to create" in x for x in rep["cleaner"]) and len(list((tmp_path / "frames").glob("*.png"))) == 12
