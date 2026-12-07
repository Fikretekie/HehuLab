"""HehuLab Studio API (AWS Lambda behind an HTTP API).

Routes (all need the header  x-studio-key: <beta key>,  except /studio/health and /studio/prices):
  GET  /studio/health                 -> {"ok": true}
  GET  /studio/prices                 -> the price list the website shows
  POST /studio/quote                  -> price + ready time for a job, nothing is made
  POST /studio/uploads                -> a one-time upload link for a picture (or a logo)
  POST /studio/jobs                   -> make a voice (MP3) or a video (MP4); starts the GPU worker if it is off
  GET  /studio/jobs/{id}              -> status, progress, and download links when done
  GET  /studio/library                -> the 📸 picture library (photos + optional explanations, by group)
  POST /studio/library                -> save a photo's explanation and group  {key, caption, group}
  POST /studio/library/{id}           -> change a photo's explanation or group
  POST /studio/library/{id}/delete    -> remove a photo
  (photos are uploaded first with POST /studio/uploads {"type": ..., "purpose": "library"})

Where things live (S3 bucket BUCKET, folder studio/):
  studio/jobs/<id>/job.json      what was asked
  studio/jobs/<id>/status.json   queued -> running -> done | failed (+ progress, message, outputs)
  studio/queue/<id>              a small marker: "this job waits for the worker"
  studio/days/<date>/<id>        one marker per job, to keep the daily limit
  studio/uploads/<file>          pictures people upload
The GPU worker (studio-server/worker/worker.py) picks jobs from studio/queue/ and switches itself off when idle.
"""
import base64
import hmac
import json
import os
import re
import time
import uuid
from datetime import datetime, timezone

import boto3

BUCKET = os.environ.get("BUCKET", "hehulab-voices-data")
P = os.environ.get("PREFIX", "studio/")
STUDIO_KEY = os.environ.get("STUDIO_KEY", "")
MAX_JOBS_PER_DAY = int(os.environ.get("MAX_JOBS_PER_DAY", "30"))
WORKER_NAME = os.environ.get("WORKER_NAME", "hehu-studio-worker")
WORKER_PROFILE = os.environ.get("WORKER_PROFILE", "hehu-gpu-profile")
WORKER_TYPES = os.environ.get("WORKER_TYPES", "g6e.2xlarge,g6e.xlarge").split(",")
REGION = os.environ.get("AWS_REGION", "us-east-1")

s3 = boto3.client("s3", region_name=REGION)
ec2 = boto3.client("ec2", region_name=REGION)

# ---------- prices (USD per minute of finished video) — the same list the website and the plan doc use ----------
PRICES = {
    "news": {"per_min": 2.0, "video_share": 0.10, "label": "News"},
    "docu": {"per_min": 3.0, "video_share": 0.30, "label": "Documentary"},
    "movie": {"per_min": 5.0, "video_share": 0.50, "label": "Short movie"},
    "ad": {"per_min": 4.0, "video_share": 1.00, "label": "Ad"},
    "voice": {"per_min": 0.50, "video_share": 0.0, "label": "Voice (MP3)"},
}
MINIMUM = 5.0          # every order is at least $5 (GPU start-up and card fees)
FAST_EXTRA = 0.15      # Fast delivery: +15%
VOICES = {"studio_same", "studio_lower", "studio_higher", "studiolively_same", "studiolively_lower", "studiolively_higher"}
MAX_TEXT = 6000        # letters per job
MAX_SCENES = 40
CLIP_SECONDS = 5       # one AI video clip


def _json(code, body):
    return {
        "statusCode": code,
        "headers": {"content-type": "application/json", "cache-control": "no-store"},
        "body": json.dumps(body, ensure_ascii=False),
    }


def _now():
    return datetime.now(timezone.utc)


def _get(key, default=None):
    try:
        return json.loads(s3.get_object(Bucket=BUCKET, Key=key)["Body"].read())
    except s3.exceptions.NoSuchKey:
        return default


def _put(key, obj):
    s3.put_object(Bucket=BUCKET, Key=key, Body=json.dumps(obj, ensure_ascii=False).encode(), ContentType="application/json")


# ---------- price ----------
def read_seconds(text):
    """About how long our voice takes to read a text (same rule as the News Builder)."""
    letters = len(re.sub(r"\s", "", text or ""))
    return max(3.0, letters * 0.11)


