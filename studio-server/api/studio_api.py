"""HehuLab Studio API (AWS Lambda behind an HTTP API).

Who may call (Dec 7): a logged-in HehuLab account (header  authorization: Bearer <Cognito ID token>)
or the owner's beta key (header  x-studio-key, = admin). Until payments are switched on, only accounts the owner
approved can order (everyone else is on the waiting list); with payments on, every account pays per video (Stripe).

Routes (all need a login or the key, except health, prices, quote and the Stripe webhook):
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
  GET  /studio/me                     -> my account: name, email, waiting/approved, my saved look, payments on/off
  POST /studio/me                     -> save my look  {brand: {name, logo, voice}}
  GET  /studio/my/jobs                -> my orders, newest first, with download links when done
  POST /studio/jobs/{id}/pay          -> a new payment page for an unpaid order
  POST /studio/stripe/webhook         -> Stripe says "paid" -> the job goes in line for the GPU
  ⚙️ Owner page (the team in studio/config/team.json, or the owner's beta key):
  GET  /studio/admin/me | overview | customers | orders | prices | team
  POST /studio/admin/customers        -> {email, status: approved|waiting|blocked, discount_pct}
  POST /studio/admin/prices           -> new prices (saved in studio/config/prices.json)
  POST /studio/admin/team             -> {email, role: owner|admin|staff, areas: [...]}  or  {email, remove: true}

Where things live (S3 bucket BUCKET, folder studio/):
  studio/jobs/<id>/job.json      what was asked
  studio/jobs/<id>/status.json   queued -> running -> done | failed (+ progress, message, outputs)
  studio/queue/<id>              a small marker: "this job waits for the worker"
  studio/days/<date>/<id>        one marker per job, to keep the daily limit
  studio/uploads/<file>          pictures people upload
  studio/users/<sub>/profile.json   an account: email, name, status, saved look
  studio/users/<sub>/jobs/<id>      one marker per order, for "My videos"
The GPU worker (studio-server/worker/worker.py) picks jobs from studio/queue/ and switches itself off when idle.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import time
import urllib.parse
import urllib.request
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
USER_POOL_ID = os.environ.get("USER_POOL_ID", "")    # from studio_auth.sh (Cognito)
CLIENT_ID = os.environ.get("CLIENT_ID", "")
PAYMENTS = os.environ.get("PAYMENTS", "off")          # off · test · live  (studio_payments.sh switches it)
GPU_RATE = float(os.environ.get("GPU_RATE", "2.24"))  # $ per GPU hour (g6e.2xlarge on-demand) -> "our cost"
SITES = ["https://staging.hehulab.org", "https://hehulab.org", "https://www.hehulab.org", "http://localhost:3000"]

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


# ---------- editable prices (the Owner page saves studio/config/prices.json; this file has the defaults) ----------
DEFAULT_PRICES = json.loads(json.dumps(PRICES))
DEFAULT_MINIMUM, DEFAULT_FAST = MINIMUM, FAST_EXTRA
_PRICES_AT = [0.0]


def load_prices(force=False):
    global MINIMUM, FAST_EXTRA
    if not force and time.time() - _PRICES_AT[0] < 60:
        return
    cfg = _get(P + "config/prices.json", {}) or {}
    for k, v in DEFAULT_PRICES.items():
        PRICES[k] = {**v, **{x: float(y) for x, y in (cfg.get("prices", {}).get(k) or {}).items() if x in ("per_min",)}}
    MINIMUM = float(cfg.get("minimum_usd", DEFAULT_MINIMUM))
    FAST_EXTRA = float(cfg.get("fast_extra", DEFAULT_FAST))
    _PRICES_AT[0] = time.time()


def save_prices(data, user):
    prices = {}
    for k in DEFAULT_PRICES:
        v = (data.get("prices") or {}).get(k, {}).get("per_min", PRICES[k]["per_min"])
        v = float(v)
        if not 0 <= v <= 100:
            raise ValueError(f"{k}: price per minute must be between 0 and 100")
        prices[k] = {"per_min": round(v, 2)}
    minimum = float(data.get("minimum_usd", MINIMUM))
    fast = float(data.get("fast_extra", FAST_EXTRA))
    if not 0 <= minimum <= 100 or not 0 <= fast <= 2:
        raise ValueError("minimum must be 0–100 dollars and fast extra 0–200%")
    cfg = {"prices": prices, "minimum_usd": round(minimum, 2), "fast_extra": round(fast, 3),
           "changed": _now().isoformat(), "by": user.get("email") or "owner key"}
    _put(P + "config/prices.json", cfg)
    load_prices(force=True)
    return _json(200, {**prices_public(), "saved": True})


def prices_public():
    return {"prices": PRICES, "minimum_usd": MINIMUM, "fast_extra": FAST_EXTRA, "gpu_rate": GPU_RATE}


# ---------- price ----------
def read_seconds(text):
    """About how long our voice takes to read a text (same rule as the News Builder)."""
    letters = len(re.sub(r"\s", "", text or ""))
    return max(3.0, letters * 0.11)


def quote(job, discount_pct=0):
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
    list_price = price
    if discount_pct:
        price = round(price * (1 - min(100, max(0, float(discount_pct))) / 100.0), 2)
    # ready time: about 4 GPU-minutes per 5-second AI clip on one GPU (Dec 7 test), + 10 minutes start-up
    clips = 0 if style == "voice" else int(round(seconds * PRICES[style]["video_share"] / CLIP_SECONDS))
    work_min = 10 + clips * 4 + minutes * 2
    ready_min = int(round(work_min / (4 if fast else 1)))
    return {"style": style, "seconds": round(seconds), "minutes": round(minutes, 2), "price_usd": price,
            "list_price_usd": list_price, "discount_pct": float(discount_pct or 0),
            "minimum_applied": list_price == MINIMUM, "delivery": "fast" if fast else "standard",
            "ai_clips": clips, "ready_in_minutes": max(10, ready_min),
            "cost_usd": round(work_min / 60.0 * GPU_RATE, 2)}  # our GPU cost (one machine), for the Owner page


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



# ---------- 🔐 logins (AWS Cognito ID tokens, checked here with Amazon's public keys) ----------
_KEYS = {}


def _b64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def cognito_keys(refresh=False):
    if refresh or not _KEYS:
        url = f"https://cognito-idp.{REGION}.amazonaws.com/{USER_POOL_ID}/.well-known/jwks.json"
        with urllib.request.urlopen(url, timeout=5) as r:
            _KEYS.update({k["kid"]: k for k in json.load(r)["keys"]})
    return _KEYS


SHA256_PREFIX = bytes.fromhex("3031300d060960864801650304020105000420")


def verify_token(token):
    """RS256 check (PKCS#1 v1.5) without extra libraries; returns the claims or raises ValueError."""
    try:
        h, p, sig = token.split(".")
        header, claims = json.loads(_b64(h)), json.loads(_b64(p))
    except Exception:
        raise ValueError("bad login token")
    if header.get("alg") != "RS256" or not USER_POOL_ID:
        raise ValueError("bad login token")
    key = cognito_keys().get(header.get("kid")) or cognito_keys(refresh=True).get(header.get("kid"))
    if not key:
        raise ValueError("bad login token")
    n, e = int.from_bytes(_b64(key["n"]), "big"), int.from_bytes(_b64(key["e"]), "big")
    k = (n.bit_length() + 7) // 8
    got = pow(int.from_bytes(_b64(sig), "big"), e, n).to_bytes(k, "big")
    digest = hashlib.sha256(f"{h}.{p}".encode()).digest()
    want = b"\x00\x01" + b"\xff" * (k - len(SHA256_PREFIX) - len(digest) - 3) + b"\x00" + SHA256_PREFIX + digest
    if not hmac.compare_digest(got, want):
        raise ValueError("bad login token")
    if claims.get("iss") != f"https://cognito-idp.{REGION}.amazonaws.com/{USER_POOL_ID}" or claims.get("token_use") != "id" \
            or claims.get("aud") != CLIENT_ID or float(claims.get("exp", 0)) < time.time():
        raise ValueError("login expired")
    return claims


def who(event):
    """The caller: {"admin": True} for the owner's beta key, an account dict for a login, or None."""
    hdr = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    key = hdr.get("x-studio-key", "")
    if key and STUDIO_KEY and hmac.compare_digest(key, STUDIO_KEY):
        return {"admin": True, "sub": "admin", "email": "", "name": "HehuLab", "role": "owner", "areas": AREAS}
    auth = hdr.get("authorization", "")
    if auth.lower().startswith("bearer "):
        c = verify_token(auth[7:].strip())
        email = c.get("email", "").lower()
        verified = str(c.get("email_verified", "")).lower() == "true" or c.get("identities")  # Google/Facebook emails count
        member = team_member(email) if verified else None
        role = member["role"] if member else None
        areas = AREAS if role in ("owner", "admin") else (member or {}).get("areas", [])
        return {"admin": role in ("owner", "admin"), "sub": c["sub"], "email": email,
                "name": c.get("name") or email.split("@")[0], "role": role, "areas": areas}
    return None


# ---------- 👥 the HehuLab team (studio/config/team.json): owner · admin (everything) · staff (ticked parts) ----------
AREAS = ["overview", "customers", "orders", "prices", "promos", "health", "team"]


def team():
    return _get(P + "config/team.json", {"members": []}) or {"members": []}


def team_member(email):
    return next((m for m in team()["members"] if m["email"] == email), None) if email else None


def team_save(data, user):
    email = str(data.get("email") or "").strip().lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        raise ValueError("please type a full email address")
    t = team()
    old = next((m for m in t["members"] if m["email"] == email), None)
    owners = [m for m in t["members"] if m["role"] == "owner"]
    if data.get("remove"):
        if old and old["role"] == "owner" and len(owners) <= 1:
            raise ValueError("HehuLab needs at least one owner")
        if old and old["role"] in ("owner", "admin") and user["role"] != "owner":
            raise ValueError("only the owner can remove an admin")
        t["members"] = [m for m in t["members"] if m["email"] != email]
    else:
        role = data.get("role")
        if role not in ("owner", "admin", "staff"):
            raise ValueError("role must be owner, admin or staff")
        if role in ("owner", "admin") and user["role"] != "owner":
            raise ValueError("only the owner can give full access")
        if old and old["role"] == "owner" and role != "owner" and len(owners) <= 1:
            raise ValueError("HehuLab needs at least one owner")
        areas = [a for a in (data.get("areas") or []) if a in AREAS and a != "team"] if role == "staff" else AREAS
        member = {"email": email, "role": role, "areas": areas, "name": str(data.get("name") or "")[:60],
                  "added": (old or {}).get("added") or _now().isoformat(), "by": user.get("email") or "owner key"}
        t["members"] = [m for m in t["members"] if m["email"] != email] + [member]
    _put(P + "config/team.json", t)
    return _json(200, t)


def need(user, area):
    if area not in (user.get("areas") or []):
        raise PermissionError(f"You don't have access to “{area}”. Ask the owner.")


def profile(user):
    """The account's file, made on the first visit (status "waiting" until the owner approves it)."""
    if user["sub"] == "admin":
        return {"sub": "admin", "email": "", "name": "HehuLab", "status": "approved", "brand": None}
    if not re.fullmatch(r"[0-9a-f-]{36}", user["sub"]):
        raise ValueError("bad account")
    key = f"{P}users/{user['sub']}/profile.json"
    prof = _get(key)
    if not prof:
        prof = {"sub": user["sub"], "email": user["email"], "name": user["name"], "status": "waiting",
                "created": _now().isoformat(), "brand": None}
        _put(key, prof)
    elif prof.get("email") != user["email"] or prof.get("name") != user["name"]:
        prof["email"], prof["name"] = user["email"], user["name"]
        _put(key, prof)
    return prof


def can_order(prof):
    if prof.get("status") == "blocked":
        return False
    return prof["status"] == "approved" or PAYMENTS in ("test", "live")


def me(user, data=None):
    prof = profile(user)
    if data is not None:  # save my look
        b = data.get("brand") or {}
        logo = b.get("logo")
        if logo and not str(logo).startswith(P + "uploads/"):
            raise ValueError("logo must be an uploaded file")
        voice = b.get("voice") or "studio_same"
        if voice not in VOICES:
            raise ValueError("unknown voice")
        prof["brand"] = {"name": str(b.get("name") or "")[:80], "logo": logo, "voice": voice}
        if user["sub"] != "admin":
            _put(f"{P}users/{user['sub']}/profile.json", prof)
    out = dict(prof)
    if out.get("brand") and out["brand"].get("logo"):
        out["brand"] = {**out["brand"], "logo_url": s3.generate_presigned_url(
            "get_object", Params={"Bucket": BUCKET, "Key": out["brand"]["logo"]}, ExpiresIn=7200)}
    out.update({"can_order": can_order(prof) or user["admin"], "payments": PAYMENTS, "admin": user["admin"],
                "role": user.get("role"), "areas": user.get("areas") or [], "discount_pct": prof.get("discount_pct", 0)})
    return _json(200, out)


def my_jobs(user):
    folder = f"{P}users/{user['sub']}/jobs/"
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket=BUCKET, Prefix=folder).get("Contents", [])]
    out = []
    for k in sorted(keys, reverse=True)[:50]:
        jid = k.rsplit("/", 1)[-1]
        job = _get(f"{P}jobs/{jid}/job.json", {})
        st = json.loads(get_job(jid, user)["body"])
        out.append({"id": jid, "kind": job.get("kind"), "style": job.get("style", "voice"), "title": job.get("title", ""),
                    "created": job.get("created"), "status": st.get("status"), "progress": st.get("progress", 0),
                    "message": st.get("message", ""), "price_usd": (job.get("quote") or {}).get("price_usd"),
                    "downloads": st.get("downloads", [])})
    return _json(200, {"jobs": out})


