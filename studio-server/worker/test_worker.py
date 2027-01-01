"""Local test of the worker with fake AWS (moto) and fake AI programs (a tone for the voice, a test pattern for
the AI clip). It checks the real ffmpeg steps: scenes, held last frame, zoom on pictures, subtitles, logo.
Run:  python3 -m pytest -q studio-server/worker"""
import json
import re
import os
import subprocess
import sys

import boto3
import pytest
from moto import mock_aws

sys.path.insert(0, os.path.dirname(__file__))


def tone(path, seconds):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}",
                    "-ac", "1", str(path)], check=True)


@pytest.fixture()
def env(monkeypatch, tmp_path):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "x")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "x")
    with mock_aws():
        s3 = boto3.client("s3")
        s3.create_bucket(Bucket="bkt")
        import importlib
        import worker
        importlib.reload(worker)

        def fake_voice(items, work):
            for it in items:
                tone(it["out"], 2.5)
            return {it["out"]: 2.5 for it in items}

        def fake_ltx(clips, work):
            for c in clips:
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                                f"testsrc=size=1344x768:rate=24:duration={c['seconds']}", str(c["out"])], check=True)
            return {c["out"] for c in clips}

        monkeypatch.setattr(worker, "run_voice", fake_voice)
        monkeypatch.setattr(worker, "run_ltx", fake_ltx)
        pic = tmp_path / "p.jpg"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1600x900", "-frames:v", "1", str(pic)], check=True)
        logo = tmp_path / "logo.png"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=400x160", "-frames:v", "1", str(logo)], check=True)
        s3.upload_file(str(pic), "bkt", "studio/uploads/p.jpg")
        s3.upload_file(str(logo), "bkt", "studio/uploads/logo.png")
        yield worker, s3, tmp_path


def add_job(s3, jid, job):
    s3.put_object(Bucket="bkt", Key=f"studio/jobs/{jid}/job.json", Body=json.dumps(job).encode())
    s3.put_object(Bucket="bkt", Key=f"studio/jobs/{jid}/status.json", Body=json.dumps({"id": jid, "status": "queued"}).encode())
    s3.put_object(Bucket="bkt", Key=f"studio/queue/{jid}", Body=b"")


def test_video_job(env):
    worker, s3, tmp = env
    job = {"kind": "video", "voice": "studio_same", "logo": "studio/uploads/logo.png", "subtitles": True, "scenes": [
        {"text": "ሰላም ኩልኹም። እዚ ናይ ሎሚ ዜና እዩ።", "prompt": "a camel walking", "image": None, "motion": True, "seconds": 3},
        {"text": "ጽቡቕ ኩነታት ኣየር", "prompt": "", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 4},
        {"text": "", "prompt": "", "image": None, "motion": False, "seconds": 2},
    ]}
    add_job(s3, "1207-080000-aaaaaa", job)
    jobs = worker.Jobs("bkt", "studio/")
    jid = jobs.claim()
    assert jid == "1207-080000-aaaaaa" and jobs.claim() is None
    worker.process(jobs, jid, tmp / "work")
    st = jobs.get(f"studio/jobs/{jid}/status.json")
    assert st["status"] == "done", st
    out = tmp / "video.mp4"
    s3.download_file("bkt", f"studio/jobs/{jid}/out/video.mp4", str(out))
    dur = worker.media_seconds(out)
    # scene 1: max(3, 2.5 + 0.4) = 3 · scene 2: max(4, 2.9) = 4 · scene 3: 2  -> 9 seconds
    assert 8.7 < dur < 9.4, dur
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(out)],
                                     capture_output=True, text=True).stdout)
    v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
    assert (v["width"], v["height"]) == (1920, 1080)  # 📺 Dec 18: Full HD
    assert any(s["codec_type"] == "audio" for s in info["streams"])
    srt = s3.get_object(Bucket="bkt", Key=f"studio/jobs/{jid}/out/subtitles.srt")["Body"].read().decode()
    assert "ሰላም" in srt and "00:00:03,000" in srt


def test_voice_job_and_failure(env):
    worker, s3, tmp = env
    add_job(s3, "1207-080001-bbbbbb", {"kind": "voice", "voice": "studio_same", "text": "ሰላም"})
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    st = jobs.get("studio/jobs/1207-080001-bbbbbb/status.json")
    assert st["status"] == "done" and st["outputs"] == ["studio/jobs/1207-080001-bbbbbb/out/voice.mp3"]
    # a voice that fails -> the job is marked failed with a plain message
    worker.run_voice = lambda items, work: {}
    add_job(s3, "1207-080002-cccccc", {"kind": "voice", "voice": "studio_same", "text": "ሰላም"})
    worker.process(jobs, jobs.claim(), tmp / "w")
    st = jobs.get("studio/jobs/1207-080002-cccccc/status.json")
    assert st["status"] == "failed" and "Try again" in st["message"]


def test_voice_many_texts(env):
    worker, s3, tmp = env
    add_job(s3, "1207-080003-dddddd", {"kind": "voice", "voice": "studio_same", "texts": ["ሰላም", "ሓደ", "ክልተ"]})
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    st = jobs.get("studio/jobs/1207-080003-dddddd/status.json")
    assert st["status"] == "done" and [k.rsplit("/", 1)[1] for k in st["outputs"]] == ["voice_1.mp3", "voice_2.mp3", "voice_3.mp3"]


