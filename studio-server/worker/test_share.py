"""👥 Dec 25: the GPU machines share one film — tested with pretend AI programs and a pretend S3."""
import json
import sys
import threading
import time
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

VOICE = '''
import json, os, sys, time
from pathlib import Path
for it in json.load(open(sys.argv[1])):
    if os.environ.get("HEHU_ASK") == "1":
        print("ITEM_ASK " + it["out"], flush=True)
        a = sys.stdin.readline().strip()
        if a == "stop": break
        if a != "yes": continue
    time.sleep(0.15)
    Path(it["out"]).write_text(it["text"]); print(f"ITEM_DONE {it['out']} 1.50 90", flush=True)
'''


@pytest.fixture()
def two(tmp_path, monkeypatch):
    for k in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
        monkeypatch.setenv(k, "x")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    with mock_aws():
        import share
        import worker
        s3 = boto3.client("s3")
        s3.create_bucket(Bucket="bkt")
        monkeypatch.setattr(worker, "s3", s3)
        monkeypatch.setattr(worker, "BUCKET", "bkt")
        monkeypatch.setattr(worker, "setup_tts", lambda: sys.executable)
        monkeypatch.setattr(worker, "setup_ltx", lambda: None)
        monkeypatch.setattr(worker, "fresh_helpers", lambda jobs: None)
        (tmp_path / "voice_job.py").write_text(VOICE)
        monkeypatch.setattr(worker, "HERE", tmp_path)
        a, b = share.Machines(s3, "bkt", "studio/", "main"), share.Machines(s3, "bkt", "studio/", "helper")
        a.say(job="film1")
        b.say()
        yield worker, share, s3, a, b, tmp_path


def fake_clips(who, made, seconds=0.15):
    def go(clips, work, take=None, on_done=None, others=None, total=None):
        out = set()
        for c in clips:
            a = take(Path(c["out"]).stem) if take else "yes"
            if a == "stop":
                break
            if a != "yes":
                continue
            time.sleep(seconds)
            Path(c["out"]).write_text(who())
            made.append((who(), Path(c["out"]).stem))
            out.add(c["out"])
            if on_done:
                on_done(f"CLIP_DONE {c['out']}")
        return out
    return go


def helper_loop(worker, b, root, stop):
    while not stop.is_set():
        worker.help_film(b, root)
        time.sleep(0.05)


def test_voice_parts_are_shared(two):
    worker, share, s3, a, b, tmp = two
    film = share.Film(a, "film1", 1)
    film.open("soon", clips=0)
    worker.NOW["film"] = film
    stop = threading.Event()
    (tmp / "h").mkdir()
    (tmp / "m").mkdir()
    t = threading.Thread(target=helper_loop, args=(worker, b, tmp / "h", stop))
    t.start()
    try:
        items = [{"text": f"text {i}", "voice": "x", "out": str(tmp / "m" / f"voice_{i}.mp3")} for i in range(24)]
        got = worker.run_voice(items, tmp / "m")
    finally:
        worker.NOW["film"] = None
        film.close()
        stop.set()
        t.join()
    assert len(got) == 24 and all(v == 1.5 for v in got.values())
    assert [Path(x["out"]).read_text() for x in items] == [x["text"] for x in items]
    who = [s3.get_object(Bucket="bkt", Key=k)["Body"].read().decode() for k in a.keys("studio/parts/film1/1/claim/")]
    assert len(who) == 24 and 4 < who.count("helper") < 20  # both worked, no part twice
    sec, n = film.clean()
    assert n == 1 and a.keys("studio/parts") == []


def test_clips_shared_then_the_helper_leaves_for_a_new_customer(two, monkeypatch):
    worker, share, s3, a, b, tmp = two
    made = []
    monkeypatch.setattr(worker, "make_clips", fake_clips(lambda: threading.current_thread().name, made))
    film = share.Film(a, "film1", 2)
    worker.NOW["film"] = film
    clips = []
    for i in range(12):
        (tmp / f"p{i}.jpg").write_bytes(b"x")
        clips.append({"prompt": "p", "image": str(tmp / f"p{i}.jpg"), "seconds": 5, "out": str(tmp / f"clip_{i}.mp4")})
    stop = threading.Event()
    t = threading.Thread(target=helper_loop, args=(worker, b, tmp / "h2", stop), name="H")
    t.start()
    threading.Timer(0.8, lambda: s3.put_object(Bucket="bkt", Key="studio/queue/film2", Body=b"")).start()  # a new customer
    try:
        got = worker.run_ltx(clips, tmp)
    finally:
        worker.NOW["film"] = None
        stop.set()
        t.join()
    names = [k for _, k in made]
    assert got == {c["out"] for c in clips} and len(names) == len(set(names)) == 12
    n = sum(1 for w, _ in made if w == "H")
    assert 1 <= n <= 5 and all(Path(c["out"]).exists() for c in clips)  # helped, then left after its clip