# ---------- ⚙️ Owner page data ----------
def all_profiles():
    out = []
    pages = s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=f"{P}users/")
    for page in pages:
        for o in page.get("Contents", []):
            if o["Key"].endswith("/profile.json"):
                out.append(_get(o["Key"]) or {})
    return out


def all_jobs(limit=400):
    ids = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=BUCKET, Prefix=f"{P}jobs/", Delimiter="/"):
        ids += [cp["Prefix"].rstrip("/").rsplit("/", 1)[-1] for cp in page.get("CommonPrefixes", [])]
    out = []
    for jid in sorted(ids, reverse=True)[:limit]:
        job = _get(f"{P}jobs/{jid}/job.json") or {}
        st = _get(f"{P}jobs/{jid}/status.json") or {}
        q = job.get("quote") or {}
        out.append({"id": jid, "created": job.get("created"), "owner": job.get("owner"), "email": job.get("email", ""),
                    "kind": job.get("kind"), "style": q.get("style"), "title": job.get("title", ""),
                    "seconds": q.get("seconds"), "price_usd": q.get("price_usd"), "cost_usd": q.get("cost_usd"),
                    "owner_video": bool(q.get("owner_video") or job.get("owner") == "admin"),
                    "paid_usd": (job.get("payment") or {}).get("amount_usd", 0), "status": st.get("status"),
                    "message": st.get("message", "")})
    return sorted(out, key=lambda x: x.get("created") or "", reverse=True)