def test_video_with_saved_intro_and_outro(env):
    worker, s3, tmp = env
    job = {"kind": "video", "voice": "studio_same", "logo": "studio/uploads/logo.png", "subtitles": True,
           "intro": {"text": "ሰላም! እዚ ዜና ፊክረ እዩ።", "name": "Fikre News"},
           "outro": {"text": "የቐንየልና።", "name": "ዜና ፊክረ"},
           "scenes": [{"text": "ጽቡቕ ኩነታት ኣየር", "prompt": "", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3}]}
    add_job(s3, "1207-090000-eeeeee", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w2")
    st = jobs.get("studio/jobs/1207-090000-eeeeee/status.json")
    assert st["status"] == "done", st
    out = tmp / "v2.mp4"
    s3.download_file("bkt", "studio/jobs/1207-090000-eeeeee/out/video.mp4", str(out))
    # intro max(4, 2.9) + scene max(3, 2.9) + outro 4 -> 11 seconds
    assert 10.6 < worker.media_seconds(out) < 11.5
    srt = s3.get_object(Bucket="bkt", Key="studio/jobs/1207-090000-eeeeee/out/subtitles.srt")["Body"].read().decode()
    assert srt.index("ሰላም") < srt.index("ጽቡቕ") < srt.index("የቐንየልና")


def test_news_stings_headlines_and_style_pace(env):
    worker, s3, tmp = env
    seen = []
    real = worker.run_voice

    def spy(items, work):
        seen.extend(items)
        return real(items, work)
    worker.run_voice = spy
    job = {"kind": "video", "style": "news", "voice": "studio_same", "logo": "studio/uploads/logo.png", "subtitles": True,
           "transitions": True, "scenes": [
               {"text": "ቀዳማይ ዜና", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3, "headline": "ኩነታት ኣየር · Weather"},
               {"text": "ካልኣይ ዜና", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3, "headline": "Sports"}]}
    add_job(s3, "1208-090000-ffffff", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w3")
    st = jobs.get("studio/jobs/1208-090000-ffffff/status.json")
    assert st["status"] == "done", st
    out = tmp / "v3.mp4"
    s3.download_file("bkt", "studio/jobs/1208-090000-ffffff/out/video.mp4", str(out))
    # story 1: max(3, 2.5 + 0.4) = 3 · sting 1.5 · story 2: 3  -> 7.5 seconds
    assert 7.2 < worker.media_seconds(out) < 7.9
    assert all(it["tune"] == worker.STYLE_TUNE["news"] for it in seen) and len(seen) == 2  # the sting has no voice
    # documentary: slower and calmer -> longer quiet after each scene's voice
    seen.clear()
    add_job(s3, "1208-090001-aaaaaa", {"kind": "video", "style": "docu", "voice": "studio_same", "subtitles": False,
                                       "scenes": [{"text": "ሰላም", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3}]})
    worker.process(jobs, jobs.claim(), tmp / "w4")
    out2 = tmp / "v4.mp4"
    s3.download_file("bkt", "studio/jobs/1208-090001-aaaaaa/out/video.mp4", str(out2))
    assert seen[0]["tune"]["cfg_add"] < 0 and 3.2 < worker.media_seconds(out2) < 3.7  # 2.5 + 0.9


def test_presenter_intro_and_corner(env, monkeypatch):
    worker, s3, tmp = env
    s3.upload_file(str(tmp / "p.jpg"), "bkt", "studio/presenters/src/rodas_1.jpg")
    asked = []

    def fake_lipsync(items, work):  # a moving test picture as long as the voice, instead of LatentSync
        for it in items:
            asked.append(it["i"])
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=25:duration=2.6",
                            str(it["out"])], check=True)
        return {it["out"] for it in items}
    monkeypatch.setattr(worker, "run_lipsync", fake_lipsync)
    job = {"kind": "video", "style": "news", "voice": "studio_same", "logo": "studio/uploads/logo.png", "subtitles": True,
           "intro": {"text": "ሰላም! እዚ ዜና እዩ።", "name": "Fikre News"},
           "presenter": {"id": "rodas", "name": "Rodas", "mode": "corner", "photo": "studio/presenters/src/rodas_1.jpg"},
           "scenes": [{"text": "ቀዳማይ ዜና", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3},
                      {"text": "", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3}]}
    add_job(s3, "1208-100000-aaaaaa", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w5")
    st = jobs.get("studio/jobs/1208-100000-aaaaaa/status.json")
    assert st["status"] == "done", st
    assert asked == [0, 1]  # the intro and the scene with words (a silent scene needs no lip sync)
    out = tmp / "v5.mp4"
    s3.download_file("bkt", "studio/jobs/1208-100000-aaaaaa/out/video.mp4", str(out))
    assert 9.6 < worker.media_seconds(out) < 10.4  # intro 4 + 3 + 3
    # inside the scene with words: the presenter's corner box (with its white frame) is at the bottom left
    px = subprocess.run(["ffmpeg", "-v", "error", "-ss", "5.5", "-i", str(out), "-frames:v", "1", "-vf", "crop=2:2:39:510,scale=1:1",
                         "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], capture_output=True).stdout
    assert len(px) == 3 and min(px) > 200, px  # white-ish = the frame of the presenter box


def song(tmp, name, freq):
    path = tmp / name
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency={freq}:duration=3",
                    "-ac", "2", str(path)], check=True)
    return path


def level(path, start, length=0.6):
    r = subprocess.run(["ffmpeg", "-ss", str(start), "-t", str(length), "-i", str(path), "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(r.split("mean_volume:")[1].split("dB")[0])


def test_background_music_parts_and_change(env):
    worker, s3, tmp = env
    for name, f in (("a.mp3", 220), ("b.mp3", 660), ("c.mp3", 330)):  # 3-second songs: they must loop to fill their part
        s3.upload_file(str(song(tmp, name, f)), "bkt", f"studio/music/tracks/{name}")
    k = lambda n: f"studio/music/tracks/{n}"
    job = {"kind": "video", "voice": "studio_same", "style": "movie", "subtitles": False,
           "intro": {"text": "ሰላም", "name": "Mesob"},
           "music": {"volume": "low", "intro": {"id": "i", "key": k("c.mp3"), "title": "C"},
                     "sections": [{"from": 0, "to": 1, "id": "a", "key": k("a.mp3"), "title": "A"},
                                  {"from": 2, "to": 3, "id": "b", "key": k("b.mp3"), "title": "B"}]},
           "scenes": [{"text": "ሰላም", "prompt": "", "image": None, "motion": False, "seconds": 4}] * 4}
    job["music_breaths"] = False  # (this test measures the song parts; breaths are tested on their own)
    add_job(s3, "1209-090000-cccccc", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "work")
    st = jobs.get("studio/jobs/1209-090000-cccccc/status.json")
    assert st["status"] == "done" and st["music_master"], st
    out = tmp / "music.mp4"
    s3.download_file("bkt", "studio/jobs/1209-090000-cccccc/out/video.mp4", str(out))
    assert 19.6 < worker.media_seconds(out) < 20.5  # intro 4 + 4 scenes x 4 = 20 seconds, same as without music
    times = jobs.get("studio/jobs/1209-090000-cccccc/master/times.json")
    assert times["ends"]["intro"] == 4 and times["starts"]["2"] == 12
    # music is heard in the quiet end of each scene (the fake voice lasts 2.5 s)
    assert -55 < level(out, 7.0) < -10 and -55 < level(out, 15.0) < -10  # (Dec 18: music quieter)
    parts = worker.music_times(job["music"], 4, {int(a): b for a, b in times["starts"].items()}, times["ends"], 0, None)
    assert [(p["key"][-5:], p["start"], p["end"]) for p in parts] == [("c.mp3", 0, 4), ("a.mp3", 4, 12), ("b.mp3", 12, 20)]
    # 🎵 change music: no music at all -> the quiet ends are silent now
    add_job(s3, "1209-091000-dddddd", {"kind": "remix", "parent": "1209-090000-cccccc", "music": None})
    worker.process(jobs, jobs.claim(), tmp / "work")
    assert jobs.get("studio/jobs/1209-091000-dddddd/status.json")["status"] == "done"
    plain = tmp / "plain.mp4"
    s3.download_file("bkt", "studio/jobs/1209-091000-dddddd/out/video.mp4", str(plain))
    assert level(plain, 7.0) < -60
    # ... and one song for everything
    add_job(s3, "1209-092000-eeeeee", {"kind": "remix", "parent": "1209-090000-cccccc",
                                       "music": {"volume": "medium", "sections": [{"from": 0, "to": 3, "key": k("b.mp3")}]}})
    worker.process(jobs, jobs.claim(), tmp / "work")
    one = tmp / "one.mp4"
    s3.download_file("bkt", "studio/jobs/1209-092000-eeeeee/out/video.mp4", str(one))
    assert -40 < level(one, 7.0) < -8 and 19.6 < worker.media_seconds(one) < 20.5


def test_voice_card_job(env, monkeypatch):
    worker, s3, tmp = env
    seen = {}
    def fake(job, work):
        seen.update(job)
        return {"card": "training/v2/cards2/cards/news_blend.pt", "samples": [job["samples_prefix"] + "sample_news_blend.mp3"]}
    monkeypatch.setattr(worker, "run_voice_card", fake)
    add_job(s3, "1210-120000-ffffff", {"kind": "voicecard", "name": "news_blend", "base": "studio_same",
                                       "speakers": [{"name": "reader", "weight": 0.35, "keys": ["news_reader/a.mp3"]}],
                                       "sentences": ["ሰላም።"]})
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "work")
    st = jobs.get("studio/jobs/1210-120000-ffffff/status.json")
    assert st["status"] == "done" and "news_blend.pt" in st["message"], st
    assert st["outputs"] == ["studio/jobs/1210-120000-ffffff/out/sample_news_blend.mp3"]
    assert seen["samples_prefix"] == "studio/jobs/1210-120000-ffffff/out/"


def test_align_job(env, monkeypatch):
    worker, s3, tmp = env
    monkeypatch.setattr(worker, "run_align", lambda job, work: ["PAIR bahri 30 27 88", "MANIFEST training/v2/news_reader/manifest.jsonl 27 4.1"])
    add_job(s3, "1210-130000-aaaaaa", {"kind": "align", "pairs": [{"name": "bahri", "audio": ["news_reader/13.mp3"], "text": "ሰላም።"}]})
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "work")
    st = jobs.get("studio/jobs/1210-130000-aaaaaa/status.json")
    assert st["status"] == "done" and st["message"] == "27 sentence clips · 4.1 minutes" and st["report"][0].startswith("PAIR")


def test_train_job(env, monkeypatch):
    worker, s3, tmp = env
    seen = {}
    def fake(job, work):
        seen.update(job)
        return ["SAMPLE training/v3/studio/sample_old_model.mp3", "SAMPLE training/v3/studio/sample_new_model.mp3",
                "RESULT 84.0 87.5 9000 8000"]
    monkeypatch.setattr(worker, "run_train", fake)
    monkeypatch.setattr(worker, "machine_minutes", lambda: 20.0)
    for n in ("old", "new"):
        s3.put_object(Bucket="bkt", Key=f"training/v3/studio/sample_{n}_model.mp3", Body=b"mp3")
    add_job(s3, "1210-140000-bbbbbb", {"kind": "train", "data_key": "training/v3/studio/data.jsonl", "budget_min": 150, "tests": ["ሰላም።"]})
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "work")
    st = jobs.get("studio/jobs/1210-140000-bbbbbb/status.json")
    assert st["status"] == "done" and "84.0% clear → new model 87.5%" in st["message"], st
    assert seen["status_key"] == "studio/jobs/1210-140000-bbbbbb/status.json" and seen["budget_min"] <= 150
    # samples are copied into the order's own folder (the website may only read studio/…)
    assert st["outputs"] == ["studio/jobs/1210-140000-bbbbbb/out/sample_old_model.mp3",
                             "studio/jobs/1210-140000-bbbbbb/out/sample_new_model.mp3"]


