"""🏔️ Dec 26: a cheap Oregon machine is taken back in the middle of a film; the next machine goes on without losing work."""
import json
import threading
import time

import pytest

from test_worker import add_job, env, tone  # noqa: F401

JID = "1226-100000-aaaaaa"


def film():
    return {"kind": "video", "style": "docu", "voice": "hana", "title": "Film", "lang": "ti", "subtitles": True, "delivery": "nohurry",
            "scenes": [{"text": f"ክፍሊ {i}።", "image": "studio/uploads/p.jpg", "motion": i == 1, "prompt": "a train", "seconds": 3} for i in range(3)]}


@pytest.fixture()
def west(env, monkeypatch):  # noqa: F811
    worker, s3, tmp = env
    voices, clips = [], []

    def voice(items, work, on_done=None):
        out = {}
        for it in items:
            voices.append(it["text"])
            tone(it["out"], 2.5)
            out[it["out"]] = 2.5
            if on_done:
                on_done(f"ITEM_DONE {it['out']} 2.50 90")
        return out
    real = worker.run_ltx

    def ltx(cs, work, on_done=None):
        clips.extend(c["out"] for c in cs)
        made = real(cs, work)
        for c in cs:
            if on_done:
                on_done(f"CLIP_DONE {c['out']}")
        return made
    monkeypatch.setattr(worker, "run_voice", voice)
    monkeypatch.setattr(worker, "run_ltx", ltx)
    monkeypatch.setattr(worker, "OREGON", True)
    monkeypatch.setattr(worker, "clip_motion", lambda p: 9)
    jobs = worker.Jobs("bkt", "studio/")
    add_job(s3, JID, film())
    s3.delete_object(Bucket="bkt", Key=f"studio/queue/{JID}")
    s3.put_object(Bucket="bkt", Key=f"studio/queue_oregon/{JID}", Body=b"")
    return worker, s3, tmp, jobs, voices, clips


def keys(s3, pre):
    return [o["Key"] for o in s3.list_objects_v2(Bucket="bkt", Prefix=pre).get("Contents", [])]


def test_taken_back_then_virginia_goes_on(west, monkeypatch):
    worker, s3, tmp, jobs, voices, clips = west
    machines = worker.share.Machines(s3, "bkt", "studio/", "oregon-x")
    machines.start()
    machines.say(place="oregon", job=JID)
    assert jobs.claim() is None  # a Virginia machine never sees Oregon's line
    assert jobs.claim(("queue_oregon/",)) == JID
    worker.NOW.update(jid=JID, since=time.time() - 3600)
    left, reached = [], threading.Event()

    class Gone(BaseException):
        pass

    def join(*a, **k):  # AWS takes it back while the scenes are joined: the warning thread ends the program
        t = threading.Thread(target=worker.taken_back, args=(jobs, machines, left.append))
        t.start()
        t.join(20)
        reached.set()
        raise Gone()
    piece = worker.segment_from_picture
    monkeypatch.setattr(worker, "segment_from_picture", join)
    with pytest.raises(Gone):
        worker.process(jobs, JID, tmp / "w1")
    assert reached.is_set() and left == [0]
    st = jobs.get(f"studio/jobs/{JID}/status.json")
    assert st["status"] == "queued" and "Nothing is lost" in st["message"] and st["oregon_usd"] == pytest.approx(worker.RATE, abs=0.02)
    assert keys(s3, "studio/queue_slow/") and not keys(s3, "studio/worker/on/")
    assert len([k for k in keys(s3, f"studio/jobs/{JID}/keep/") if "voice" in k]) == 3 and len(voices) == 3 and len(clips) == 1
    # Virginia: nothing is read or animated again
    monkeypatch.setattr(worker, "HOLD", threading.RLock())  # (another machine = another program)
    monkeypatch.setattr(worker, "OREGON", False)
    monkeypatch.setattr(worker, "segment_from_picture", piece)
    worker.NOW.update(jid=None)
    assert jobs.claim(("queue_slow/",)) == JID
    worker.process(jobs, JID, tmp / "w2")
    st = jobs.get(f"studio/jobs/{JID}/status.json")
    assert st["status"] == "done", st
    assert len(voices) == 3 and len(clips) == 1 and "gpu_rate" not in st and st["oregon_usd"] > 1
    assert not keys(s3, f"studio/jobs/{JID}/keep/")


