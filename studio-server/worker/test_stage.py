"""♻️📰 Dec 25: a video that stops in or after 4K goes on from there; one news story with several photos; the AI-illustration mark."""
import subprocess

import pytest

from test_worker import add_job, env, tone  # noqa: F401


def order(**more):
    return {"kind": "video", "style": "docu", "voice": "hana", "title": "Film", "lang": "ti", "subtitles": True, "quality": "4k", "youtube_copy": True,
            "music": {"volume": "low", "intro": None, "outro": None, "sections": [{"from": 0, "to": 1, "id": "a", "key": "studio/music/a.mp3", "title": "a"}]},
            "scenes": [{"text": "ሓደ።", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3}, {"text": "ክልተ።", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3}], **more}


def again(s3, worker, tmp, jid, n):
    import json
    job = json.loads(s3.get_object(Bucket="bkt", Key=f"studio/jobs/{jid}/job.json")["Body"].read())
    add_job(s3, jid, {**job, "tries": n})
    s3.delete_object(Bucket="bkt", Key=f"studio/jobs/{jid}/claim/")
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jid, tmp / f"w{n}")
    return jobs.get(f"studio/jobs/{jid}/status.json")


def test_4k_goes_on_after_a_crash(env, monkeypatch):  # noqa: F811
    worker, s3, tmp = env
    tone(tmp / "s.mp3", 5)
    s3.upload_file(str(tmp / "s.mp3"), "bkt", "studio/music/a.mp3")
    calls = {"join": 0, "4k": 0, "crash": "4k"}
    real = worker.assemble
    monkeypatch.setattr(worker, "assemble", lambda *a, **k: (calls.__setitem__("join", calls["join"] + 1), real(*a, **k))[1])

    def fourk(video, work, jobs=None, jid=None, limit=None):
        calls["4k"] += 1
        if calls["crash"] == "4k":
            raise RuntimeError("the machine stopped")
        out = work / "video_4k.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf", "scale=640:360", "-c:a", "copy", str(out)], check=True)
        return out, False
    monkeypatch.setattr(worker, "upscale_4k", fourk)
    kit = worker.share_kit
    monkeypatch.setattr(worker, "share_kit", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("stopped again")) if calls["crash"] == "thumbs" else kit(*a, **k))
    jid = "1225-230000-aaaaaa"
    add_job(s3, jid, order())
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w0")
    assert jobs.get(f"studio/jobs/{jid}/status.json")["status"] == "failed" and calls["join"] == 2  # the film + its YouTube copy
    calls["crash"] = "thumbs"  # 2nd try: straight to 4K, then it stops at the thumbnails
    assert again(s3, worker, tmp, jid, 1)["status"] == "failed" and calls["join"] == 2 and calls["4k"] == 3
    calls["crash"] = ""  # 3rd try: 4K is not made again either
    st = again(s3, worker, tmp, jid, 2)
    assert st["status"] == "done" and calls["join"] == 2 and calls["4k"] == 3, st
    names = [k.rsplit("/", 1)[-1] for k in st["outputs"]]
    assert "video.mp4" in names and "video_youtube.mp4" in names and "short.mp4" in names
    s3.download_file("bkt", f"studio/jobs/{jid}/out/video.mp4", str(tmp / "v.mp4"))
    assert worker.pic_size(tmp / "v.mp4") == (640, 360) and worker.media_seconds(tmp / "v.mp4") > 5
    assert not s3.list_objects_v2(Bucket="bkt", Prefix=f"studio/jobs/{jid}/stage/").get("Contents")


def test_a_changed_order_never_uses_the_old_film(env):  # noqa: F811
    worker, s3, tmp = env
    a = worker.stage_print(order(), [3.0, 3.0])
    assert a == worker.stage_print(order(tries=2, payment={"x": 1}), [3.0, 3.0]) and a != worker.stage_print(order(title="Other"), [3.0, 3.0])
    jobs = worker.Jobs("bkt", "studio/")
    assert worker.stage_load(jobs, "1225-230000-bbbbbb", a, tmp) is None


def test_one_news_story_with_three_photos(env, monkeypatch):  # noqa: F811
    worker, s3, tmp = env
    seen = {}
    real = worker.assemble
    monkeypatch.setattr(worker, "assemble", lambda segs, *a, **k: (seen.update(n=len(segs), ai=k.get("ai_at")), real(segs, *a, **k))[1])
    labels = []
    add = worker.add_headline
    monkeypatch.setattr(worker, "add_headline", lambda seg, label, out: (labels.append(label), add(seg, label, out))[1])
    s3.copy_object(Bucket="bkt", CopySource={"Bucket": "bkt", "Key": "studio/uploads/p.jpg"}, Key="studio/uploads/prev-1.jpg")
    sc = lambda t, no, head, img="p": {"text": t, "news_no": no, "headline": head, "image": f"studio/uploads/{img}.jpg", "motion": False, "seconds": 3}
    add_job(s3, "1225-230000-cccccc", order(style="news", quality="hd", youtube_copy=False, music=None, transitions=True, ai_mark=True, scenes=[
        sc("ሓደ።", 1, "Rain"), sc("ክልተ።", 1, ""), sc("ሰለስተ።", 1, ""), sc("ኣርባዕተ።", 2, "Market", "prev-1")]))
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    assert jobs.get("studio/jobs/1225-230000-cccccc/status.json")["status"] == "done"
    assert seen["n"] == 5 and sorted(labels) == ["1/2 · Rain", "2/2 · Market"]  # 4 scenes + ONE logo break
    assert len(seen["ai"]) == 1 and seen["ai"][0][0] > 9  # only the last scene has an AI picture


@pytest.mark.parametrize("same", [None])
def test_old_news_orders_stay_the_same(env, monkeypatch, same):  # noqa: F811
    worker, s3, tmp = env
    seen = []
    real = worker.assemble
    monkeypatch.setattr(worker, "assemble", lambda segs, *a, **k: (seen.append(len(segs)), real(segs, *a, **k))[1])
    add_job(s3, "1225-230000-dddddd", order(style="news", quality="hd", youtube_copy=False, music=None, transitions=True))
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    assert seen == [3]