def test_edit_video_reuses_unchanged_scenes(env, monkeypatch):
    """✏️ Dec 15: an edit remakes only the changed / new scenes; unchanged scenes reuse their kept pieces."""
    worker, s3, tmp = env
    scenes = [{"text": f"ትዕይንቲ {n}።", "prompt": "", "image": None, "motion": False, "seconds": 2} for n in range(1, 4)]
    job = {"kind": "video", "voice": "studio_same", "subtitles": True, "style": "movie", "scenes": scenes}
    add_job(s3, "1215-100000-aaaaaa", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w1")
    idx = jobs.get("studio/jobs/1215-100000-aaaaaa/segs/index.json")
    assert len(idx["pieces"]) == 3
    said = []
    real = worker.run_voice

    def counting(items, work):
        said.extend(it["text"] for it in items)
        return real(items, work)
    monkeypatch.setattr(worker, "run_voice", counting)
    edited = [scenes[0], {**scenes[1], "text": "ዝተቐየረ ትዕይንቲ።"}, {"text": "ሓድሽ።", "prompt": "", "image": None, "motion": False, "seconds": 2}, scenes[2]]
    add_job(s3, "1215-110000-bbbbbb", {**job, "scenes": edited, "base": "1215-100000-aaaaaa"})
    worker.process(jobs, jobs.claim(), tmp / "w2")
    st = jobs.get("studio/jobs/1215-110000-bbbbbb/status.json")
    assert st["status"] == "done", st
    assert sorted(said) == sorted(["ዝተቐየረ ትዕይንቲ።", "ሓድሽ።"])  # only the 2 changed/new scenes got a new voice
    assert "2 of 4 scenes kept" in st.get("edit_note", "")
    out = tmp / "e.mp4"
    s3.download_file("bkt", "studio/jobs/1215-110000-bbbbbb/out/video.mp4", str(out))
    assert 10.5 < worker.media_seconds(out) < 12.5
    idx2 = jobs.get("studio/jobs/1215-110000-bbbbbb/segs/index.json")
    assert idx2["pieces"][0]["key"] == idx["pieces"][0]["key"] and len(idx2["pieces"]) == 4


def test_youtube_copy_and_english_subtitles(env):
    """📺🔤 Dec 15: optional YouTube copy without burned-in subtitles + one .srt per language; English subtitles."""
    worker, s3, tmp = env
    job = {"kind": "video", "voice": "studio_same", "subtitles": True, "style": "movie", "subs": "both", "youtube_copy": True,
           "lang": "ti", "scenes": [{"text": "ሰላም ኩልኹም።", "sub": "Hello everyone.", "prompt": "", "image": None, "motion": False, "seconds": 3}]}
    add_job(s3, "1215-140000-cccccc", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    st = jobs.get("studio/jobs/1215-140000-cccccc/status.json")
    assert st["status"] == "done", st
    names = [k.rsplit("/", 1)[-1] for k in st["outputs"]]
    assert names[0] == "video.mp4" and "video_youtube.mp4" in names and "captions_ti.srt" in names and "captions_en.srt" in names
    en = s3.get_object(Bucket="bkt", Key="studio/jobs/1215-140000-cccccc/out/captions_en.srt")["Body"].read().decode()
    burned = s3.get_object(Bucket="bkt", Key="studio/jobs/1215-140000-cccccc/out/subtitles.srt")["Body"].read().decode()
    assert "Hello everyone." in en and "ሰላም" not in en and "ሰላም" in burned and "Hello everyone." in burned


def test_opening_and_closing_cards(env):
    """🎬 Dec 17: the film's own opening (big title) and closing (the end + credits) cards around the story."""
    worker, s3, tmp = env
    job = {"kind": "video", "voice": "studio_same", "subtitles": True, "style": "movie", "lang": "ti",
           "opening": {"big": "ኣቤድሜሌክ", "small": "Jeremiah 38", "image": None, "draw": "", "seconds": 4},
           "closing": {"big": "ኣምላኽ ይባርኽኩም", "small": "Made with HehuLab Studio", "image": None, "draw": "", "seconds": 5},
           "scenes": [{"text": "ሰላም ኩልኹም።", "prompt": "", "image": None, "motion": False, "seconds": 3}]}
    add_job(s3, "1217-090000-dddddd", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    st = jobs.get("studio/jobs/1217-090000-dddddd/status.json")
    assert st["status"] == "done", st
    out = tmp / "v.mp4"
    s3.download_file("bkt", "studio/jobs/1217-090000-dddddd/out/video.mp4", str(out))
    assert 11.5 < worker.media_seconds(out) < 14.5
    idx = jobs.get("studio/jobs/1217-090000-dddddd/segs/index.json")
    assert len(idx["pieces"]) == 3  # opening · story · closing, each kept for ✏️ edits


def test_moment_cuts_into_mood_music(env):
    """⚡ Dec 17: a special moment plays its own song over just its scene, then the mood music comes back."""
    worker, s3, tmp = env
    music = {"sections": [{"from": 0, "to": 2, "key": "calm"}], "intro": {"key": "op"}, "outro": {"key": "end"},
             "moments": [{"at": 1, "key": "zap"}]}
    parts = worker.music_times(music, 3, {0: 6.0, 1: 11.0, 2: 16.0}, {"intro": 6.0, "body": 21.0, "all": 29.0}, 0, 4)
    got = [(t["key"], t["start"], t["end"]) for t in parts]
    assert got == [("op", 0.0, 6.0), ("calm", 6.0, 11.0), ("zap", 11.0, 16.0), ("calm", 16.0, 21.0), ("end", 21.0, 29.0)]
    assert parts[2].get("moment")


def test_failed_drawing_stops_with_a_clear_message(env, monkeypatch):
    """🛑 Dec 17 (Lost Goat): if our AI can't draw, the video stops and says so — no random cartoons, no charge."""
    worker, s3, tmp = env
    monkeypatch.setattr(worker, "draw_pictures", lambda items, work, style="photo": set())
    worker.DRAW_ERROR[0] = "Cannot access gated repo FLUX.1-schnell"
    job = {"kind": "video", "voice": "studio_same", "subtitles": True, "style": "anim", "lang": "ti",
           "scenes": [{"text": "ሰላም።", "prompt": "", "image": None, "draw": "a white goat", "motion": True, "seconds": 3}]}
    add_job(s3, "1217-120000-eeeeee", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    st = jobs.get("studio/jobs/1217-120000-eeeeee/status.json")
    assert st["status"] == "failed"
    assert "could not draw the picture for scene 1" in st["message"] and "not charged" in st["message"]
    assert "gated" in st["owner_error"]


def test_openai_draws_first_flux_does_the_rest(env, monkeypatch):
    """🎨 Dec 17: OpenAI draws first; anything it can't draw goes to our free FLUX."""
    import base64, io, json as J, subprocess, urllib.request
    worker, s3, tmp = env
    png = tmp / "x.png"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=green:s=64x48", "-frames:v", "1", str(png)], check=True)
    b64 = base64.b64encode(png.read_bytes()).decode()
    monkeypatch.setattr(worker, "_ssm", lambda n: "sk-test" if n.endswith("openai_key") else "")
    calls = []

    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def fake(req, timeout=0):
        body = J.loads(req.data)
        calls.append(body["model"])
        if "goat" not in body["prompt"]:
            raise RuntimeError("busy")
        return R(J.dumps({"data": [{"b64_json": b64}]}).encode())
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    monkeypatch.setattr(worker, "flux_draw", lambda items, work, style="photo": {it["out"] for it in items})
    items = [{"prompt": "a white goat", "out": str(tmp / "a.jpg")}, {"prompt": "a barn", "out": str(tmp / "b.jpg")}]
    got = worker.draw_pictures(items, tmp, "cartoon")
    assert got == {str(tmp / "a.jpg"), str(tmp / "b.jpg")} and (tmp / "a.jpg").exists()
    assert calls[0] == worker.OPENAI_IMAGE_MODELS[0] and worker.OPENAI_USED[0] == 1


def test_music_cue_can_cover_a_few_scenes(env):
    """🎵 Dec 17: an automatic cue spans scenes 1–2, then the mood music returns."""
    worker, s3, tmp = env
    music = {"sections": [{"from": 0, "to": 3, "key": "calm"}], "moments": [{"at": 1, "to": 2, "key": "run"}]}
    parts = worker.music_times(music, 4, {0: 0.0, 1: 5.0, 2: 10.0, 3: 15.0}, {"intro": 0.0, "body": 20.0, "all": 20.0}, None, None)
    assert [(t["key"], t["start"], t["end"]) for t in parts] == [("calm", 0.0, 5.0), ("run", 5.0, 15.0), ("calm", 15.0, 20.0)]


def test_girl_voice_follows_the_kind():
    """👩 Dec 21 (Fik): news → news reading · ads + animation → lively · documentary/movie/series/story → storytelling.
    Older voices stay as they are (old videos keep their voice in edits)."""
    import worker
    c = lambda v, st: worker.voice_card({"voice": v, "style": st})
    assert c("zuri", "news") == "jb_news_zuri" and c("hana", "ad") == "jb_lively_hana" and c("ayana", "anim") == "jb_lively_ayana"
    assert all(c("hana", st) == "jb_story_hana" for st in ("docu", "movie", "series", "story", None))
    assert c("studio_same", "news") == "studio_same"
    it = worker.voice_items({"voice": "zuri", "style": "news"}, [{"text": "ሰላም", "out": "a.mp3"}])[0]
    tune = {"cfg_add": -0.1, "speed": 1.05, "gap": 0.6}  # 🎵 Dec 27: a new voice reads the way Fik heard it (its own speed), only the pauses of the kind stay
    new = worker.voice_items({"voice": "w1", "style": "ad", "speed": 1.1}, [{"text": "ሰላም", "out": "a.mp3", "tune": tune}])[0]
    assert new["voice"] == "jb_lively_w1" and new["fallback"] == "jb_story_w1" and new["tune"]["speed"] == 1.1 and new["tune"]["cfg_add"] == 0 and new["tune"]["gap"] == 0.6
    assert worker.voice_items({"voice": "hana", "style": "docu"}, [{"text": "ሰላም", "out": "a.mp3", "tune": tune}])[0]["tune"] == tune
    assert it["voice"] == "jb_news_zuri" and it["fallback"] == "jb_story_zuri"


def test_ai_clip_moves_the_subject():
    """🎥 Dec 22 (Fik: the train didn't move): every AI clip asks for real movement; the planner's what_moves leads."""
    import worker
    w = worker.motion_words({"what_moves": "the steam train drives from left to right"})
    assert w.startswith("Movement: the steam train drives from left to right") and "vehicles drive" in w
    assert worker.motion_words({}).startswith("Clear, natural")


def test_music_breaths_and_subtitles_follow_the_voice():
    """🎵 Dec 24 (Fik): a music breath after the title line + every 4 scenes; the subtitles never run into the breath."""
    import worker
    worker.PADS = {0: 4.0}
    srt = worker.make_srt([{"text": "ሓደ ክልተ ሰለስተ"}, {"text": "ኣርባዕተ ሓሙሽተ"}], [7.0, 3.0])
    worker.PADS = {}
    first_end = srt.split("\n")[1].split(" --> ")[1]
    assert first_end.startswith("00:00:02,9")  # the first line ends with its voice (3 s), not at 7 s
    assert "00:00:07,000 -->" in srt  # the second line starts after the breath


def test_cards_start_under_the_logo(env):
    """🏷️ Dec 24 (Fik: "the logo covers the place card"): every right-side graphic starts below the corner logo's box."""
    import re
    worker, _, _ = env
    logo_end = int(28 * worker.S) + worker.LOGO_BOX[1]
    for g in ({"type": "place", "name": "ዳርፉር", "when": "2013", "sub": "ሱዳን"}, {"type": "place", "when": "2013"}, {"type": "points", "items": [{"text": "ሓደ ነጥቢ"}] * 5},
              {"type": "count", "to": 5, "label": "ሰባት"}, {"type": "quote", "text": "ሰላም ንኹሉ", "who": "Abel"},
              {"type": "bar", "title": "x", "bars": [{"label": "a", "value": 3}, {"label": "b", "value": 4}]}):
        ev = worker.gfx_events(g, "ሰላም", 8, {})
        assert ev and all(p[1] > logo_end for p in worker.PANELS), (g["type"], worker.PANELS)


def test_subscribe_time(env):
    """🔔 Dec 24: near 20 s, never on a card or a sad / death scene; the closing card when the whole story is sad."""
    worker, _, _ = env
    ok, sad = {"text": "ሰላም ንኹሉ"}, {"text": "ብዙሓት ሰባት ተቐቲሎም።"}
    assert worker.subscribe_at([ok] * 10, [6.0] * 10) == 20.0
    t = worker.subscribe_at([ok, sad, sad, sad, sad, ok, ok], [6.0] * 7)
    assert t == 30.0 or t + worker.SUB_SECONDS <= 6.0
    assert 24 < worker.subscribe_at([sad] * 4 + [{"card": "end"}], [6.0] * 5) < 25
    assert worker.subscribe_at([sad] * 5, [6.0] * 5) is None
    assert worker.subscribe_at([ok], [6.0]) is None


@pytest.mark.parametrize("style", ["docu", "news", "movie", "ad", "anim"])
def test_robot_video_every_kind(env, style):
    """🤖 The robot test video: one small video of every kind with everything on — logo, own intro, cards, a graphic, the
    Subscribe graphic, both subtitles, music, YouTube copy. Run before every push."""
    worker, s3, tmp = env
    own = tmp / "own.webm.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=360x640:r=25:d=2", "-pix_fmt", "yuv420p", str(own)], check=True)  # (upright, no sound)
    s3.upload_file(str(own), "bkt", "studio/uploads/clip-0123456789ab.mp4")
    song = tmp / "s.mp3"
    tone(song, 5)
    s3.upload_file(str(song), "bkt", "studio/music/a.mp3")
    gfx = None if style == "anim" else {"type": "place", "name": "Asmara", "when": "1995", "sub": "", "say": ""}
    job = {"kind": "video", "voice": "hana", "style": style, "lang": "ti", "subs": "both", "subtitles": True, "youtube_copy": True, "logo": "studio/uploads/logo.png",
           "own_intro": {"key": "studio/uploads/clip-0123456789ab.mp4", "seconds": 2}, "yt_sub": {"channel": "Mesob"}, "transitions": style == "news",
           "music": {"volume": "low", "intro": {"id": "a", "key": "studio/music/a.mp3", "title": "a"}, "outro": None,
                     "sections": [{"from": 0, "to": 3, "id": "a", "key": "studio/music/a.mp3", "title": "a"}]},
           "scenes": [{"text": "ሰላም ኩልኹም።", "sub": "Hello all.", "image": "studio/uploads/p.jpg", "motion": k == 1, "prompt": "x", "seconds": 5, "gfx": gfx if k == 0 else None} for k in range(4)]}
    if style != "anim":  # 🎞️ Dec 27: a free real clip (webm, another size and speed) + one that is gone: the film is still made
        clip = tmp / "real.webm"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=854x480:r=30:d=4", "-c:v", "libvpx", str(clip)], check=True)
        s3.upload_file(str(clip), "bkt", "studio/uploads/foot-0123456789ab.webm")
        job["scenes"][2]["footage"] = {"key": "studio/uploads/foot-0123456789ab.webm", "from": 1.0, "seconds": 4, "credit": "O'Neil: 100% / Pixabay"}
        job["scenes"][3]["footage"] = {"key": "studio/uploads/foot-ffffffffffff.mp4", "from": 0, "seconds": 4, "credit": "Pexels"}
    if style in ("docu", "movie", "anim"):
        job["closing"] = {"big": "ስለ ዝተኸታተልኩምና ነመስግን", "small": "", "sources": "ምንጭታት፡ ሮይተርስ", "channel": "Mesob", "image": None, "seconds": 4}
    else:
        job["outro"] = {"text": "የቐንየልና", "name": "Mesob"}
    if style == "docu":  # 🎼 Dec 31: the film's own AI song (made right after the voice; the first try fails)
        tries, real = [], worker.make_ai_music
        worker.make_ai_music = lambda ai, secs, w, seed=7: tries.append((seed, secs)) or (song if len(tries) > 1 else None)
        ai = {"id": "ai", "key": "@ai", "title": "AI music"}
        job["music"] = {"volume": "low", "ai": {"genre": "calm", "idea": "slow"}, "intro": ai, "outro": None, "moments": [], "sections": [{"from": 0, "to": 3, **ai}]}
    jid = "1224-090000-eeeeee"
    add_job(s3, jid, job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    st = jobs.get(f"studio/jobs/{jid}/status.json")
    assert st["status"] == "done", st
    assert st["took_seconds"] >= 0 and "Subscribe" not in (st.get("message") or "")
    idx = jobs.get(f"studio/jobs/{jid}/segs/index.json")
    out = tmp / "v.mp4"
    s3.download_file("bkt", f"studio/jobs/{jid}/out/video.mp4", str(out))
    assert abs(worker.media_seconds(out) - sum(p["dur"] for p in idx["pieces"])) < 1.0
    assert jobs.get(f"studio/jobs/{jid}/master/times.json")["quiet"][0][0] == 0.0  # no library music under the own intro
    s3.download_file("bkt", f"studio/jobs/{jid}/out/video_youtube.mp4", str(out))
    # 📱🖼️ Dec 25: the upright Short (30 seconds at most) + 4 designed thumbnails, for every kind
    names = [k.rsplit("/", 1)[-1] for k in st["outputs"]]
    assert names[0] == "video.mp4" and "short.mp4" in names and [n for n in names if re.fullmatch(r"thumb_\d\.jpg", n)].__len__() == 4 and any(n.endswith("_big.jpg") for n in names)
    s3.download_file("bkt", f"studio/jobs/{jid}/out/short.mp4", str(out))
    assert worker.pic_size(out) == (1080, 1920) and 5 < worker.media_seconds(out) <= 30.05
    assert "Short could not" not in (st.get("message") or "")
    if style == "docu":
        worker.make_ai_music = real
        assert len(tries) == 2 and tries[0][0] != tries[1][0] and "music.mp3" in names and not st.get("music_note")
        assert jobs.get(f"studio/jobs/{jid}/out/music.json")["ai"]["idea"] == "slow"
    # an edit that changes nothing reuses every piece (also the cards and the own intro)
    assert [worker.scene_print({"card": "own", "own": "k", "seconds": 2}, job)] == [worker.scene_print({"card": "own", "own": "k", "seconds": 2}, job)]


def test_the_film_opens_for_helpers_and_cleans_up(env, monkeypatch):
    """👥 Dec 25: a whole video through the machine loop: it says what it does, opens its parts for other machines, leaves nothing behind."""
    worker, s3, tmp = env
    seen = []
    old = worker.run_ltx

    def ltx(clips, work):
        seen.append((worker.NOW["film"] is not None, sorted(o["Key"] for o in s3.list_objects_v2(Bucket="bkt", Prefix="studio/parts_open/").get("Contents", [])),
                     json.loads(s3.get_object(Bucket="bkt", Key=f"studio/worker/on/{worker.WORKER_ID}.json")["Body"].read())["job"]))
        return old(clips, work)
    monkeypatch.setattr(worker, "run_ltx", ltx)
    monkeypatch.setattr(worker, "IDLE_MINUTES", 0.0)
    monkeypatch.setattr(worker, "safety_off", lambda m: None)
    monkeypatch.setattr(worker, "fresh_helpers", lambda j: None)
    monkeypatch.setattr(worker.time, "sleep", lambda s: None)
    real = worker.Path
    monkeypatch.setattr(worker, "Path", lambda *a: real(tmp / "root") if a == ("/data/studio",) else real(*a))
    add_job(s3, "1225-200000-aaaaaa", {"kind": "video", "style": "docu", "voice": "hana", "title": "ውግእ ጋላባት", "lang": "ti", "subtitles": True, "upright_copy": True,
                                       "logo": "studio/uploads/logo.png", "scenes": [
        {"text": "ሓደ።", "image": "studio/uploads/p.jpg", "motion": True, "prompt": "x", "seconds": 5},
        {"text": "ክልተ።", "image": "studio/uploads/p.jpg", "motion": False, "gfx": {"type": "ring", "percent": 40, "label": "a", "spot": "corner"}, "people": False, "seconds": 5}]})
    worker.main("bkt", "studio/")
    st = json.loads(s3.get_object(Bucket="bkt", Key="studio/jobs/1225-200000-aaaaaa/status.json")["Body"].read())
    assert st["status"] == "done", st
    names = [k.rsplit("/", 1)[-1] for k in st["outputs"]]
    assert "video_tiktok_facebook.mp4" in names and any(n.startswith("thumb_4") for n in names)
    assert seen[0] == (True, ["studio/parts_open/1225-200000-aaaaaa"], "1225-200000-aaaaaa")
    for left in ("parts_open/", "parts/", "worker/on/"):
        assert not s3.list_objects_v2(Bucket="bkt", Prefix="studio/" + left).get("Contents"), left


def voice_parts():
    """The pure functions of voice_job.py (the voice programs themselves only run on the GPU machine)."""
    import re
    import numpy as np
    src = open(os.path.join(os.path.dirname(__file__), "voice_job.py"), encoding="utf-8").read()
    ns = {"re": re, "np": np, "S3GEN_SR": 24000, "polish": lambda w: w, "log": print}
    for a, b in (("def right_pct", "def mp3"), ("def ends_right", "ONES ="), ("QUOTES =", "import sys")):
        i = src.index(a)
        exec(src[i:src.index(b, i)], ns)
    return ns


def test_voice_breath_at_the_word_mark():
    """🌬️ Dec 26 (Fik's film, 9:44): ፡ used like a comma gives a breath; ፡ between all words (old style) and real commas stay as they were."""
    v = voice_parts()
    line = "ዓን ማስር ዝተባህለ ናይ ግብጺ መርበብ ከም ዝገለጾ፡ መጥቃዕትታት እንተ ተደጋጊሙ፡ ሱዳንን ኢትዮጵያን ብቐጥታ ክዋግኣ ይኽእላ።"
    parts = v["short_breaths"](v["breaths"](line), False)
    assert len(parts) == 2 and all(len(p) <= 65 for p in parts) and "፡" not in " ".join(parts)
    assert "".join(" ".join(parts).split()) == "".join(line.replace("፡", "፣").split())  # no word lost
    old = "ሰላም ፡ ለኪ ፡ ኦ ፡ ማርያም ፡ ድንግል"
    assert v["breaths"](old) == old
    assert v["short_breaths"]("ሓደ ክልተ ሰለስተ፣ ሓደ ክልተ ሰለስተ፣ ሓደ ክልተ ሰለስተ።", True) == v["clauses"]("ሓደ ክልተ ሰለስተ፣ ሓደ ክልተ ሰለስተ፣ ሓደ ክልተ ሰለስተ።")


def test_new_stops_and_their_snapshot():
    """🌬️ Dec 30: documentary and story breathe more often, cut only at commas and joining words; the snapshot and voices read before stay usable."""
    import worker
    v = voice_parts()
    s = "ሰራዊት ሱዳን ኣብ ጋላባት ይዋጋእ ኣሎ ምኽንያቱ እታ ከተማ ኣብ ዶብ እያ ዘላ።"
    parts = v["short_breaths"](s, False, 27)
    assert len(parts) == 2 and parts[1].startswith("ምኽንያቱ") and parts[0].endswith("፣")
    assert v["short_breaths"](s, False) == [s]  # the old way
    whole = "ኣር ኤስ ኤፍ ካብ ዳማዚን ኣርብዓ ኪሎ ሜተር ጥራይ ኣብ ዝርሓቐት ዓዲ ኣጥቂዖም።"
    assert v["short_breaths"](whole, False, 27) == [whole]  # no safe place = never a stop inside a name or a number
    assert len(v["short_breaths"]("The army is waiting in the city because the road is closed today.", True, 27, "en")) == 2
    keep = worker.pauses_switch
    try:
        for style in ("docu", "movie"):
            worker.pauses_switch = lambda: "old"
            old = worker.style_tune(style)
            assert old == worker.STYLE_TUNE[style]
            worker.pauses_switch = lambda: "new"
            new = worker.style_tune(style)
            assert new["run"] and new["comma"] > old["comma"]
            job = {"voice": "m1", "style": style, "speed": 1}
            a, b = (worker.voice_items(job, [{"text": "x", "voice": "m1", "out": "o", "tune": worker.with_speed(t, job)}])[0] for t in (new, old))
            assert worker.other_pauses(a) == b and worker.other_pauses(b) == a
        assert worker.style_tune(None)["run"] == 40 and worker.style_tune(None)["speed"] == worker.STYLE_TUNE["news"]["speed"]  # Voice only
        assert worker.style_tune("news") == worker.STYLE_TUNE["news"] and worker.other_pauses({"tune": worker.style_tune("news")}) is None
    finally:
        worker.pauses_switch = keep


def test_voice_sudden_stop_is_read_again():
    """✂️ A reading that is cut off (sound or last letter) is made again; a word that ends hard by nature is fine; nothing loops for ever."""
    import numpy as np
    v = voice_parts()
    sr = 24000
    def sound(fade, quiet=0.2, secs=2.0):
        x = 0.3 * np.sin(2 * np.pi * 200 * np.arange(int(secs * sr)) / sr)
        k = int(fade * sr)
        if k:
            x[-k:] *= np.linspace(1, 0, k) ** 2
        return np.concatenate([x, np.zeros(int(quiet * sr))]).astype(np.float32)
    cut, good = sound(0), sound(0.15)
    assert v["stop_ms"](cut) < 26 <= v["stop_ms"](good) and v["stop_ms"](sound(0, 0)) < 26
    assert v["cut_off"](cut, "ክዋግኣ ይኽእላ") and not v["cut_off"](good, "ክዋግኣ ይኽእላ") and not v["cut_off"](cut, "ኣብ ቤት")
    assert v["last_letter"]("ይኽእላ", "ይኽእሉ") and not v["last_letter"]("ይኽእላ", "ይኽእ")
    text = "ሱዳንን ኢትዮጵያን ብቐጥታ ክዋግኣ ይኽእላ።"
    made = []
    def run(readings, hear=lambda k: text[:-1], check=True):
        made.clear()
        def speak(*a):
            made.append(1)
            return readings[min(len(made), len(readings)) - 1]
        v.update(speak=speak, heard=lambda w: hear(len(made)))
        return v["say"](text, None, None, .5, .7, check)
    assert v["stop_ms"](run([cut, good])[0]) >= 26 and len(made) == 2
    assert run([good], hear=lambda k: text[:-2] if k == 1 else text[:-1])[2] == 100 and len(made) == 2  # last letter missing the first time
    w, _, pct, _ = run([cut])  # always cut: 3 readings, then a soft ending
    assert len(made) == 3 and pct == 100 and np.abs(w).max() > 0.25
    run([good])
    assert len(made) == 1
    assert run([cut, good], check=False)[2] is None and len(made) == 2  # Amharic, Somali… too
    run([cut], check=False)
    assert len(made) == 3
    # 🌍 Dec 27: an English line in 1.0 s, an Amharic one in 1.2 s = words are missing; there is no listening AI, so the time tells
    en, am = "Welcome to HehuLab. Today we tell you a beautiful story.", "እንኳን ወደ ሀሁላብ በደህና መጡ። ዛሬ አንድ ቆንጆ ታሪክ እንነግራችኋለን።"
    clean = lambda t: "".join(c for c in t if c not in "።፡፣?!.,\"“”")
    for t, lang, ok, short in ((en, "en", (3.0, 3.7), 1.0), (am, "am", (3.5, 4.3), 1.2), ("Karibu HehuLab. Leo tunawaletea hadithi nzuri.", "sw", (3.2, 4.2), 1.2),
                               ("Ku soo dhowow HehuLab. Maanta waxaan idiin sheegaynaa sheeko qurux badan.", "so", (4.2, 5.7), 2.0)):
        assert v["lost_words"](sound(.15, 0, short), clean(t), lang) and not any(v["lost_words"](sound(.15, 0, x), clean(t), lang) for x in ok), lang
    assert not v["lost_words"](sound(.15, 0, .3), "Yes", "en")
    def run2(readings):
        made.clear()
        v["speak"] = lambda *a: (made.append(1), readings[min(len(made), len(readings)) - 1])[1]
        return len(v["say"](en, None, None, .5, .7, False, "en")[0]) / sr
    tiny, full = sound(.15, 0, 1.0), sound(.15, 0, 3.3)
    assert run2([tiny, full]) > 3 and len(made) == 2  # read again, the full one is kept
    assert run2([full]) > 3 and len(made) == 1
    assert run2([tiny] * 4 + [sound(.15, 0, 1.6)]) > 3 and len(made) == 6  # still missing after 4 tries: two halves


def test_big_word_bars_and_no_zero(env):
    """🔤📊 Dec 26: "hundreds" comes as the word, bars come big in the middle or small at the side, a number nobody knows is never a 0."""
    worker, s3, tmp = env
    look = {"_main": "#FF3B3B", "_lang": "ti", "side": "auto"}
    ev = lambda g, middle=True: worker.gfx_motion.events(worker, g, "ኣማኢት በረራታት", 9, look, middle)[0]
    word = "\n".join(ev({"type": "count", "from": 0, "to": 0, "word": "ኣማኢት", "label": "በረራታት"}))
    assert "ኣማኢት" in word and "በረራታት" in word and "}0" not in word
    assert ev({"type": "count", "from": 0, "to": 0, "label": "x"}) == []
    assert "}250" in "\n".join(ev({"type": "count", "from": 0, "to": 250, "label": "x"}))
    bars = {"type": "bar", "title": "ነፈርቲ", "bars": [{"label": "ሱዳን", "value": 40}, {"label": "ግብጺ", "value": 0}]}
    out = "\n".join(ev(bars))
    assert "ሱዳን" in out and "}40" in out and ev({**bars, "bars": [{"label": "a", "value": 0}]}) == []
    seg = tmp / "s.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=gray:s=1920x1080:r=30:d=5", "-f", "lavfi", "-i", "sine=duration=5", "-shortest", *worker.ENC, str(seg)], check=True)
    for spot, big in (("middle", True), ("corner", False)):
        o = tmp / f"{spot}.mp4"
        worker.add_gfx(seg, {**bars, "spot": spot}, "x", 5, {**look, "side": "left"}, o, None)
        assert ("m 0 0 l 1920 0" in open(f"{o}.ass", encoding="utf-8").read()) == big  # the soft dark layer only behind the big ones


def test_strange_picture_format_is_made_normal(env):
    worker, s3, tmp = env
    import cv2
    ok, bad = tmp / "p.jpg", tmp / "odd.png"
    assert worker.usable_picture(ok) == ok
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(ok), "-frames:v", "1", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-f", "mp4", str(bad)], check=True)
    assert cv2.imread(str(bad)) is None
    assert cv2.imread(str(worker.usable_picture(bad))) is not None
    (tmp / "broken.png").write_bytes(b"nothing")
    assert worker.usable_picture(tmp / "broken.png") == tmp / "broken.png"


# ---------- 🎧 Dec 26: the listening lesson (voice_learn.py) ----------
def test_voice_learn_helpers():
    import numpy as np
    import voice_learn as vl
    rng = np.random.default_rng(1)
    sil = list(rng.normal(0.25, 0.03, 200)) + list(rng.normal(0.8, 0.08, 80)) + [0.05, 9]
    a, b = vl.two_kinds(sil)
    assert 0.2 < a < 0.3 and 0.7 < b < 0.9 and vl.two_kinds([0.3] * 5) is None and vl.two_kinds([0.3] * 50) is None
    pct = voice_parts()["right_pct"]
    assert vl.word_score("ደቂሱ", "እቲ ቆልዓ ደቂሱ ኣሎ", pct) == 100 and vl.word_score("ደቂሱ", "እቲ ቆልዓ ደኪሱ ኣሎ", pct) == 67 and vl.word_score("ደቂሱ", "", pct) == 0
    rows = [{"best": {"score": 90}, "worst": {"score": s}} for s in (89, 50, 80, 70)]
    assert [r["worst"]["score"] for r in vl.pick_pairs(rows, 2)] == [50, 70]
    rep = vl.letters_report([{"words": [{"word": "ደቂሱ", "voice": 50, "person": 90}, {"word": "ቃል", "voice": 70, "person": None}]}])
    assert rep == {"ቀ": {"voice": 60, "person": 90, "n": 2}}


def test_training_keeps_the_quiet_end():
    """✂️ The old way cut the fading sound off at 30 dB; now the sound fades out and some quiet stays."""
    import librosa
    import numpy as np
    src = open(os.path.join(os.path.dirname(__file__), "train_studio.py"), encoding="utf-8").read()
    ns = {"np": np, "librosa": librosa}
    exec(src[src.index("def keep_end"):src.index("# ---------- 3. speech tokens")], ns)
    sr = 16000
    t = np.arange(sr) / sr
    x = 0.5 * np.sin(2 * np.pi * 200 * t)
    x[-4000:] *= np.exp(-np.linspace(0, 6, 4000))
    full = np.concatenate([np.zeros(sr), x, np.zeros(sr)]).astype(np.float32)
    old, new = librosa.effects.trim(full, top_db=30)[0], ns["keep_end"](full, sr)
    assert len(new) > len(old) + 0.1 * sr and np.abs(new[-800:]).max() < 0.002 and len(new) < 1.6 * sr
    cut = full[:sr * 2 - 3000]  # a recording that itself stops too early
    assert np.abs(ns["keep_end"](cut, sr)[-1600:]).max() == 0


@pytest.mark.parametrize("base", ["", "training/v3/studio/model"])
def test_voicelearn_job(env, monkeypatch, base):
    """The whole lesson with a pretend voice: progress, the hidden answers, the second brain only when the films use another one, no training."""
    worker, s3, tmp = env
    fake = tmp / "fake"
    fake.mkdir()
    (fake / "voice_job.py").write_text(FAKE_VOICE, encoding="utf-8")
    (fake / "voice_learn.py").write_text(open(os.path.join(os.path.dirname(__file__), "voice_learn.py"), encoding="utf-8").read(), encoding="utf-8")
    (fake / "torch.py").write_text("import contextlib\ninference_mode = contextlib.nullcontext\ntensor = lambda x, device=None: x\n")
    monkeypatch.setattr(worker, "HERE", fake)
    monkeypatch.setattr(worker, "setup_tts", lambda: sys.executable)
    monkeypatch.setattr(worker, "BUCKET", "bkt")
    if base:
        s3.put_object(Bucket="bkt", Key="studio/config/base.json", Body=json.dumps({"base": base}).encode())
    told = []
    real = worker.sh

    def run(cmd, **kw):  # (the program runs inside this test, so it sees the pretend cloud)
        if "voice_learn.py" not in str(cmd[1]):
            return real(cmd, **kw)
        import contextlib, io, runpy
        told.append(kw["env"].get("BASE", "first"))
        for m in ("voice_job", "torch"):
            sys.modules.pop(m, None)
        keep, argv, real_torch = sys.path[:], sys.argv, None
        sys.path.insert(0, str(fake)); sys.argv = [str(cmd[1]), str(cmd[2])]
        monkeypatch.setenv("BASE", kw["env"].get("BASE", "training/v2/full/model"))
        try:
            with contextlib.redirect_stdout(io.StringIO()) as o:
                runpy.run_path(str(cmd[1]), run_name="__main__")
        finally:
            sys.path[:], sys.argv = keep, argv
            for m in ("voice_job", "torch"):
                sys.modules.pop(m, None)
        return o.getvalue()
    monkeypatch.setattr(worker, "sh", run)
    tone(tmp / "her.mp3", 70)
    s3.upload_file(str(tmp / "her.mp3"), "bkt", "news_reader/1.mp3")
    s3.upload_file(str(tmp / "her.mp3"), "bkt", "voices/p.mp3")
    job = {"id": "L1", "kind": "voicelearn", "voices": ["hana", "liban"], "keys": ["news_reader/1.mp3"], "lines": ["እቲ ቆልዓ ደቂሱ ኣሎ።"], "reads": 4, "pairs": 20,
           "practice": [{"text": f"እቲ ቆልዓ ደቂሱ ኣሎ {k}", "audio": "voices/p.mp3", "words": ["ደቂሱ"]} for k in range(5)] + [{"text": "x", "audio": "voices/none.mp3", "words": ["ቃል"]}]}
    add_job(s3, "L1", job)
    outs, note = worker.do_voicelearn(worker.Jobs("bkt", "studio/"), "L1", job, tmp)
    st = json.loads(s3.get_object(Bucket="bkt", Key="studio/jobs/L1/status.json")["Body"].read())
    r = st["report"]
    assert told == ([base, "first"] if base else ["first"]) and ("brain" in r["blind"]["hana"]) == bool(base)
    assert {"film", "test"} <= set(r["blind"]["hana"]) and len(r["pairs"]) == 5 and {p["ai"] for p in r["pairs"]} <= {"A", "B"} and r["sentences"] == 5
    assert all(s3.head_object(Bucket="bkt", Key=k) for k in outs) and not any(w in k for k in outs for w in ("film", "test", "best", "worst", "brain"))  # nothing gives the answer away
    saved = s3.get_object(Bucket="bkt", Key="training/v4/practice/L1.jsonl")["Body"].read().decode().splitlines()
    assert len(saved) == 5 and json.loads(saved[0])["best"]["tokens"]
    assert not s3.list_objects_v2(Bucket="bkt", Prefix="training/v3").get("Contents")


FAKE_VOICE = '''
import os, subprocess, types, itertools
import boto3, numpy as np, soundfile as sf
from pathlib import Path
import tempfile
BUCKET, BASE, S3GEN_SR, dev = "bkt", os.environ.get("BASE"), 24000, "cpu"
DATA = Path(tempfile.mkdtemp()); s3 = boto3.client("s3"); n = itertools.count()
log = lambda *a: None
right_pct = lambda a, b: (lambda x, y: round(100 * sum(i == j for i, j in zip(x, y)) / max(1, len(x), len(y))))("".join(a.split()), "".join(b.split()))
snd = lambda: np.concatenate([0.3 * np.sin(np.arange(24000) / 20), np.zeros(6000), 0.3 * np.sin(np.arange(24000) / 20), np.zeros(9000)]).astype(np.float32)
def heard(w): return "እቲ ቆልዓ ደቂሱ ኣሎ" if next(n) % 2 else "እቲ ቆልዓ ደ"
class V:
    def __init__(s, x): s.x = x
    def squeeze(s, *a): return s
    float = cpu = to = squeeze
    def numpy(s): return s.x
    def tolist(s): return [1, 2, 3]
class L:
    def argmax(s, *a): return s
class P:
    def __call__(s, **k): return s
    def to(s, *a): return {}
    def batch_decode(s, *a): return ["እቲ ቆልዓ ደቂሱ"]
proc = P(); asr = lambda **k: types.SimpleNamespace(logits=L())
def mp3(wav, path, speed=1.0):
    sf.write(str(path) + ".wav", wav, S3GEN_SR); subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path) + ".wav", str(path)], check=True)
load_card = lambda name: ("cond", "ref", 0.35, 0.7)
def read_text(text, cond, ref, cfg, temp, tune, lang="ti"): return snd(), float(tune.get("speed", 1)), [90]
breaths = normalize = polish = lambda t: t
text_ids = lambda t, l: [1]
t3 = types.SimpleNamespace(inference=lambda **k: [V(0)]); drop_invalid_tokens = lambda s: s
s3gen = types.SimpleNamespace(inference=lambda **k: [V(snd())])
too_long = too_short = cut_off = lambda *a: False
last_letter = lambda c, h: True
'''


def test_training_pairs_and_a_brain_per_language(env, monkeypatch):
    """📖 Two sentences that follow each other in one reading become one example · 🇪🇷 Tigrinya can have its own brain."""
    import re
    worker, s3, tmp = env
    src = open(os.path.join(os.path.dirname(__file__), "train_studio.py"), encoding="utf-8").read()
    ns = {"re": re}
    exec(src[src.index("def neighbours"):src.index("if job.get(\"join_pause\")")], ns)
    r = lambda a, t, s=4: {"audio": f"n/clips/{a}.wav", "wav": a, "text": t, "sec": s, "speaker": "news_reader"}
    out = ns["neighbours"]([r("a_0001", "ሓደ"), r("a_0002", "ክልተ።"), r("a_0004", "ኣርባዕተ"), r("b_0003", "x"), r("a_0005", "y", 12)], 0.59)
    assert [(o["text"], o["wavs"]) for o in out] == [("ሓደ። ክልተ።", ["a_0001", "a_0002"])]
    s3.put_object(Bucket="bkt", Key="studio/config/base.json", Body=json.dumps({"base": "multi", "by_lang": {"ti": "mine"}}).encode())
    monkeypatch.setattr(worker, "BUCKET", "bkt")
    assert worker.voice_env("ti")["BASE"] == "mine" and worker.voice_env("so")["BASE"] == "multi" and worker.voice_env()["BASE"] == "multi"
    # the training job hands the blind report on
    s3.put_object(Bucket="bkt", Key="training/v4/x/x_hana_1.mp3", Body=b"1")
    monkeypatch.setattr(worker, "machine_minutes", lambda: 0)
    monkeypatch.setattr(worker, "run_train", lambda job, work: ["SAMPLE training/v4/x/x_hana_1.mp3", 'REPORT {"blind": {"hana": {"new": "x_hana_1.mp3"}}}', "RESULT 80 85 10 8"])
    add_job(s3, "T1", {"id": "T1", "kind": "train"})
    outs, note = worker.do_train(worker.Jobs("bkt", "studio/"), "T1", {"kind": "train"}, tmp)
    assert outs == ["studio/jobs/T1/out/x_hana_1.mp3"] and "85%" in note
    assert json.loads(s3.get_object(Bucket="bkt", Key="studio/jobs/T1/status.json")["Body"].read())["report"]["blind"]["hana"]["new"] == "x_hana_1.mp3"


def test_new_women_are_measured_against_strangers():
    import numpy as np
    src = open(os.path.join(os.path.dirname(__file__), "blend_try.py"), encoding="utf-8").read()
    ns = {"np": np}
    exec(src[src.index("def stranger_level"):src.index("# 📏 Dec 23: measure voices")], ns)
    rng = np.random.default_rng(2)
    people = [{"emb": rng.normal(size=(1, 64)) + 1} for _ in range(3)]
    level = ns["stranger_level"]([{"emb": rng.normal(size=(1, 64)) + 1} for _ in range(40)], people)
    assert 40 < level < 80 and ns["stranger_level"]([], people) is None


def test_far_pairs_use_every_stranger_once_and_stay_away():
    import numpy as np
    src = open(os.path.join(os.path.dirname(__file__), "blend_try.py"), encoding="utf-8").read()
    ns = {"np": np}
    exec(src[src.index("def far_pairs"):src.index("# 📏 Dec 23: measure voices")], ns)
    rng = np.random.default_rng(4)
    people = [{"emb": rng.normal(size=(1, 64)) + 1} for _ in range(4)]
    pool = [{"name": k, "emb": rng.normal(size=(1, 64)) + 1} for k in range(50)]
    unit = lambda e: e.reshape(-1) / np.linalg.norm(e)
    near = lambda es: max(float(unit(sum(unit(e) for e in es)) @ unit(p["emb"])) for p in people)
    got = ns["far_pairs"](pool, people, 6)
    names = [p["name"] for g in got for p in g]
    assert len(got) == 6 and len(set(names)) == 12
    assert np.mean([near([p["emb"] for p in g]) for g in got]) < np.mean([near([pool[k]["emb"], pool[k + 1]["emb"]]) for k in range(0, 48, 2)])
    assert len(ns["far_pairs"](pool[:3], people, 6)) == 1 and ns["far_pairs"]([], people, 2) == []


def test_a_free_clip_fills_its_scene(env):
    """🎞️ Dec 27: from the picked second, never black, exactly as long as the voice; a short clip plays slower. Another start = a new piece, another name on it is not."""
    worker, s3, tmp = env
    clip = tmp / "c.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=640x360:r=25:d=3", "-f", "lavfi", "-i", "color=lime:s=640x360:r=25:d=6",
                    "-filter_complex", "[0][1]concat=n=2", "-pix_fmt", "yuv420p", str(clip)], check=True)
    dot = lambda f, t: subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", str(t), "-i", str(f), "-frames:v", "1", "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    out = tmp / "o.mp4"
    worker.segment_from_footage(clip, 4, None, 4.0, out)
    assert abs(worker.media_seconds(out) - 4) < 0.1 and worker.pic_size(out) == (worker.W, worker.H) and dot(out, 0.2)[1] > 180 > 60 > dot(out, 0.2)[0]
    worker.segment_from_footage(clip, 8, None, 12.0, out)  # longer than the clip: the whole clip, slower
    assert abs(worker.media_seconds(out) - 12) < 0.1 and dot(out, 3.6)[0] > 180 and dot(out, 11.8)[1] > 180
    sc = {"text": "x", "image": "p", "footage": {"key": "a", "from": 1, "credit": "A", "play": "u"}}
    p = lambda **k: worker.scene_print({**sc, "footage": {**sc["footage"], **k}}, {})
    assert p() == p(credit="B", play="z") != p(**{"from": 2}) and worker.scene_print({"text": "x"}, {}) == worker.scene_print({"text": "x", "footage": None}, {})