def cognito_accounts():
    """Every HehuLab account (Studio and, later, Education share this list): total, new today, new this week."""
    if not USER_POOL_ID:
        return None
    idp = boto3.client("cognito-idp", region_name=REGION)
    now, total, today, week = _now(), 0, 0, 0
    for page in idp.get_paginator("list_users").paginate(UserPoolId=USER_POOL_ID):
        for u in page["Users"]:
            total += 1
            age = (now - u["UserCreateDate"]).total_seconds() / 86400
            today += age < 1
            week += age < 7
    return {"total": total, "today": today, "week": week}


def admin_overview():
    profs = all_profiles()
    jobs = all_jobs()
    now = _now()

    def age_days(iso):
        try:
            return (now - datetime.fromisoformat(iso)).total_seconds() / 86400
        except Exception:
            return 999
    try:
        acc = cognito_accounts()
    except Exception as e:
        acc = {"error": str(e)[:120]}
    month = now.strftime("%Y-%m")
    by_status = {}
    for j in jobs:
        by_status[j["status"]] = by_status.get(j["status"], 0) + 1
    queued = [j for j in jobs if j["status"] == "queued"]
    oldest = max([age_days(j["created"]) * 1440 for j in queued], default=0)
    try:
        gpu_on = worker_running()
    except Exception:
        gpu_on = None
    return _json(200, {
        "accounts": acc,
        "studio": {"total": len(profs), "today": sum(age_days(p.get("created")) < 1 for p in profs),
                   "week": sum(age_days(p.get("created")) < 7 for p in profs),
                   "waiting": sum(p.get("status") == "waiting" for p in profs),
                   "approved": sum(p.get("status") == "approved" for p in profs)},
        "education": {"total": 0, "note": "Education accounts are still a demo in the browser; they count here once connected."},
        "orders": {"total": len(jobs), "week": sum(age_days(j["created"]) < 7 for j in jobs), "by_status": by_status,
                   "owner_videos": sum(j["owner_video"] for j in jobs)},
        "money": {"paid_total": round(sum(j["paid_usd"] or 0 for j in jobs), 2),
                  "paid_month": round(sum(j["paid_usd"] or 0 for j in jobs if (j["created"] or "").startswith(month)), 2),
                  "gpu_cost_total": round(sum(j["cost_usd"] or 0 for j in jobs if j["status"] == "done"), 2),
                  "gpu_cost_owner": round(sum(j["cost_usd"] or 0 for j in jobs if j["status"] == "done" and j["owner_video"]), 2)},
        "gpu": {"on": gpu_on, "queue": len(queued), "oldest_wait_min": round(oldest),
                "last_start": (_get(P + "worker/started.json", {}) or {}).get("at"),
                "start_error": (_get(P + "worker/started.json", {}) or {}).get("error")},
        "payments": PAYMENTS,
    })