def quote(job):
    kind = job.get("kind")
    if kind == "voice":
        texts = job.get("texts") or [job.get("text", "")]
        style, seconds = "voice", sum(read_seconds(t) for t in texts)
    else:
        style = job.get("style", "news")
        if style not in PRICES or style == "voice":
            raise ValueError("style must be news, docu, movie or ad")
        scenes = job.get("scenes") or []
        seconds = 0.0
        for sc in scenes:
            seconds += max(float(sc.get("seconds") or 0), read_seconds(sc.get("text", "")) if sc.get("text") else 0, 3.0)
    minutes = seconds / 60.0
    price = PRICES[style]["per_min"] * minutes
    fast = job.get("delivery") == "fast"
    if fast:
        price *= 1 + FAST_EXTRA
    price = max(MINIMUM, round(price + 1e-9, 2))
    # ready time: about 4 GPU-minutes per 5-second AI clip on one GPU (Dec 7 test), + 10 minutes start-up
    clips = 0 if style == "voice" else int(round(seconds * PRICES[style]["video_share"] / CLIP_SECONDS))
    work_min = 10 + clips * 4 + minutes * 2
    ready_min = int(round(work_min / (4 if fast else 1)))
    return {"style": style, "seconds": round(seconds), "minutes": round(minutes, 2), "price_usd": price,
            "minimum_applied": price == MINIMUM, "delivery": "fast" if fast else "standard",
            "ai_clips": clips, "ready_in_minutes": max(10, ready_min)}


# ---------- checks ----------
def validate(job):
    kind = job.get("kind")
    if kind not in ("voice", "video"):
        raise ValueError("kind must be voice or video")
    voice = job.get("voice", "studio_same")
    if voice not in VOICES:
        raise ValueError("unknown voice")
    if kind == "voice":
        # one text -> voice.mp3 · several texts (one per news story) -> voice_1.mp3, voice_2.mp3 ... in one job
        texts = job.get("texts") if job.get("texts") is not None else [job.get("text")]
        if not isinstance(texts, list) or not 1 <= len(texts) <= 20:
            raise ValueError("1 to 20 texts")
        texts = [str(t or "").strip() for t in texts]
        if not all(texts):
            raise ValueError("text is empty")
        if sum(len(t) for t in texts) > MAX_TEXT:
            raise ValueError(f"text is too long (max {MAX_TEXT} letters)")
        out = {"kind": "voice", "voice": voice, "title": str(job.get("title") or "")[:120]}
        if len(texts) == 1 and job.get("texts") is None:
            out["text"] = texts[0]
        else:
            out["texts"] = texts
        return out
    scenes = job.get("scenes") or []
    if not scenes or len(scenes) > MAX_SCENES:
        raise ValueError(f"1 to {MAX_SCENES} scenes")
    clean = []
    total = 0
    for i, sc in enumerate(scenes):
        text = str(sc.get("text") or "").strip()
        prompt = str(sc.get("prompt") or "").strip()[:600]
        image = sc.get("image")
        if image and not (str(image).startswith(P + "uploads/") or str(image).startswith(P + "library/photos/")):
            raise ValueError(f"scene {i + 1}: picture must be an uploaded file")
        motion = bool(sc.get("motion", True))
        if motion and not (prompt or image):
            raise ValueError(f"scene {i + 1}: AI motion needs a picture or a description")
        total += len(text)
        clean.append({"text": text, "prompt": prompt, "image": image, "motion": motion,
                      "seconds": min(30, max(3, float(sc.get("seconds") or 5)))})
    if total > MAX_TEXT:
        raise ValueError(f"text is too long (max {MAX_TEXT} letters)")
    logo = job.get("logo")
    if logo and not str(logo).startswith(P + "uploads/"):
        raise ValueError("logo must be an uploaded file")
    return {"kind": "video", "voice": voice, "style": job.get("style", "news"), "title": str(job.get("title") or "")[:120],
            "logo": logo, "scenes": clean, "delivery": "fast" if job.get("delivery") == "fast" else "standard",
            "subtitles": bool(job.get("subtitles", True))}


# ---------- GPU worker ----------
def worker_running():
    r = ec2.describe_instances(Filters=[{"Name": "tag:Name", "Values": [WORKER_NAME]},
                                        {"Name": "instance-state-name", "Values": ["pending", "running"]}])
    return any(i for res in r.get("Reservations", []) for i in res.get("Instances", []))


def latest_ami():
    for name in ("Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 24.04)*",
                 "Deep Learning Base OSS Nvidia Driver GPU AMI (Ubuntu 22.04)*"):
        imgs = ec2.describe_images(Owners=["amazon"], Filters=[{"Name": "name", "Values": [name]},
                                                               {"Name": "state", "Values": ["available"]}]).get("Images", [])
        if imgs:
            return sorted(imgs, key=lambda x: x["CreationDate"])[-1]["ImageId"]
    raise RuntimeError("no GPU machine image found")