def test_3d_scenes_in_a_film(env, monkeypatch):
    """🛠️ Dec 28: a 3D scene is drawn once and kept for everybody; its words are on the film; a broken one = its still picture and Try again."""
    worker, s3, tmp = env
    import scene3d_job
    made = []

    def film(job, work, sh, log, say, scene=""):
        made.append(job["shot"])
        if job["shot"]["id"] == "border":
            raise RuntimeError("Blender stopped")
        assert job["plain"] and job["frames"] == 192
        out = work / "shot.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=1920x1080:r=24:d=5", "-f", "lavfi", "-i", "color=blue:s=1920x1080:r=24:d=3", "-filter_complex", "concat=n=2", "-pix_fmt", "yuv420p", str(out)], check=True)
        return out, {"drawing_s": 9, "frame_s": 0.1}
    monkeypatch.setattr(scene3d_job, "film", film)
    monkeypatch.setattr("importlib.reload", lambda m: m)
    shot = {"id": "convoy", "size": "army", "flag": "sd", "light": "morning", "force": "wrap"}
    foot = lambda x: {"key": "3d/" + "-".join(x.values()), "from": 0, "seconds": 8, "credit": "3D reconstruction · made with AI", "shot": x}
    job = {"kind": "video", "voice": "hana", "style": "docu", "lang": "ti", "subtitles": False, "scenes": [
        {"text": "ሰላም ኩልኹም።", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 5},
        {"text": "ሰራዊት ቀሪቡ።", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 5, "footage": foot(shot)},
        {"text": "ዶብ።", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 5, "footage": foot({**shot, "id": "border"})}]}
    jobs, seen = worker.Jobs("bkt", "studio/"), []
    old = worker.assemble
    monkeypatch.setattr(worker, "assemble", lambda *a, **k: (seen.append(repr((a, k))), old(*a, **k))[1])
    for jid in ("1228-150000-aaaaaa", "1228-150001-bbbbbb"):
        add_job(s3, jid, job)
        worker.process(jobs, jobs.claim(), tmp / "w")
        st = jobs.get(f"studio/jobs/{jid}/status.json")
        assert st["status"] == "done", st
    assert [x["id"] for x in made] == ["convoy", "border", "border"]  # the convoy was drawn once for both films
    assert s3.head_object(Bucket="bkt", Key="studio/shots3d/convoy-army-sd-morning-wrap-v1.mp4")
    assert worker.SHOT_MARKS["ti"] in seen[0] and "Video: 3D" not in seen[0]  # 🔤 Dec 31: in the film's language
    p = jobs.get(f"studio/jobs/{jid}/segs/index.json")["pieces"]
    assert [bool(x.get("nomo")) for x in p] == [False, False, True]
    f = tmp / "seg.mp4"
    s3.download_file("bkt", p[1]["key"], str(f))
    px = subprocess.run(["ffmpeg", "-loglevel", "error", "-sseof", "-0.4", "-i", str(f), "-frames:v", "1", "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    assert px[2] > 150 > px[0]  # it ends with the end of the 3D film (the gate)


def test_3d_map_and_cameras_names(env, monkeypatch):
    """🗺️🎥 Dec 28: the same map is drawn once; a new camera is a new film; a choice without a camera keeps the name (and the film) it had."""
    worker, s3, tmp = env
    import scene3d_job
    made = []

    def film(job, work, sh, log, say, scene=""):
        made.append(job["shot"])
        out = work / "shot.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=red:s=320x180:r=24:d=8", "-pix_fmt", "yuv420p", str(out)], check=True)
        return out, {"drawing_s": 9, "frame_s": 0.1}
    monkeypatch.setattr(scene3d_job, "film", film)
    monkeypatch.setattr("importlib.reload", lambda m: m)
    jobs, w = worker.Jobs("bkt", "studio/"), tmp / "w"
    w.mkdir(exist_ok=True)
    base = {"id": "convoy", "size": "few", "flag": "none", "light": "noon", "force": "army"}
    place = lambda n: {"id": "map", "lang": "ti", "places": [{"name": n, "lat": 12.6, "lon": 37.47, "role": "road"}]}
    for shot in (base, {**base, "cam": "drone"}, place("ጎንደር"), place("ጎንደር"), place("መተማ"), {**base, "cam": "drone"}):
        worker.shot3d(jobs, "1", shot, w, 0)
    assert len(made) == 4
    for shot in ({"id": "cars", "place": "city", "cam": "drone", "light": "night"}, {"id": "plane", "kind": "airliner", "act": "takeoff", "light": "noon"}):
        worker.shot3d(jobs, "1", shot, w, 0), worker.shot3d(jobs, "1", shot, w, 0)
    assert len(made) == 6 and {"cars-city-drone-night-v1.mp4", "plane-airliner-takeoff-noon-v1.mp4"} <= {x["Key"].split("/")[-1] for x in s3.list_objects_v2(Bucket="bkt", Prefix="studio/shots3d/")["Contents"]}
    names = sorted(x["Key"].split("/")[-1] for x in s3.list_objects_v2(Bucket="bkt", Prefix="studio/shots3d/")["Contents"])
    names = [x for x in names if x[:3] in ("con", "map")]
    assert names[:2] == ["convoy-few-none-noon-army-drone-v1.mp4", "convoy-few-none-noon-army-v1.mp4"] and [n[:4] for n in names[2:]] == ["map-", "map-"]


