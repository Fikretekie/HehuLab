"""Local tests for the Studio API with fake AWS (moto). Run:  python3 -m pytest -q studio-server/api"""
import importlib
import json
import os
import sys

import boto3
import pytest
from moto import mock_aws

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)


@pytest.fixture()
def api(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "x")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "x")
    monkeypatch.setenv("STUDIO_KEY", "beta-123")
    monkeypatch.setenv("MAX_JOBS_PER_DAY", "3")
    with mock_aws():
        boto3.client("s3").create_bucket(Bucket="hehulab-voices-data")
        boto3.client("iam").create_instance_profile(InstanceProfileName="hehu-gpu-profile")
        ec2 = boto3.client("ec2")
        img = ec2.register_image(Name="Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04) 20261201",
                                 RootDeviceName="/dev/sda1")
        import studio_api
        importlib.reload(studio_api)
        # moto registers images under the test account; the API looks for owner "amazon"
        monkeypatch.setattr(studio_api, "latest_ami", lambda: img["ImageId"])
        yield studio_api


def call(api, method, path, body=None, key="beta-123"):
    ev = {"rawPath": path, "requestContext": {"http": {"method": method}}, "headers": {"x-studio-key": key} if key else {},
          "body": json.dumps(body) if body is not None else None}
    r = api.handler(ev)
    return r["statusCode"], json.loads(r["body"])


def test_health_and_prices(api):
    assert call(api, "GET", "/studio/health", key=None) == (200, {"ok": True})
    code, b = call(api, "GET", "/studio/prices", key=None)
    assert code == 200 and b["minimum_usd"] == 5.0 and b["prices"]["ad"]["per_min"] == 4.0


def test_key_needed(api):
    code, b = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም"}, key="wrong")
    assert code == 401


def test_quote_minimum_and_fast(api):
    code, q = call(api, "POST", "/studio/quote", {"kind": "voice", "text": "ሰላም ከመይ ኣለኹም።"}, key=None)
    assert code == 200 and q["price_usd"] == 5.0 and q["minimum_applied"]
    scenes = [{"text": "ሓደ ግዜ", "prompt": "a camel walking", "seconds": 30}] * 20  # 10 minutes
    _, q1 = call(api, "POST", "/studio/quote", {"kind": "video", "style": "movie", "scenes": scenes}, key=None)
    assert q1["price_usd"] == 50.0 and q1["ai_clips"] == 60
    _, q2 = call(api, "POST", "/studio/quote", {"kind": "video", "style": "movie", "scenes": scenes, "delivery": "fast"}, key=None)
    assert q2["price_usd"] == 57.5 and q2["ready_in_minutes"] < q1["ready_in_minutes"]


def test_voice_job_flow_starts_one_worker(api):
    code, b = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም። እዚ ፈተነ እዩ።", "voice": "studio_same"})
    assert code == 200 and b["status"] == "queued" and b["worker"] == "started"
    s3 = boto3.client("s3")
    assert s3.list_objects_v2(Bucket="hehulab-voices-data", Prefix="studio/queue/")["KeyCount"] == 1
    # a second job does not start a second machine
    code, b2 = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሓደ ክልተ"})
    assert b2["worker"] == "running"
    insts = boto3.client("ec2").describe_instances()["Reservations"]
    assert len(insts) == 1
    tags = insts[0]["Instances"][0]["Tags"]
    assert {"Key": "Name", "Value": "hehu-studio-worker"} in tags
    # status
    code, st = call(api, "GET", f"/studio/jobs/{b['id']}")
    assert code == 200 and st["status"] == "queued" and st["downloads"] == []


def test_done_job_gives_download_link(api):
    _, b = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም"})
    s3 = boto3.client("s3")
    key = f"studio/jobs/{b['id']}/out/voice.mp3"
    s3.put_object(Bucket="hehulab-voices-data", Key=key, Body=b"mp3")
    s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/status.json",
                  Body=json.dumps({"id": b["id"], "status": "done", "progress": 100, "outputs": [key]}).encode())
    _, st = call(api, "GET", f"/studio/jobs/{b['id']}")
    assert st["status"] == "done" and st["downloads"][0]["name"] == "voice.mp3" and "Signature" in st["downloads"][0]["url"]


def test_daily_limit(api):
    for _ in range(3):
        assert call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም"})[0] == 200
    code, b = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም"})
    assert code == 429


def test_bad_inputs(api):
    assert call(api, "POST", "/studio/jobs", {"kind": "voice", "text": ""})[0] == 400
    assert call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "x", "voice": "adiam"})[0] == 400
    assert call(api, "POST", "/studio/jobs", {"kind": "video", "scenes": [{"text": "x", "image": "https://evil/x.jpg"}]})[0] == 400
    assert call(api, "POST", "/studio/jobs", {"kind": "video", "scenes": [{"text": "x", "motion": True}]})[0] == 400
    assert call(api, "GET", "/studio/jobs/../../secret")[0] in (400, 404)
    assert call(api, "POST", "/studio/uploads", {"type": "text/html"})[0] == 400
    code, u = call(api, "POST", "/studio/uploads", {"type": "image/jpeg"})
    assert code == 200 and u["key"].startswith("studio/uploads/") and u["key"].endswith(".jpg")


def test_voice_many_texts_is_one_order(api):
    code, b = call(api, "POST", "/studio/jobs", {"kind": "voice", "texts": ["ሰላም", "ሓደ ክልተ", "ጽቡቕ"]})
    assert code == 200 and b["quote"]["price_usd"] == 5.0
    job = json.loads(boto3.client("s3").get_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/job.json")["Body"].read())
    assert job["texts"] == ["ሰላም", "ሓደ ክልተ", "ጽቡቕ"] and "text" not in job
    assert call(api, "POST", "/studio/jobs", {"kind": "voice", "texts": ["ok", ""]})[0] == 400


def test_picture_library(api):
    code, u = call(api, "POST", "/studio/uploads", {"type": "image/jpeg", "purpose": "library"})
    assert code == 200 and u["key"].startswith("studio/library/photos/")
    assert call(api, "POST", "/studio/library", {"key": u["key"], "caption": "ጀበና"})[0] == 400  # not uploaded yet
    boto3.client("s3").put_object(Bucket="hehulab-voices-data", Key=u["key"], Body=b"jpg")
    code, item = call(api, "POST", "/studio/library", {"key": u["key"], "caption": "ጀበና · black clay coffee pot", "group": "coffee"})
    assert code == 200 and item["group"] == "coffee"
    assert call(api, "POST", "/studio/library", {"key": "studio/uploads/x.jpg"})[0] == 400
    assert call(api, "POST", "/studio/library", {"key": u["key"], "group": "weapons"})[0] == 400
    code, lib = call(api, "GET", "/studio/library")
    assert code == 200 and lib["counts"] == {"coffee": 1} and "Signature" in lib["items"][0]["url"]
    code, _ = call(api, "POST", f"/studio/library/{item['id']}", {"caption": "ጀበና ቡና"})
    assert call(api, "GET", "/studio/library")[1]["items"][0]["caption"] == "ጀበና ቡና"
    # a library photo can be used in a scene
    code, b = call(api, "POST", "/studio/quote", {"kind": "video", "style": "movie", "scenes": [{"text": "ቡና", "image": u["key"], "motion": True}]}, key=None)
    assert code == 200
    code, _ = call(api, "POST", f"/studio/library/{item['id']}/delete", {})
    assert call(api, "GET", "/studio/library")[1]["items"] == []
    assert call(api, "GET", "/studio/library", key="wrong")[0] == 401
