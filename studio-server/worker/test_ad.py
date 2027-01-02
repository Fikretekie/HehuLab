"""python3 -m pytest test_ad.py : the professional ad from order to films, with a pretend voice, a pretend avatar and a pretend S3 (the page is really filmed)."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
import ad_film as F
import ad_page
import avatar_job
import worker


def sh(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, **kw)
    assert r.returncode == 0, r.stderr[-800:]
    return r.stdout


def probe(f):
    x = json.loads(sh(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,duration", "-of", "json", f]))["streams"]
    return {s["codec_type"]: s for s in x}


def test_page_is_the_preview():
    assert ad_page.PAGE == (HERE.parent.parent / "public/ad/film.html").read_text(), "run: python3 studio-server/worker/ad_film.py sync"


def test_timeline():
    p = [{"type": "hook", "say": "a", "face": 1}, {"type": "count", "say": "b", "face": 1}, {"type": "list", "say": "", "rows": [{"name": "x"}]}, {"type": "close", "say": "c", "face": 1}]
    t = F.timeline(p, [3.0, 1.0, 0, 2.0])
    assert t[0]["to"] == t[1]["from"] and all(x["to"] - x["from"] >= F.SHORTEST - .02 for x in t) and F.groups(t) == [[0, 1], [3, 3]]
    for mood in ("upbeat", "calm", "none"):
        m = F.music(t, mood)
        assert len(m) == int(t[-1]["to"] * 48000) and np.isfinite(m).all() and .08 < np.abs(m).max() <= .95


@pytest.fixture
def cloud(tmp_path, monkeypatch):
    store = tmp_path / "s3"

    class S3:
        def download_file(self, b, k, dst):
            shutil.copy(store / k, dst)

        def upload_file(self, src, b, k, **kw):
            (store / k).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(src, store / k)
    monkeypatch.setattr(worker, "s3", S3())

    class Jobs:
        b, p, said = "b", "studio/", []

        def status(self, jid, **k):
            self.said.append(k)
    seen = {"voice": 0, "avatar": 0}

    def voice(items, work, on_done=None):
        seen["voice"] += len(items)
        for it in items:
            sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=220:d={1 + len(it['text']) * .02}", it["out"]])
        return {it["out"]: 1.0 for it in items}

    def talk(photo, wavs, prompt, work, sh_, log, done=lambda i, f: None):
        out = []
        for i, w in enumerate(wavs):
            seen["avatar"] += 1
            out.append(work / f"a{i}.mp4")
            sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=720x1280:r=25", "-i", w, "-shortest", "-pix_fmt", "yuv420p", out[-1]])
            done(i, out[-1])
        return out
    monkeypatch.setattr(worker, "run_voice", voice)
    monkeypatch.setattr(worker.importlib if hasattr(worker, "importlib") else __import__("importlib"), "reload", lambda m: m)
    monkeypatch.setattr(avatar_job, "talk", talk)
    monkeypatch.setattr(F, "setup_browser", lambda sh_, log: sys.executable)
    (store / "studio/uploads").mkdir(parents=True)
    (store / "studio/avatars").mkdir()
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=600x900", "-frames:v", "1", store / "studio/uploads/a.png"])
    shutil.copy(store / "studio/uploads/a.png", store / "studio/avatars/1.png")
    return Jobs(), seen, store


JOB = {"id": "x", "kind": "video", "style": "ad", "owner": "o", "voice": "w2", "lang": "en", "subtitles": True, "logo": "studio/uploads/a.png", "quality": "hd",
       "pro_ad": {"name": "Meksova", "color": "#2563EB", "side": "left", "motif": "truck", "music": "upbeat", "pill": "AI presenter", "avatar": {"key": "studio/avatars/1.png", "prompt": "a man"},
                  "parts": [{"type": "hook", "title": "You *drive.*", "say": "You drive.", "face": True}, {"type": "photo", "title": "The app", "pic": "studio/uploads/a.png", "say": "See it.", "face": False},
                            {"type": "close", "title": "Start *free*", "button": "meksova.com", "say": "Start free.", "face": True}]}}


def test_whole_ad(cloud, tmp_path):
    jobs, seen, store = cloud
    (tmp_path / "w").mkdir()
    keys, _ = worker.do_ad(jobs, "x", JOB, tmp_path / "w")
    names = [k.rsplit("/", 1)[-1] for k in keys]
    assert names[:2] == ["video.mp4", worker.UPRIGHT] and sum(n.startswith("thumb_") for n in names) == 3
    assert seen == {"voice": 3, "avatar": 2}
    a, b = probe(store / keys[0]), probe(store / keys[1])
    assert (a["video"]["width"], a["video"]["height"]) == (1920, 1080) and (b["video"]["width"], b["video"]["height"]) == (1080, 1920)
    assert abs(float(a["video"]["duration"]) - float(a["audio"]["duration"])) < .15 and float(a["video"]["duration"]) > 7
    pct = [k["progress"] for k in jobs.said if "progress" in k]
    assert pct == sorted(pct)
    # an edit of one line: the other voices and the avatar that says the same are kept
    j2 = json.loads(json.dumps(JOB))
    j2["pro_ad"]["parts"][1]["say"] = "Look at it."
    (tmp_path / "w2").mkdir()
    worker.do_ad(jobs, "y", j2, tmp_path / "w2")
    assert seen == {"voice": 4, "avatar": 2}
    # the same ad with the presenter on the full screen: nothing is read or drawn again, and the first picture is him from edge to edge
    j3 = json.loads(json.dumps(JOB))
    j3["pro_ad"].update(face_full=True, side="right")
    (tmp_path / "w3").mkdir()
    keys, _ = worker.do_ad(jobs, "z", j3, tmp_path / "w3")
    assert seen == {"voice": 4, "avatar": 2}
    for k, spots in ((keys[1], [(20, 700), (1060, 700), (540, 60)]), (keys[0], [(1800, 60), (1800, 1000)])):
        f = tmp_path / "f.png"
        sh(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.4", "-i", store / k, "-frames:v", "1", f])
        import cv2
        im = cv2.imread(str(f))
        assert all(int(im[y, x].max()) > 40 for x, y in spots), k


def test_talk_back_up(tmp_path, monkeypatch):
    photo, wav = tmp_path / "p.jpg", tmp_path / "v.wav"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=600x900", "-frames:v", "1", photo])
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=300:d=6.2", wav])

    def fake(which, items, job, pic, work, sh_, log):
        if which == "longcat":
            raise RuntimeError("CUDA out of memory")
        for it in items:
            sh(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", pic, "-i", it["wav"], "-vf", "scale=480:832", "-r", "25", "-shortest", "-pix_fmt", "yuv420p", it["out"]])
        return {"drawing_s": 1, "all_s": 2, "gpu_gb": 3}
    monkeypatch.setattr(avatar_job, "run", fake)
    out = avatar_job.talk(photo, [wav, wav], "x", tmp_path, sh, lambda m: None)
    assert len(out) == 2 and all(abs(float(probe(o)["video"]["duration"]) - 6.2) < .1 for o in out)


def film_of(items, pic):
    for it in items:
        sh(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", pic, "-i", it["wav"], "-vf", "scale=480:832", "-r", "25", "-shortest", "-pix_fmt", "yuv420p", it["out"]])
    return {"drawing_s": 1, "all_s": 2, "gpu_gb": 3}


def test_presenter_opens_and_closes(tmp_path, monkeypatch):
    """🐞 Jan 1 (his Somali ad): LongCat starts only once in one run, so every part of the presenter is its own run; a part that is ready is never drawn again."""
    runs, broken = [], [True]

    def fake(which, items, job, pic, work, sh_, log):
        runs.append((which, len(items)))
        assert which == "echo" or len(items) == 1, "default process group twice"
        if broken[0] and len(runs) > 1:
            raise RuntimeError("python failed: ❗ no memory\n" + "x" * 900)
        return film_of(items, pic)
    monkeypatch.setattr(avatar_job, "run", fake)
    photo, wav = tmp_path / "p.jpg", tmp_path / "v.wav"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=600x900", "-frames:v", "1", photo])
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=300:d=2.2", wav])
    kept = []
    with pytest.raises(RuntimeError) as e:
        avatar_job.talk(photo, [wav, wav], "x", tmp_path, sh, lambda m: None, lambda i, f: kept.append(i))
    assert kept == [0] and [r[0] for r in runs] == ["longcat", "longcat", "echo"] and str(e.value).count("❗ no memory") == 2
    broken[0], runs[:] = False, []
    assert len(avatar_job.talk(photo, [wav, wav], "x", tmp_path, sh, lambda m: None, lambda i, f: kept.append(i))) == 2
    assert runs == [("longcat", 1), ("longcat", 1)] and kept == [0, 0, 1]


def test_percent_counts_and_reason(tmp_path):
    class Jobs:
        said = []

        def status(self, jid, **k):
            self.said.append(k)
    import time
    with worker.counting(Jobs(), "x", 20, 68, .01, "Your presenter is learning to say it", every=.1):
        time.sleep(.9)
    n, pct = len(Jobs.said), [k["progress"] for k in Jobs.said]
    assert pct[0] == 20 and pct == sorted(pct) and 60 < pct[-1] < 68 and n > 3
    time.sleep(.3)
    assert len(Jobs.said) == n  # (it stops with the step)
    noisy = "ValueError: trying to initialize the default process group twice!\n/opt/a.py:5: FutureWarning: `torch.cuda.amp.autocast(args...)` is deprecated.\n  @amp.autocast(enabled=False)\n"
    assert worker.why_failed(noisy).startswith("❗ ValueError: trying") and "autocast" not in worker.why_failed(noisy)
    with pytest.raises(RuntimeError, match="signal 9, most likely not enough memory"):
        worker.sh(["bash", "-c", "kill -9 $$"])


def test_scene_steps_and_map(tmp_path, monkeypatch):
    monkeypatch.setattr(F, "setup_browser", lambda a, b: sys.executable)
    seg = tmp_path / "s.mp4"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=1920x1080:r=30:d=4", "-f", "lavfi", "-i", "sine=200:d=4", *worker.ENC, seg])
    look = {"_main": "#FFC93C", "_lang": "ti", "side": "right"}
    steps = {"type": "steps", "title": "x", "mark": "arrow", "metal": "gold", "items": [{"text": "one", "say": ""}, {"text": "two", "say": ""}]}
    mp = {"type": "map", "places": [{"name": "a", "lat": 15.5, "lon": 32.5}, {"name": "b", "lat": 13, "lon": 36.1}], "distance": None, "unit": "km"}
    for i, g in enumerate((steps, mp)):
        out = worker.add_gfx(seg, g, "one two", 4, dict(look), tmp_path / f"o{i}.mp4", False)
        a = probe(out)
        assert abs(float(a["video"]["duration"]) - 4) < .1 and "audio" in a

    def broken(*a, **k):
        raise RuntimeError("no browser")
    monkeypatch.setattr(F, "scene_graphic", broken)  # the browser does not work: the film still gets its words
    for i, g in enumerate((steps, mp)):
        assert worker.add_gfx(seg, g, "one two", 4, dict(look), tmp_path / f"p{i}.mp4", False).exists()


def test_the_air_sound_stays_under_the_music():
    """Dec 27 (Fik: "the sheeeee, I hear it loud"): where a part changes there is never more hiss than in the music between."""
    parts = [{"type": "hook", "from": 7 * i, "to": 7 * i + 7} for i in range(4)]
    m = F.music(parts, "calm")
    db = lambda x: 20 * np.log10(np.sqrt((x ** 2).mean()))
    cut = lambda x, a, b: np.concatenate([x[int((7 * i + a) * 48000):int((7 * i + b) * 48000)] for i in (1, 2, 3)])
    assert db(cut(m, -.15, .2)) < db(cut(m, 2, 5)) + 3
    assert db(cut(np.diff(m), -.15, .2)) < db(cut(np.diff(m), 2, 5)) + 6