def test_3d_job_picks_the_scene(tmp_path, monkeypatch):
    import scene3d_job
    seen = []
    monkeypatch.setattr(scene3d_job, "setup", lambda sh, log: "py")
    monkeypatch.setattr(scene3d_job, "way_in", lambda *a: ("CUDA", []))

    def popen(cmd, **k):
        seen.append(os.path.basename(cmd[2]))
        raise RuntimeError("stop")
    monkeypatch.setattr(scene3d_job.subprocess, "Popen", popen)
    for shot in ({"id": "map"}, {"id": "convoy"}, None, {"id": "plane"}):
        with pytest.raises(RuntimeError):
            scene3d_job.film({"shot": shot}, tmp_path, print, print, lambda *a: None)
    assert seen == ["scene3d_map.py", "scene3d_scene.py", "scene3d_scene.py", "scene3d_world.py"] and all((scene3d_job.HERE / x).exists() for x in seen)


def test_short_names_without_dots():
    """🔤 Dec 29: ኣር.ኤስ.ኤፍ (RSF) was read with a stop at every dot."""
    import re
    src = open(os.path.join(os.path.dirname(__file__), "voice_job.py"), encoding="utf-8").read()
    ns = {"re": re}
    exec(src[src.index("ABC_NAMES = "):src.index('QUOTES = "')], ns)
    f = ns["short_names"]
    assert f("ኣር.ኤስ.ኤፍ ኣጥቂዑ።") == "ኣር ኤስ ኤፍ ኣጥቂዑ።"
    assert f("ኣር. ኤስ. ኤፍ. ኣጥቂዑ።") == "ኣር ኤስ ኤፍ ኣጥቂዑ።"
    assert f("ንኣር.ኤስ.ኤፍን") == "ንኣር ኤስ ኤፍን" and f("ብኣር.ኤስ.ኤፍ፡ ኣብ") == "ብኣር ኤስ ኤፍ፡ ኣብ"
    assert f("ተዋጋእቲ ኣር.ኤስ.ኤፍን ሰራዊትን") == "ተዋጋእቲ ኣር ኤስ ኤፍን ሰራዊትን"
    for same in ("ኣር ኤስ ኤፍ ኣጥቂዑ። ሰራዊት መኪቱ።", "ሰራዊት መጺኡ. ኣብ ጋላባት ኣሎ.", "ሓደ፡ ክልተ፡ ሰለስተ", "ዋጋ 1.7 ትሪልዮን"):
        assert f(same) == same