USER_DATA = """#!/bin/bash
exec > /var/log/hehu-studio.log 2>&1
shutdown -h +240
command -v aws >/dev/null || {{ apt-get -o DPkg::Lock::Timeout=600 update -qq; apt-get -o DPkg::Lock::Timeout=600 install -y -qq awscli >/dev/null; }}
aws s3 cp s3://{bucket}/{p}worker/boot.sh /opt/boot.sh --only-show-errors
bash /opt/boot.sh {bucket} {p}
shutdown -h now
"""


def ensure_worker():
    """Start the GPU worker if it is off. A 3-minute lock stops two requests from starting two machines."""
    if worker_running():
        return "running"
    lock = _get(P + "worker/started.json", {})
    if time.time() - float(lock.get("at", 0)) < 180:
        return "starting"
    _put(P + "worker/started.json", {"at": time.time()})
    ami = latest_ami()
    ud = USER_DATA.format(bucket=BUCKET, p=P)
    last = None
    for t in WORKER_TYPES:
        try:
            ec2.run_instances(
                ImageId=ami, InstanceType=t.strip(), MinCount=1, MaxCount=1,
                IamInstanceProfile={"Name": WORKER_PROFILE},
                InstanceInitiatedShutdownBehavior="terminate",
                BlockDeviceMappings=[{"DeviceName": "/dev/sda1", "Ebs": {"VolumeSize": 250, "VolumeType": "gp3",
                                      "Throughput": 500, "Iops": 6000, "DeleteOnTermination": True}}],
                UserData=ud,
                TagSpecifications=[{"ResourceType": "instance", "Tags": [{"Key": "Name", "Value": WORKER_NAME}]}],
            )
            return "started"
        except Exception as e:  # capacity or limit: try the next type
            last = e
    _put(P + "worker/started.json", {"at": 0, "error": str(last)[:300]})
    raise RuntimeError(f"GPU worker could not start: {last}")


# ---------- routes ----------
def authed(event):
    got = (event.get("headers") or {}).get("x-studio-key", "")
    return bool(STUDIO_KEY) and hmac.compare_digest(got, STUDIO_KEY)


def body(event):
    b = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        b = base64.b64decode(b).decode()
    return json.loads(b)


def create_job(data):
    job = validate(data)
    q = quote(job)
    today = _now().strftime("%Y-%m-%d")
    used = s3.list_objects_v2(Bucket=BUCKET, Prefix=f"{P}days/{today}/").get("KeyCount", 0)
    if used >= MAX_JOBS_PER_DAY:
        return _json(429, {"error": f"Daily limit of {MAX_JOBS_PER_DAY} jobs reached. Try again tomorrow."})
    jid = _now().strftime("%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    job["id"], job["created"], job["quote"] = jid, _now().isoformat(), q
    _put(f"{P}jobs/{jid}/job.json", job)
    _put(f"{P}jobs/{jid}/status.json", {"id": jid, "status": "queued", "progress": 0,
                                         "message": "Waiting for the studio machine", "outputs": [], "quote": q})
    s3.put_object(Bucket=BUCKET, Key=f"{P}queue/{jid}", Body=b"")
    s3.put_object(Bucket=BUCKET, Key=f"{P}days/{today}/{jid}", Body=b"")
    try:
        w = ensure_worker()
    except Exception as e:
        w = "error"
        st = _get(f"{P}jobs/{jid}/status.json")
        st["message"] = "The studio machine could not start yet; the job stays in line. " + str(e)[:160]
        _put(f"{P}jobs/{jid}/status.json", st)
    return _json(200, {"id": jid, "status": "queued", "worker": w, "quote": q})


def get_job(jid):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{6}-[0-9a-f]{6}", jid or ""):
        return _json(400, {"error": "bad job id"})
    st = _get(f"{P}jobs/{jid}/status.json")
    if not st:
        return _json(404, {"error": "job not found"})
    links = []
    for key in st.get("outputs", []):
        links.append({"name": key.rsplit("/", 1)[-1], "url": s3.generate_presigned_url(
            "get_object", Params={"Bucket": BUCKET, "Key": key}, ExpiresIn=7200)})
    st["downloads"] = links
    return _json(200, st)


def upload_link(data):
    ctype = data.get("type", "")
    ext = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}.get(ctype)
    if not ext:
        return _json(400, {"error": "only JPG, PNG or WEBP pictures"})
    folder = "library/photos" if data.get("purpose") == "library" else "uploads"
    key = f"{P}{folder}/{_now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:12]}.{ext}"
    url = s3.generate_presigned_url("put_object", Params={"Bucket": BUCKET, "Key": key, "ContentType": ctype}, ExpiresIn=900)
    return _json(200, {"key": key, "url": url, "type": ctype, "max_mb": 15})