def admin_customers(data=None):
    if data is not None:  # approve / block / waiting, and a personal discount
        email = str(data.get("email") or "").strip().lower()
        status = data.get("status")
        if status is not None and status not in ("approved", "waiting", "blocked"):
            raise ValueError("status must be approved, waiting or blocked")
        disc = data.get("discount_pct")
        if disc is not None and not 0 <= float(disc) <= 100:
            raise ValueError("discount must be 0–100%")
    jobs = all_jobs(2000)
    out, changed = [], None
    for o in s3.list_objects_v2(Bucket=BUCKET, Prefix=f"{P}users/").get("Contents", []):
        if not o["Key"].endswith("/profile.json"):
            continue
        prof = _get(o["Key"])
        if data is not None and prof.get("email", "").lower() == email:
            if status is not None:
                prof["status"] = status
            if disc is not None:
                prof["discount_pct"] = round(float(disc), 1)
            _put(o["Key"], prof)
            changed = prof
        mine = [j for j in jobs if j["owner"] == prof.get("sub")]
        out.append({"email": prof.get("email"), "name": prof.get("name"), "status": prof.get("status"),
                    "created": prof.get("created"), "discount_pct": prof.get("discount_pct", 0),
                    "orders": len(mine), "spent_usd": round(sum(j["paid_usd"] or 0 for j in mine), 2),
                    "last_order": max([j["created"] or "" for j in mine], default=None)})
    if data is not None and not changed:
        return _json(404, {"error": f"no account with {email} yet (they must log in to the Studio once)"})
    out.sort(key=lambda x: (-x["spent_usd"], -x["orders"], x.get("created") or ""))
    return _json(200, {"users": out, "changed": changed})