def test_three_new_thumbnails(env, monkeypatch):
    """🖼️ Dec 30 (Fik: "3 of them together so that the customer can choose"): map, question, big; nothing honest to show = that one is left out."""
    import cv2
    import numpy as np
    import promo
    worker, s3, tmp = env
    pic = tmp / "a.jpg"
    cv2.imwrite(str(pic), np.random.default_rng(1).integers(0, 255, (720, 1280, 3), np.uint8))
    said = {"pair": ["Old", "New"], "sign": "vs", "hook": "Keren", "place": {"name": "Keren", "en": "Keren, Eritrea", "iso": "ER"}}
    monkeypatch.setattr(promo, "text_ais", lambda w, *a: [("x", lambda q: json.dumps(said))])
    monkeypatch.setattr(promo, "where_is", lambda w, n: (15.78, 38.45))
    row = lambda i: {"path": pic, "scene": i, "frame": False, "strong": False}
    go = lambda job, scenes, d: [x.name for x in promo.make_thumbs(worker, row, range(len(scenes)), job, scenes, None, d)]
    for n, d in enumerate(("m1", "m2", "m3", "m4")):
        (tmp / d).mkdir()
    job = {"style": "docu", "lang": "en", "title": "The market of Keren"}
    assert go(job, [{"text": "a"}, {"text": "b"}], tmp / "m1") == ["thumb_1_map.jpg", "thumb_2_question.jpg", "thumb_3_big.jpg"] + [f"thumb_{k}.jpg" for k in range(4, 8)]
    said["place"]["iso"] = "FR"  # the position does not lie in the country the AI named: no map
    said["pair"] = None
    assert go(job, [{"text": "a"}], tmp / "m2") == ["thumb_1_big.jpg"] + [f"thumb_{k}.jpg" for k in range(2, 6)]
    assert promo.thumb_plan(worker, "Gallabat: gateway or trap?", job, [])["pair"] == ["gateway", "trap", "?"]
    monkeypatch.setattr(promo, "text_ais", lambda w, *a: [])  # the AI is down: the film's own map still gives the place, a border town counts
    shot = {"footage": {"shot": {"id": "map", "force": "wrap", "places": [{"name": "Gondar", "lat": 12.6, "lon": 37.47, "role": "road"}, {"name": "Gallabat", "lat": 12.97, "lon": 36.15, "role": "attack"}]}}, "text": "x"}
    assert promo.thumb_plan(worker, "T", job, [shot])["place"]["name"] == "Gallabat"
    assert promo.near_land("SD", 12.97, 36.15) and not promo.near_land("KE", 12.97, 36.15)
    assert go(job, [shot], tmp / "m3")[0] == "thumb_1_map.jpg"
    assert "thumb_1_map.jpg" not in go({**job, "style": "anim"}, [shot], tmp / "m4")