def test_a_dead_helper_loses_nothing(two, monkeypatch):
    worker, share, s3, a, b, tmp = two
    made = []
    monkeypatch.setattr(worker, "make_clips", fake_clips(lambda: "main", made, 0.01))
    film = share.Film(a, "film1", 3)
    dead = share.Film(share.Machines(s3, "bkt", "studio/", "gone"), "film1", 3)
    assert dead.take("clips", "clip_2") and dead.take("clips", "clip_3")  # a machine that died
    b_film = share.Film(b, "film1", 3)
    assert b_film.take("clips", "clip_4")
    b_film.done("clips", "clip_4", ok=False, why="out of memory")  # and one that could not make it
    worker.NOW["film"] = film
    clips = [{"prompt": "p", "image": None, "seconds": 5, "out": str(tmp / f"clip_{i}.mp4")} for i in range(5)]
    try:
        assert worker.run_ltx(clips, tmp) == {c["out"] for c in clips}
    finally:
        worker.NOW["film"] = None


def test_oregon_films_get_virginia_only_for_much_3d(two, monkeypatch):
    """🏔️ Dec 31 (Fik): Oregon first; a Virginia machine helps an Oregon film only when there is much 3D, and only with the 3D."""
    worker, share, s3, a, b, tmp = two
    west = share.Machines(s3, "bkt", "studio/", "oregon-2")
    west.west, west.rate, west.lines = True, 1.2, ("queue_oregon/",)
    did = []
    monkeypatch.setattr(worker, "shot3d", lambda jobs, jid, shot, work, i, say=None: (did.append(("shots", i)), work / "x")[1])
    monkeypatch.setattr(worker, "help_clips", lambda film, tasks, work: did.append(("clips", len(tasks))))
    film = share.Film(a, "film1", 1)
    film.post("clips", [{"id": "clip_1"}], west=True, virginia=False)
    assert share.choose(b) is None and share.choose(west)[0].jid == "film1"
    film.post("shots", [{"id": "s4", "shot": {}}, {"id": "s2", "shot": {}}], shots=True, virginia=True)
    film.open("clips")
    assert worker.help_film(b, tmp) == "worked" and did == [("shots", 4), ("shots", 2)]  # in the given order: the Short's scene first
    assert worker.help_film(b, tmp) == "" and worker.help_film(west, tmp) == "worked" and did[-1] == ("clips", 1)
    s3.put_object(Bucket="bkt", Key="studio/queue_oregon/film2", Body=b"")
    assert west.waiting() and not b.waiting()  # each looks at its own line
    sec, n = film.clean()
    assert n == 2 and film.usd >= 0 and not a.keys("studio/parts/")


def test_fair_split(two):
    worker, share, s3, a, b, tmp = two
    M = lambda n, **kw: share.Machines(s3, "bkt", "studio/", n).say(**kw)
    share.Film(a, "film1", 1).open("voice")
    M("m2", job="film2")
    share.Film(share.Machines(s3, "bkt", "studio/", "m2"), "film2", 1).open("voice", fast=False)
    M("h1", helps="film1")
    assert share.choose(b)[0].jid == "film2"  # 2 customers, 4 machines: 2 each
    M("h1", helps="film1")
    M("h3", helps="film1")
    assert share.should_leave(share.Machines(s3, "bkt", "studio/", "h3"), "film1")  # 1+2 against 1+0 → one goes over
    M("h3", helps="film2")
    assert not share.should_leave(share.Machines(s3, "bkt", "studio/", "h3"), "film2")
    share.Film(share.Machines(s3, "bkt", "studio/", "x"), "ghost", 1).open("voice")  # a film whose machine is gone gets no help
    M("h1", helps="film1"); M("h3", helps="film2")
    assert share.choose(b)[0].jid in ("film1", "film2")


def test_3d_films_are_shared_and_drawn_once(two, monkeypatch):
    """🛠️👥 Dec 31: every scene in 3D: a film that stands on several scenes is drawn once, helpers draw too, a machine that fails loses nothing."""
    worker, share, s3, a, b, tmp = two
    made = []

    def shot3d(jobs, jid, shot, work, i, say=None):
        key, f = f"studio/shots3d/{worker.shot_file(shot)}", Path(work) / f"shot_{i}.mp4"
        try:
            s3.download_file("bkt", key, str(f))
            return f
        except Exception:
            pass
        me = threading.current_thread().name
        if shot["flag"] == "sd" and me == "H":
            raise RuntimeError("the card is full")
        time.sleep(0.25)
        made.append((me, worker.shot_file(shot)))
        f.write_text("film")
        s3.upload_file(str(f), "bkt", key)
        return f
    monkeypatch.setattr(worker, "shot3d", shot3d)
    flags = ["sd", "er", "et", "so", "dj", "eg", "ke"]
    scenes = [{"footage": {"shot": {"id": "convoy", "size": "few", "flag": flags[i % 7], "light": "noon", "force": "wrap"}}} for i in range(14)]
    worker.NOW["film"], stop = share.Film(a, "film1", 9), threading.Event()
    t = threading.Thread(target=helper_loop, args=(worker, b, tmp / "h9", stop), name="H")
    t.start()
    jobs = worker.Jobs("bkt", "studio/")
    monkeypatch.setattr(jobs, "status", lambda *a, **k: None)
    try:
        got, bad = worker.shots3d(jobs, "film1", scenes, list(range(14)), tmp)
    finally:
        worker.NOW["film"] = None
        stop.set()
        t.join()
    assert not bad and sorted(got) == list(range(14)) and got[0] == got[7] and len({str(x) for x in got.values()}) == 7
    names = [n for _, n in made]
    assert len(names) == len(set(names)) == 7 and {w for w, _ in made} == {"H", "MainThread"}