# ---------- 💳 payments (Stripe Checkout; the keys live in SSM, set by studio_payments.sh) ----------
_SECRETS = {}


def secret(name):
    if name not in _SECRETS:
        ssm = boto3.client("ssm", region_name=REGION)
        _SECRETS[name] = ssm.get_parameter(Name=f"/hehulab/{name}", WithDecryption=True)["Parameter"]["Value"]
    return _SECRETS[name]


def stripe(path, fields):
    req = urllib.request.Request("https://api.stripe.com/v1/" + path, data=urllib.parse.urlencode(fields).encode(),
                                 headers={"authorization": "Bearer " + secret("stripe_secret")})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        raise RuntimeError("Stripe: " + json.loads(e.read() or b"{}").get("error", {}).get("message", str(e)))


def checkout(job, user, site):
    q = job["quote"]
    what = PRICES[q["style"]]["label"]
    name = f"HehuLab Studio · {what}" + (f" · {job['title']}" if job.get("title") else "")
    fields = {
        "mode": "payment",
        "line_items[0][quantity]": 1,
        "line_items[0][price_data][currency]": "usd",
        "line_items[0][price_data][unit_amount]": int(round(q["price_usd"] * 100)),
        "line_items[0][price_data][product_data][name]": name[:120],
        "line_items[0][price_data][product_data][description]":
            f"{q['seconds']} seconds · {'Fast' if q['delivery'] == 'fast' else 'Standard'} delivery · ready in about {q['ready_in_minutes']} min",
        "client_reference_id": job["id"],
        "metadata[job_id]": job["id"],
        "success_url": f"{site}/studio/my/?paid={job['id']}",
        "cancel_url": f"{site}/studio/my/?cancelled={job['id']}",
    }
    if user.get("email"):
        fields["customer_email"] = user["email"]
    return stripe("checkout/sessions", fields)