def test_a_problem_in_oregon_is_not_the_customers(west, monkeypatch):
    worker, s3, tmp, jobs, voices, clips = west
    monkeypatch.setattr(worker, "assemble", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("driver")))
    jobs.claim(("queue_oregon/",))
    worker.NOW.update(jid=JID, since=time.time())
    worker.process(jobs, JID, tmp / "w")
    st = jobs.get(f"studio/jobs/{JID}/status.json")
    assert st["status"] == "queued" and "driver" in st["oregon_left"] and keys(s3, "studio/queue_slow/")


def test_finished_in_oregon_and_the_machine_goes_off(west, monkeypatch):
    worker, s3, tmp, jobs, voices, clips = west
    monkeypatch.setattr(worker, "IDLE_MINUTES", 0.0)
    monkeypatch.setattr(worker, "aws_says", lambda p: "i-1" if "instance-id" in p else None)
    monkeypatch.setattr(worker, "watch_for_warning", lambda j, m: None)
    monkeypatch.setattr(worker, "fresh_helpers", lambda j: None)
    monkeypatch.setattr(worker, "safety_off", lambda m: None)
    s3.put_object(Bucket="bkt", Key="studio/queue/other", Body=b"")
    machines = worker.share.Machines(s3, "bkt", "studio/", "oregon-x")
    worker.oregon_main(jobs, machines, tmp / "r")
    st = jobs.get(f"studio/jobs/{JID}/status.json")
    assert st["status"] == "done" and st["gpu_rate"] == worker.RATE and st["made_in"] == "oregon" and keys(s3, "studio/queue/")


def test_after_the_film_is_done_the_warning_changes_nothing(west):
    worker, s3, tmp, jobs, voices, clips = west
    jobs.put(f"studio/jobs/{JID}/status.json", {"id": JID, "status": "done"})
    assert not worker.hand_back(jobs, JID, time.time(), "x") and not keys(s3, "studio/queue_slow/")


def test_drawn_pictures_are_paid_once(west):
    worker, s3, tmp, jobs, voices, clips = west
    asked = []

    def make(part):
        asked.append(len(part))
        for it in part:
            open(it["out"], "wb").write(b"x")
        return {it["out"] for it in part}
    items = [{"prompt": f"p{i}", "seed": i, "out": str(tmp / f"d{i}.jpg")} for i in range(45)]
    assert len(worker.Keep(jobs, JID, True).pictures(items, lambda it: it["prompt"], make)) == 45 and asked == [20, 20, 5]
    assert len(worker.Keep(jobs, JID, False).pictures(items, lambda it: it["prompt"], make)) == 45 and asked == [20, 20, 5]


def test_the_other_oregon_machine_goes_on_and_both_gone_means_virginia(west, monkeypatch):
    """🏔️ Dec 31 (Fik: "if two of the spot GPU go down, make sure everything goes back to Virginia")."""
    worker, s3, tmp, jobs, voices, clips = west
    one, two = (worker.share.Machines(s3, "bkt", "studio/", n) for n in ("oregon-1", "oregon-2"))
    one.say(place="oregon", job=JID)
    two.say(place="oregon", helps=JID)
    monkeypatch.setattr(worker, "WORKER_ID", "oregon-1")
    monkeypatch.setattr(worker, "HOLD", __import__("threading").RLock())
    monkeypatch.setitem(worker.NOW, "machines", one)
    worker.NOW.update(jid=jobs.claim(("queue_oregon/",)), since=worker.time.time() - 60)
    worker.taken_back(jobs, one, leave=lambda c: None)
    assert keys(s3, "studio/queue_oregon/") == [f"studio/queue_oregon/{JID}"] and not keys(s3, "studio/queue/")
    monkeypatch.setattr(worker, "WORKER_ID", "oregon-2")
    monkeypatch.setitem(worker.NOW, "machines", two)
    worker.NOW.update(jid=None, since=0)
    worker.taken_back(jobs, two, leave=lambda c: None)  # it had not even begun: the film must not wait there
    assert not keys(s3, "studio/queue_oregon/") and keys(s3, "studio/queue/") + keys(s3, "studio/queue_slow/")
    worker.NOW.update(jid=None, since=0)