def test_an_edit_makes_only_the_touched_part(env, monkeypatch):
    """✏️ Dec 30 (Fik: "it is already made before"): new words = a new voice, the SAME AI clip; a new graphic = the same voice and clip."""
    worker, s3, tmp = env
    voices, clips = [], []
    rv, rl = worker.run_voice, worker.run_ltx
    monkeypatch.setattr(worker, "run_voice", lambda items, work, *a, **k: voices.extend(i["text"] for i in items) or rv(items, work, *a, **k))
    monkeypatch.setattr(worker, "run_ltx", lambda c, work, *a, **k: clips.append(len(c)) or rl(c, work, *a, **k))
    monkeypatch.setattr(worker, "clip_motion", lambda f: 99)
    one = {"text": "ሓደ።", "image": "studio/uploads/p.jpg", "motion": True, "prompt": "x", "seconds": 2}
    two = {"text": "ክልተ።", "image": "studio/uploads/p.jpg", "motion": False, "prompt": "", "seconds": 2}
    base = {"kind": "video", "style": "movie", "voice": "hana", "title": "T", "lang": "ti", "scenes": [one, two]}
    jobs = worker.Jobs("bkt", "studio/")

    def go(jid, job):
        voices.clear(), clips.clear()
        add_job(s3, jid, job)
        worker.process(jobs, jobs.claim(), tmp / jid)
        assert jobs.get(f"studio/jobs/{jid}/status.json")["status"] == "done"
        return jobs.get(f"studio/jobs/{jid}/segs/index.json")["pieces"]
    p = go("1230-100000-aaaaaa", base)
    assert clips == [1] and "/parts/clip_" in p[0]["parts"]["clip"] and "voice" in p[1]["parts"] and "clip" not in p[1]["parts"]
    p2 = go("1230-110000-bbbbbb", {**base, "base": "1230-100000-aaaaaa", "scenes": [{**one, "text": "ሓድሽ ቃል።"}, two]})
    assert voices == ["ሓድሽ ቃል።"] and clips == [] and p2[0]["parts"]["clip"] == p[0]["parts"]["clip"]
    p3 = go("1230-120000-cccccc", {**base, "base": "1230-110000-bbbbbb", "scenes": [{**one, "text": "ሓድሽ ቃል።", "date": "ከረን · 1941"}, two]})
    assert voices == [] and clips == [] and p3[0]["parts"] == p2[0]["parts"]
    go("1230-130000-dddddd", {**base, "base": "1230-120000-cccccc", "scenes": [{**one, "text": "ሓድሽ ቃል።", "prompt": "y"}, two]})
    assert voices == [] and clips == [1]  # another movement: a new clip, the same voice


def test_the_whole_3d_film_on_a_short_scene(env, monkeypatch):
    """🗺️ Dec 30 (Fik: "from the sky all the way down… if it's cut like yesterday?"): "whole" = the scene is as long as the 14 s film, from its first second."""
    worker, s3, tmp = env
    film = tmp / "map.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=640x360:rate=24:duration=14", str(film)], check=True)
    monkeypatch.setattr(worker, "shot3d", lambda *a: film)
    starts = []
    real = worker.segment_from_footage
    monkeypatch.setattr(worker, "segment_from_footage", lambda src, start, n, sec, out, *near: starts.append((round(start, 1), round(sec, 1))) or real(src, start, n, sec, out, *near))
    shot = {"key": "3d/map-x", "from": 0, "seconds": 14.0, "credit": "3D", "shot": {"id": "map", "places": []}}
    sc = {"text": "ጋላባት።", "image": "studio/uploads/p.jpg", "motion": False, "prompt": "", "seconds": 5}
    add_job(s3, "1230-200000-aaaaaa", {"kind": "video", "style": "docu", "voice": "hana", "title": "T", "lang": "ti", "scenes": [{**sc, "seconds": 14, "footage": {**shot, "whole": True}}, {**sc, "seconds": 3, "footage": shot}]})
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    whole, cut = sorted(starts, key=lambda x: -x[1])
    assert whole[0] == 0.0 and whole[1] >= 14 and cut[0] > 9