def stripe_webhook(event):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    hdr = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    parts = dict(x.split("=", 1) for x in hdr.get("stripe-signature", "").split(",") if "=" in x)
    sigs = [x.split("=", 1)[1] for x in hdr.get("stripe-signature", "").split(",") if x.startswith("v1=")]
    t = parts.get("t", "0")
    want = hmac.new(secret("stripe_webhook").encode(), f"{t}.{raw}".encode(), hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(want, s_) for s_ in sigs) or abs(time.time() - int(t)) > 600:
        return _json(400, {"error": "bad signature"})
    ev = json.loads(raw)
    if ev.get("type") != "checkout.session.completed":
        return _json(200, {"ok": True, "ignored": ev.get("type")})
    sess = ev["data"]["object"]
    jid = (sess.get("metadata") or {}).get("job_id", "")
    if sess.get("payment_status") != "paid" or not re.fullmatch(r"[0-9]{4}-[0-9]{6}-[0-9a-f]{6}", jid):
        return _json(200, {"ok": True, "ignored": "not paid"})
    st = _get(f"{P}jobs/{jid}/status.json")
    if not st or st.get("status") != "awaiting_payment":
        return _json(200, {"ok": True, "already": st and st.get("status")})
    job = _get(f"{P}jobs/{jid}/job.json")
    job["payment"] = {"session": sess.get("id"), "amount_usd": (sess.get("amount_total") or 0) / 100,
                      "intent": sess.get("payment_intent"), "paid": _now().isoformat()}
    _put(f"{P}jobs/{jid}/job.json", job)
    start_job(jid, job["quote"])
    return _json(200, {"ok": True, "queued": jid})


# ---------- routes ----------
def body(event):
    b = event.get("body") or "{}"
    if event.get("isBase64Encoded"):
        b = base64.b64decode(b).decode()
    return json.loads(b)


