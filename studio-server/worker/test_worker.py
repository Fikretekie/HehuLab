"""Local test of the worker with fake AWS (moto) and fake AI programs (a tone for the voice, a test pattern for
the AI clip). It checks the real ffmpeg steps: scenes, held last frame, zoom on pictures, subtitles, logo.
Run:  python3 -m pytest -q studio-server/worker"""
import json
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
    assert (v["width"], v["height"]) == (1280, 720)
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
    assert st["status"] == "failed" and "credits are not used" in st["message"]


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
    px = subprocess.run(["ffmpeg", "-v", "error", "-ss", "5.5", "-i", str(out), "-frames:v", "1", "-vf", "crop=2:2:26:340,scale=1:1",
                         "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"], capture_output=True).stdout
    assert len(px) == 3 and min(px) > 200, px  # white-ish = the frame of the presenter box


def test_background_music(env):
    worker, s3, tmp = env
    song = tmp / "song.mp3"  # a 3-second "song": it must loop to fill the whole video, then fade out
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=220:duration=3",
                    "-ac", "2", str(song)], check=True)
    s3.upload_file(str(song), "bkt", "studio/music/tracks/song.mp3")
    job = {"kind": "video", "voice": "studio_same", "style": "ad", "subtitles": False,
           "music": {"id": "m1", "key": "studio/music/tracks/song.mp3", "title": "Song", "volume": "low"},
           "scenes": [{"text": "ሰላም", "prompt": "", "image": "studio/uploads/p.jpg", "motion": False, "seconds": 4},
                      {"text": "መሶብ ስቶር", "prompt": "", "image": None, "motion": False, "seconds": 4}]}
    add_job(s3, "1209-090000-cccccc", job)
    jobs = worker.Jobs("bkt", "studio/")
    worker.process(jobs, jobs.claim(), tmp / "work")
    st = jobs.get("studio/jobs/1209-090000-cccccc/status.json")
    assert st["status"] == "done", st
    out = tmp / "music.mp4"
    s3.download_file("bkt", "studio/jobs/1209-090000-cccccc/out/video.mp4", str(out))
    assert 7.7 < worker.media_seconds(out) < 8.4  # same length as without music
    # the music is heard where nobody speaks (scene 2 ends at 8 s; the voice lasts 2.5 s of each scene)
    vol = subprocess.run(["ffmpeg", "-ss", "6.5", "-t", "0.8", "-i", str(out), "-af", "volumedetect", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    mean = float(vol.split("mean_volume:")[1].split("dB")[0])
    assert -45 < mean < -10, mean