def test_battle_sounds_and_the_clock(env, monkeypatch):
    """🔥🔊🕔 Dec 30 (Fik: "gunfire… clock… I need all"): a short scene still shows the explosion, the sounds play under the voice, the clock stands on the film."""
    import battle_sound
    worker, s3, tmp = env
    for act in ("fire", "burn", "strike", "retreat", "falls", "broken"):
        x = battle_sound.bed({"id": "battle", "act": act})
        assert len(x) == 8 * battle_sound.SR and 0.05 < abs(x).max() <= 1
    assert battle_sound.make({"id": "bridge", "act": "whole"}, tmp / "no.wav") is None and battle_sound.HIT == worker.SHOT_HIT
    film = tmp / "fight.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:size=640x360:rate=24:duration=8", str(film)], check=True)
    monkeypatch.setattr(worker, "shot3d", lambda *a: film)
    starts, sounds, clocks = [], [], []
    real, loud, clock = worker.segment_from_footage, worker.battle_sound_on, worker.add_clock
    monkeypatch.setattr(worker, "segment_from_footage", lambda src, start, n, sec, out, *near: starts.append(round(start, 1)) or real(src, start, n, sec, out, *near))
    monkeypatch.setattr(worker, "battle_sound_on", lambda seg, shot, *a: (lambda r: sounds.append((shot["act"], worker.media_seconds(r) > 2.5)) or r)(loud(seg, shot, *a)))
    monkeypatch.setattr(worker, "add_clock", lambda *a: (lambda r: clocks.append(worker.media_seconds(r) > 2.5) or r)(clock(*a)))
    foot = lambda act, **k: {"key": "3d/" + act, "from": 0, "seconds": 8.0, "credit": "3D", "shot": {"id": "battle", "act": act}, **k}
    sc = {"text": "ጋላባት።", "image": "studio/uploads/p.jpg", "motion": False, "prompt": "", "seconds": 3}
    scenes = [{**sc, "footage": foot("strike", sound=True), "clock": {"time": "05:00", "label": "ዓርቢ"}}, {**sc, "footage": foot("burn")}, {**sc, "clock": {"time": "2:00 AM"}, "date": "Keren"}]
    add_job(s3, "1230-210000-aaaaaa", {"kind": "video", "style": "docu", "voice": "hana", "title": "T", "lang": "ti", "scenes": scenes})
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "w")
    assert min(starts) < 3.1 and sounds == [("strike", True)] and clocks == [True, True]
    job = {"voice": "hana"}
    assert worker.scene_print(scenes[0], job) != worker.scene_print({**scenes[0], "clock": {"time": "06:00"}}, job)
    assert worker.scene_print(sc, job) == worker.scene_print({**sc, "clock": None}, job)


def test_one_3d_film_on_three_scenes(env, monkeypatch):
    """🎞️🔤 Dec 31: drawn once, three different moments, the mark in the film's language; a film without helpers works the same."""
    worker, s3, tmp = env
    import scene3d_job
    made, seen = [], []

    def film(job, work, sh, log, say, scene=""):
        made.append(job["shot"])
        out = work / "shot.mp4"  # red 0-4 s, green 4-10 s, blue 10-14 s
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *sum((["-f", "lavfi", "-i", f"color={c}:s=640x360:r=24:d={d}"] for c, d in (("red", 4), ("lime", 6), ("blue", 4))), []), "-filter_complex", "concat=n=3", "-pix_fmt", "yuv420p", str(out)], check=True)
        return out, {"drawing_s": 9, "frame_s": 0.1}
    monkeypatch.setattr(scene3d_job, "film", film)
    monkeypatch.setattr("importlib.reload", lambda m: m)
    old = worker.assemble
    monkeypatch.setattr(worker, "assemble", lambda *a, **k: (seen.append(k["credits"]), old(*a, **k))[1])
    shot = {"id": "map", "lang": "ti", "places": [{"name": "ጋላባት", "lat": 12.97, "lon": 36.15, "role": "name"}]}
    foot = lambda **k: {"key": "3d/map-x", "from": 0, "seconds": 14, "credit": "3D reconstruction · made with AI", "shot": shot, **k}
    job = {"kind": "video", "voice": "hana", "style": "docu", "lang": "ti", "subtitles": False, "scenes": [
        {"text": t, "image": "studio/uploads/p.jpg", "motion": False, "seconds": 3, "footage": f} for t, f in (("ሰላም።", foot(part="start")), ("ዶብ።", foot(part="mid")), ("ከተማ።", foot()), ("ሰላም ዶብ።", foot(part="close")))]}
    jobs, jid = worker.Jobs("bkt", "studio/"), "1231-150000-cccccc"
    add_job(s3, jid, job)
    worker.process(jobs, jobs.claim(), tmp / "w")
    st = jobs.get(f"studio/jobs/{jid}/status.json")
    assert st["status"] == "done", st
    assert len(made) == 1 and {w for _, _, w in seen[0]} == {worker.SHOT_MARKS["ti"]}
    p, colors = jobs.get(f"studio/jobs/{jid}/segs/index.json")["pieces"], []
    assert len({x["fp"] for x in p}) == 4 and not any(x.get("nomo") for x in p)
    for x in p:
        f = tmp / "seg.mp4"
        s3.download_file("bkt", x["key"], str(f))
        px = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "0.3", "-i", str(f), "-frames:v", "1", "-vf", "scale=1:1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
        colors.append("rgb"[max(range(3), key=lambda k: px[k])])
    assert colors == ["r", "g", "b", "g"], colors


def test_3d_is_shared_from_the_start_and_the_short_comes_first(env, monkeypatch):
    """🛠️📣 Dec 31 (Fik: "run the 3D on a different GPU while the AI motion video runs" + "the thumbnail and the short video first"): one whole film with a
    helping machine. The 3D begins before the AI clips are done, no 3D film is drawn twice, the Short is there before the film."""
    import threading
    import time
    worker, s3, tmp = env
    import promo
    import scene3d_job
    log, lock = [], threading.Lock()

    def note(*x):
        with lock:
            log.append((*x, threading.current_thread().name))

    def film3d(job, work, sh, log_, say, scene=""):
        note("3d", job["shot"]["cam"])
        time.sleep(1.0)
        out = work / "shot.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc2=s=1920x1080:r=24:d=8", "-pix_fmt", "yuv420p", str(out)], check=True)
        return out, {"drawing_s": 9, "frame_s": 0.1}
    monkeypatch.setattr(scene3d_job, "film", film3d)
    monkeypatch.setattr("importlib.reload", lambda m: m)
    monkeypatch.setattr(worker, "fresh_helpers", lambda j: None)
    monkeypatch.setattr(worker, "clip_motion", lambda p: 9)
    monkeypatch.setattr(promo, "ask_ai", lambda w, lines, job: [0, 1])
    old = worker.run_ltx

    def ltx(clips, work, on_done=None):
        time.sleep(3)
        out = old(clips, work)
        for c in clips:
            on_done and on_done(f"CLIP_DONE {c['out']}")
        note("clips ready")
        return out
    monkeypatch.setattr(worker, "run_ltx", ltx)
    shorts = []
    real_short = promo.make_short

    def short(w, scenes, dur, *a, **k):
        shorts.append((k.get("soon", False), {i: isinstance(c, tuple) for i, c in a[3].items()}, k["said"]))
        note("short", bool(k.get("soon")))
        return real_short(w, scenes, dur, *a, **k)
    monkeypatch.setattr(promo, "make_short", short)
    real_assemble = worker.assemble

    def assemble(*a, **k):
        for _ in range(100):  # (a real film takes long here: the first Short is ready before it)
            if (jobs.get(f"studio/jobs/{jid}/status.json").get("early") or {}).get("short"):
                break
            time.sleep(0.3)
        note("film")
        return real_assemble(*a, **k)
    monkeypatch.setattr(worker, "assemble", assemble)
    foot = lambda cam: {"key": "3d/x", "from": 0, "seconds": 8, "credit": "3D reconstruction · made with AI", "shot": {"id": "convoy", "size": "few", "flag": "sd", "light": "morning", "force": "wrap", "cam": cam}}
    pic = "studio/uploads/p.jpg"
    text = lambda n: f"እዚ ታሪኽ ቁጽሪ {n} እዩ።"
    scenes = [{"text": text(i), "image": pic, "motion": i == 5, "prompt": "x", "seconds": 20, **({"footage": foot(["drone", "side", "gunner"][i - 6])} if i > 5 else {})} for i in range(9)]
    jid, jobs = "1231-200000-aaaaaa", worker.Jobs("bkt", "studio/")
    add_job(s3, jid, {"kind": "video", "style": "docu", "voice": "hana", "title": "ኣል ፋሽቃ", "lang": "ti", "subtitles": False, "scenes": scenes})
    assert jobs.claim() == jid
    main, helper = (worker.share.Machines(s3, "bkt", "studio/", n) for n in (worker.WORKER_ID, "helper"))
    main.say(job=jid)
    helper.say()
    stop = threading.Event()

    def helping():
        while not stop.is_set():
            worker.help_film(helper, tmp / "h")
            time.sleep(0.05)
    t = threading.Thread(target=helping, name="H")
    monkeypatch.setitem(worker.NOW, "machines", main)
    t.start()
    try:
        worker.process(jobs, jid, tmp / "w")
    finally:
        stop.set()
        t.join()
    st = jobs.get(f"studio/jobs/{jid}/status.json")
    assert st["status"] == "done", st
    what = [x[0] for x in log]
    assert sorted(x[1] for x in log if x[0] == "3d") == ["drone", "gunner", "side"]  # each once
    assert log[0][0] == "3d" and log[0][-1] == "H" and what.index("clips ready") > 1 and st["helper_seconds"] >= 0 and st["helpers"] == 1
    assert what.index("short") < what.index("film")
    assert [s[0] for s in shorts] == [True, False] and shorts[0][2] == shorts[1][2]  # the same Short: first "Coming soon", then "Watch the full video"
    assert any(shorts[0][1].values()) and any(shorts[1][1].values()) and False in shorts[0][1].values()  # a 3D scene and an AI video are in it
    assert st["early"]["short"].endswith("/early/short.mp4") and len(st["early"]["thumbs"]) >= 4
    assert any(k.endswith("/out/short.mp4") for k in st["outputs"]) and not s3.list_objects_v2(Bucket="bkt", Prefix="studio/parts").get("Contents")
    s3.download_file("bkt", st["early"]["short"], str(tmp / "early.mp4"))
    assert 5 < worker.media_seconds(tmp / "early.mp4") <= 40


def test_the_short_takes_a_3d_scene_and_an_ai_video():
    import promo
    sc = [{"text": "Aaaaa bbbbb ccccc ddddd."} for _ in range(8)]
    sc[5]["motion"], sc[6]["footage"], sc[7]["footage"] = True, {"shot": {"id": "map"}}, {"shot": {"id": "battle"}}
    lines = [{"scene": i, "text": x["text"], "a": 0, "b": 5.0} for i, x in enumerate(sc)]
    got = [l["scene"] for l in promo.with_moving(sc, lines[:4], lines)]
    assert got[0] == 0 and 7 in got and 5 in got and sum(5.22 for _ in got) <= promo.SPEECH + 0.01  # the battle before the map; the first sentence stays
    assert promo.with_moving(sc[:3], lines[:3], lines[:3]) == lines[:3]