def start_job(jid, q):
    """Put a job in line for the GPU worker and wake the worker up."""
    today = _now().strftime("%Y-%m-%d")
    _put(f"{P}jobs/{jid}/status.json", {"id": jid, "status": "queued", "progress": 0,
                                         "message": "Waiting for the studio machine", "outputs": [], "quote": q})
    s3.put_object(Bucket=BUCKET, Key=f"{P}queue/{jid}", Body=b"")
    s3.put_object(Bucket=BUCKET, Key=f"{P}days/{today}/{jid}", Body=b"")
    try:
        return ensure_worker()
    except Exception as e:
        st = _get(f"{P}jobs/{jid}/status.json")
        st["message"] = "The studio machine could not start yet; the job stays in line. " + str(e)[:160]
        _put(f"{P}jobs/{jid}/status.json", st)
        return "error"


def create_job(data, user, site=SITES[0]):
    prof = profile(user)
    if not (can_order(prof) or user["admin"]):
        return _json(403, {"error": "You are on the waiting list. We will email you when your account can make videos.",
                           "waiting": True})
    job = validate(data)
    q = quote(job, 0 if user["admin"] else prof.get("discount_pct", 0))
    if user["admin"]:
        q["owner_video"] = True  # made at our cost, never charged
    today = _now().strftime("%Y-%m-%d")
    used = s3.list_objects_v2(Bucket=BUCKET, Prefix=f"{P}days/{today}/").get("KeyCount", 0)
    if used >= MAX_JOBS_PER_DAY:
        return _json(429, {"error": f"Daily limit of {MAX_JOBS_PER_DAY} jobs reached. Try again tomorrow."})
    jid = _now().strftime("%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    job.update({"id": jid, "created": _now().isoformat(), "quote": q, "owner": user["sub"], "email": user.get("email", "")})
    _put(f"{P}jobs/{jid}/job.json", job)
    s3.put_object(Bucket=BUCKET, Key=f"{P}users/{user['sub']}/jobs/{jid}", Body=b"")
    # pay first: everyone except the owner (beta key), and approved beta testers while payments are off
    if PAYMENTS in ("test", "live") and not user["admin"]:
        _put(f"{P}jobs/{jid}/status.json", {"id": jid, "status": "awaiting_payment", "progress": 0,
                                             "message": "Waiting for the payment", "outputs": [], "quote": q})
        sess = checkout(job, user, site)
        job["checkout_session"] = sess.get("id")
        _put(f"{P}jobs/{jid}/job.json", job)
        return _json(200, {"id": jid, "status": "awaiting_payment", "checkout_url": sess["url"], "quote": q,
                           "test_mode": PAYMENTS == "test"})
    w = start_job(jid, q)
    return _json(200, {"id": jid, "status": "queued", "worker": w, "quote": q})


def pay_again(jid, user, site):
    """A new Stripe payment page for an order that was not paid yet (the person stopped or closed the page)."""
    if not re.fullmatch(r"[0-9]{4}-[0-9]{6}-[0-9a-f]{6}", jid or ""):
        return _json(400, {"error": "bad job id"})
    job = _get(f"{P}jobs/{jid}/job.json")
    st = _get(f"{P}jobs/{jid}/status.json") or {}
    if not job or job.get("owner") != user["sub"]:
        return _json(404, {"error": "job not found"})
    if st.get("status") != "awaiting_payment" or PAYMENTS not in ("test", "live"):
        return _json(400, {"error": "this order does not need a payment"})
    sess = checkout(job, user, site)
    job["checkout_session"] = sess.get("id")
    _put(f"{P}jobs/{jid}/job.json", job)
    return _json(200, {"id": jid, "checkout_url": sess["url"]})


def get_job(jid, user):
    if not re.fullmatch(r"[0-9]{4}-[0-9]{6}-[0-9a-f]{6}", jid or ""):
        return _json(400, {"error": "bad job id"})
    st = _get(f"{P}jobs/{jid}/status.json")
    if not st:
        return _json(404, {"error": "job not found"})
    if not user["admin"]:
        owner = (_get(f"{P}jobs/{jid}/job.json") or {}).get("owner")
        if owner != user["sub"]:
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


def admin_route(path, method, event, user):
    if not user.get("areas"):
        return _json(403, {"error": "This page is for the HehuLab team only."})
    post = method == "POST"
    if path == "/studio/admin/me":
        return _json(200, {"email": user["email"], "role": user["role"], "areas": user["areas"]})
    if path == "/studio/admin/overview":
        need(user, "overview")
        return admin_overview()
    if path in ("/studio/admin/customers", "/studio/admin/users"):
        need(user, "customers")
        return admin_customers(body(event) if post else None)
    if path == "/studio/admin/orders":
        need(user, "orders")
        return _json(200, {"orders": all_jobs()})
    if path == "/studio/admin/prices":
        if post:
            need(user, "prices")
            return save_prices(body(event), user)
        return _json(200, {**prices_public(), "changed": (_get(P + "config/prices.json", {}) or {}).get("changed")})
    if path == "/studio/admin/team":
        need(user, "team")
        return team_save(body(event), user) if post else _json(200, {**team(), "areas": AREAS})
    return _json(404, {"error": "not found"})


def handler(event, context=None):
    http = (event.get("requestContext") or {}).get("http") or {}
    method = http.get("method", event.get("httpMethod", "GET"))
    path = event.get("rawPath") or event.get("path") or "/"
    try:
        load_prices()
        if method == "OPTIONS":
            return _json(204, {})
        if path == "/studio/health":
            return _json(200, {"ok": True})
        if path == "/studio/prices":
            return _json(200, prices_public())
        if path == "/studio/quote" and method == "POST":
            return _json(200, quote(validate(body(event))))
        if path == "/studio/stripe/webhook" and method == "POST":
            return stripe_webhook(event)
        try:
            user = who(event)
        except ValueError as e:
            return _json(401, {"error": "Please log in again (" + str(e) + ")."})
        if not user:
            return _json(401, {"error": "Please log in to use the Studio."})
        if path.startswith("/studio/admin/"):
            return admin_route(path, method, event, user)
        if path == "/studio/me":
            return me(user, body(event) if method == "POST" else None)
        if path == "/studio/my/jobs" and method == "GET":
            return my_jobs(user)
        m = re.fullmatch(r"/studio/jobs/([^/]+)", path)
        if m and method == "GET":
            return get_job(m.group(1), user)
        if path == "/studio/library" and method == "GET":
            return library_list(event.get("queryStringParameters"))
        # everything below makes or changes something: approved accounts (or paying ones) only
        prof = profile(user)
        if not can_order(prof):
            return _json(403, {"error": "You are on the waiting list. We will email you when your account can make videos.",
                               "waiting": True})
        if path == "/studio/uploads" and method == "POST":
            return upload_link(body(event))
        hdr = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
        site = hdr.get("origin") if hdr.get("origin") in SITES else SITES[0]
        if path == "/studio/jobs" and method == "POST":
            return create_job(body(event), user, site)
        m = re.fullmatch(r"/studio/jobs/([^/]+)/pay", path)
        if m and method == "POST":
            return pay_again(m.group(1), user, site)
        if path == "/studio/library" and method == "POST":
            if not (user["admin"] or prof["status"] == "approved"):
                return _json(403, {"error": "Only approved accounts can add to the library."})
            return library_add(body(event))
        m = re.fullmatch(r"/studio/library/([0-9a-f]{10})(/delete)?", path)
        if m and method == "POST":
            if not (user["admin"] or prof["status"] == "approved"):
                return _json(403, {"error": "Only approved accounts can change the library."})
            return library_edit(m.group(1), body(event), delete=bool(m.group(2)))
        return _json(404, {"error": "not found"})
    except ValueError as e:
        return _json(400, {"error": str(e)})
    except json.JSONDecodeError:
        return _json(400, {"error": "body must be JSON"})
    except PermissionError as e:
        return _json(403, {"error": str(e)})
    except RuntimeError as e:
        return _json(502, {"error": str(e)[:300]})