# ---------- 📸 picture library ----------
# One small index file holds every photo's explanation (caption) and group. The captions are what the AI will
# learn from later ("ጀበና · black clay coffee pot"), and creators can pick these photos for their scenes.
GROUPS = {"coffee", "clothes", "food", "places", "animals", "people", "crafts", "other"}
INDEX = "library/index.json"


def library_index():
    return _get(P + INDEX, {"items": []})


def library_list(query):
    group = (query or {}).get("group")
    items = library_index()["items"]
    if group:
        items = [x for x in items if x.get("group") == group]
    out = []
    for x in sorted(items, key=lambda x: x.get("created", ""), reverse=True):
        out.append({**x, "url": s3.generate_presigned_url("get_object", Params={"Bucket": BUCKET, "Key": x["key"]}, ExpiresIn=7200)})
    counts = {}
    for x in library_index()["items"]:
        counts[x.get("group", "other")] = counts.get(x.get("group", "other"), 0) + 1
    return _json(200, {"items": out, "counts": counts, "groups": sorted(GROUPS)})


def _clean_item(data):
    caption = str(data.get("caption") or "").strip()[:500]
    group = data.get("group") or "other"
    if group not in GROUPS:
        raise ValueError("unknown group")
    return caption, group


def library_add(data):
    key = str(data.get("key") or "")
    if not key.startswith(P + "library/photos/"):
        raise ValueError("upload the photo first (purpose: library)")
    try:
        s3.head_object(Bucket=BUCKET, Key=key)
    except Exception:
        raise ValueError("the photo is not uploaded yet")
    caption, group = _clean_item(data)
    idx = library_index()
    item = {"id": uuid.uuid4().hex[:10], "key": key, "caption": caption, "group": group, "created": _now().isoformat()}
    idx["items"].append(item)
    _put(P + INDEX, idx)
    return _json(200, item)


def library_edit(iid, data, delete=False):
    idx = library_index()
    found = [x for x in idx["items"] if x["id"] == iid]
    if not found:
        return _json(404, {"error": "photo not found"})
    item = found[0]
    if delete:
        idx["items"] = [x for x in idx["items"] if x["id"] != iid]
        s3.delete_object(Bucket=BUCKET, Key=item["key"])
    else:
        item["caption"], item["group"] = _clean_item({"caption": data.get("caption", item["caption"]),
                                                       "group": data.get("group", item["group"])})
    _put(P + INDEX, idx)
    return _json(200, {"ok": True, "deleted": delete, "item": item})


def handler(event, context=None):
    http = (event.get("requestContext") or {}).get("http") or {}
    method = http.get("method", event.get("httpMethod", "GET"))
    path = event.get("rawPath") or event.get("path") or "/"
    try:
        if method == "OPTIONS":
            return _json(204, {})
        if path == "/studio/health":
            return _json(200, {"ok": True})
        if path == "/studio/prices":
            return _json(200, {"prices": PRICES, "minimum_usd": MINIMUM, "fast_extra": FAST_EXTRA})
        if path == "/studio/quote" and method == "POST":
            return _json(200, quote(validate(body(event))))
        if not authed(event):
            return _json(401, {"error": "Studio beta key is missing or wrong."})
        if path == "/studio/uploads" and method == "POST":
            return upload_link(body(event))
        if path == "/studio/jobs" and method == "POST":
            return create_job(body(event))
        m = re.fullmatch(r"/studio/jobs/([^/]+)", path)
        if m and method == "GET":
            return get_job(m.group(1))
        if path == "/studio/library":
            return library_list(event.get("queryStringParameters")) if method == "GET" else library_add(body(event))
        m = re.fullmatch(r"/studio/library/([0-9a-f]{10})(/delete)?", path)
        if m and method == "POST":
            return library_edit(m.group(1), body(event), delete=bool(m.group(2)))
        return _json(404, {"error": "not found"})
    except ValueError as e:
        return _json(400, {"error": str(e)})
    except json.JSONDecodeError:
        return _json(400, {"error": "body must be JSON"})
