"""Local tests for the Studio API with fake AWS (moto). Run:  python3 -m pytest -q studio-server/api"""
import importlib
import base64
import json
import re
import time
import os
import sys

import boto3
import pytest
from datetime import datetime, timezone

from moto import mock_aws

HERE = os.path.dirname(__file__)
sys.path.insert(0, HERE)


@pytest.fixture()
def api(monkeypatch):
    monkeypatch.setenv("AWS_DEFAULT_REGION", "us-east-1")
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "x")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "x")
    monkeypatch.setenv("STUDIO_KEY", "beta-123")
    monkeypatch.setenv("STUDIO_PAINTER", "openai")  # tests never call OpenRouter (the Seedream test switches it on)
    monkeypatch.setenv("STUDIO_TEXT_AI", "openai")  # (the Qwen tests switch it on)
    monkeypatch.setenv("MAX_JOBS_PER_DAY", "3")
    monkeypatch.setenv("ASYNC_WAKE", "0")  # (tests start the machine directly)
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


def call(api, method, path, body=None, key="beta-123", query=None):
    ev = {"rawPath": path, "requestContext": {"http": {"method": method}}, "headers": {"x-studio-key": key} if key else {},
          "body": json.dumps(body) if body is not None else None, **({"queryStringParameters": query} if query else {})}
    r = api.handler(ev)
    return r["statusCode"], json.loads(r["body"])


def test_health_and_prices(api):
    assert call(api, "GET", "/studio/health", key=None) == (200, {"ok": True})
    code, b = call(api, "GET", "/studio/prices", key=None)
    assert code == 200 and b["minimum_usd"] == 5.0 and b["prices"]["ad"]["times"] == 2 and b["prices"]["ad"]["per_min"] > 0
    assert b["prices"]["series"]["per_min"] > 0 and b["cost"]["fee_pct"] == 0.064  # 📺 seasons are on the price list (Owner can change it)


def test_key_needed(api):
    code, b = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም"}, key="wrong")
    assert code == 401


def test_quote_minimum_and_fast(api, monkeypatch):
    monkeypatch.setattr(api, "FAST_READY", True)  # (Fast is off in the live system until more GPUs; priced when on)
    code, q = call(api, "POST", "/studio/quote", {"kind": "voice", "text": "ሰላም ከመይ ኣለኹም።"}, key=None)
    assert code == 200 and q["price_usd"] == 5.0 and q["minimum_applied"]
    scenes = [{"text": "ሓደ ግዜ", "prompt": "a camel walking", "seconds": 30}] * 20  # 10 minutes
    _, q1 = call(api, "POST", "/studio/quote", {"kind": "video", "style": "movie", "scenes": scenes}, key=None)
    fee = round(q1["price_usd"] * 0.064 + 0.30, 2)  # 💲 Dec 25 (Fik): the price is 2 x everything it costs us, Stripe's fee too
    assert abs(q1["price_usd"] - 2 * (q1["cost_usd"] + fee)) < 0.06 and q1["ai_clips"] == 20 and q1["ai_video_scenes"] == 20
    _, q2 = call(api, "POST", "/studio/quote", {"kind": "video", "style": "movie", "scenes": scenes, "delivery": "fast"}, key=None)
    assert q2["price_usd"] == round(q1["price_usd"] * 1.15, 2) and q2["ready_in_minutes"] <= q1["ready_in_minutes"]


def test_voice_job_flow_starts_one_worker(api):
    code, b = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም። እዚ ፈተነ እዩ።", "voice": "studio_same"})
    assert code == 200 and b["status"] == "queued" and b["worker"] == "started"
    s3 = boto3.client("s3")
    assert s3.list_objects_v2(Bucket="hehulab-voices-data", Prefix="studio/queue/")["KeyCount"] == 1
    # 👥 Dec 19: a second waiting video gets its own machine (one per video, up to MAX_WORKERS)
    code, b2 = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሓደ ክልተ"})
    assert b2["worker"] == "started"
    insts = boto3.client("ec2").describe_instances()["Reservations"]
    assert len(insts) == 2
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


# ---------- logins, waiting list, my videos, payments (Dec 7) ----------
import base64 as _b64m
import hashlib
import hmac
import time
import uuid

from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

_PRIV = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def _u(b):
    return _b64m.urlsafe_b64encode(b).rstrip(b"=").decode()


def token(api, sub, email, name="Test", **over):
    claims = {"sub": sub, "email": email, "name": name, "token_use": "id", "aud": "client1",
              "iss": "https://cognito-idp.us-east-1.amazonaws.com/us-east-1_pool", "exp": time.time() + 3600, **over}
    h = _u(json.dumps({"alg": "RS256", "kid": "k1"}).encode())
    p = _u(json.dumps(claims).encode())
    sig = _PRIV.sign(f"{h}.{p}".encode(), padding.PKCS1v15(), hashes.SHA256())
    return f"{h}.{p}.{_u(sig)}"


@pytest.fixture()
def acc(api, monkeypatch):
    pub = _PRIV.public_key().public_numbers()
    jwk = {"kid": "k1", "n": _u(pub.n.to_bytes(256, "big")), "e": _u(pub.e.to_bytes(3, "big"))}
    monkeypatch.setattr(api, "USER_POOL_ID", "us-east-1_pool")
    monkeypatch.setattr(api, "CLIENT_ID", "client1")
    monkeypatch.setattr(api, "cognito_keys", lambda refresh=False: {"k1": jwk})
    return api


def ucall(api, method, path, tok, body=None, extra=None):
    ev = {"rawPath": path, "requestContext": {"http": {"method": method}},
          "headers": {"authorization": f"Bearer {tok}", **(extra or {})}, "body": json.dumps(body) if body is not None else None}
    r = api.handler(ev)
    return r["statusCode"], json.loads(r["body"])


def test_login_waiting_then_approved(acc):
    sub = str(uuid.uuid4())
    t = token(acc, sub, "amen@test.com", "Amen")
    code, me = ucall(acc, "GET", "/studio/me", t)
    assert code == 200 and me["status"] == "waiting" and not me["can_order"] and me["name"] == "Amen"
    code, b = ucall(acc, "POST", "/studio/jobs", t, {"kind": "voice", "text": "ሰላም"})
    assert code == 403 and b["waiting"]
    # a forged or expired token is refused
    assert ucall(acc, "GET", "/studio/me", t[:-4] + "AAAA")[0] == 401
    assert ucall(acc, "GET", "/studio/me", token(acc, sub, "amen@test.com", exp=time.time() - 5))[0] == 401
    assert ucall(acc, "GET", "/studio/me", token(acc, sub, "amen@test.com", aud="other"))[0] == 401
    # only the owner's key can approve
    assert ucall(acc, "POST", "/studio/admin/users", t, {"email": "amen@test.com", "status": "approved"})[0] == 403
    code, r = call(acc, "POST", "/studio/admin/users", {"email": "AMEN@test.com", "status": "approved"})
    assert code == 200 and r["changed"]["status"] == "approved"
    assert call(acc, "POST", "/studio/admin/users", {"email": "nobody@test.com", "status": "approved"})[0] == 404
    code, b = ucall(acc, "POST", "/studio/jobs", t, {"kind": "voice", "text": "ሰላም"})
    assert code == 200 and b["status"] == "queued"
    # my videos + my look
    code, mine = ucall(acc, "GET", "/studio/my/jobs", t)
    assert code == 200 and [j["id"] for j in mine["jobs"]] == [b["id"]] and mine["jobs"][0]["status"] == "queued"
    code, me = ucall(acc, "POST", "/studio/me", t, {"brand": {"name": "Amen News", "logo": None, "voice": "studiolively_same"}})
    assert code == 200 and me["brand"]["name"] == "Amen News"
    assert ucall(acc, "GET", "/studio/me", t)[1]["brand"]["voice"] == "studiolively_same"
    # someone else cannot see my job
    other = token(acc, str(uuid.uuid4()), "x@test.com")
    assert ucall(acc, "GET", f"/studio/jobs/{b['id']}", other)[0] == 404
    assert ucall(acc, "GET", f"/studio/jobs/{b['id']}", t)[0] == 200


def test_payments_flow(acc, monkeypatch):
    monkeypatch.setattr(acc, "PAYMENTS", "live")
    monkeypatch.setattr(acc, "_SECRETS", {"stripe_secret": "sk_test_x", "stripe_webhook": "whsec_abc"})
    sent = {}

    def fake_stripe(path, fields):
        sent.update(fields)
        return {"id": "cs_test_1", "url": "https://checkout.stripe.com/c/pay/cs_test_1"}
    monkeypatch.setattr(acc, "stripe", fake_stripe)
    t = token(acc, str(uuid.uuid4()), "buyer@test.com")
    # with payments on, a new account can order — but pays first; nothing goes to the GPU yet
    code, b = ucall(acc, "POST", "/studio/jobs", t, {"kind": "voice", "text": "ሰላም"}, {"origin": "http://localhost:3000"})
    assert code == 200 and b["status"] == "awaiting_payment" and b["checkout_url"].startswith("https://checkout.stripe.com")
    assert sent["line_items[0][price_data][product_data][tax_code]"] == "txcd_10105002"  # Managed Payments needs it
    assert sent["line_items[0][price_data][unit_amount]"] == 500 and sent["success_url"].startswith("http://localhost:3000/studio/video/?id=")
    s3 = boto3.client("s3")
    assert s3.list_objects_v2(Bucket="hehulab-voices-data", Prefix="studio/queue/")["KeyCount"] == 0

    def hook(payload, secret="whsec_abc", t_=None):
        raw = json.dumps(payload)
        ts = str(int(t_ or time.time()))
        sig = hmac.new(secret.encode(), f"{ts}.{raw}".encode(), hashlib.sha256).hexdigest()
        ev = {"rawPath": "/studio/stripe/webhook", "requestContext": {"http": {"method": "POST"}},
              "headers": {"stripe-signature": f"t={ts},v1={sig}"}, "body": raw}
        r = acc.handler(ev)
        return r["statusCode"], json.loads(r["body"])
    paid = {"type": "checkout.session.completed", "data": {"object": {"id": "cs_test_1", "payment_status": "paid",
            "amount_total": 500, "metadata": {"job_id": b["id"]}}}}
    # pay again (a new payment page) — only the owner, only while unpaid
    assert ucall(acc, "POST", f"/studio/jobs/{b['id']}/pay", t)[1]["checkout_url"].startswith("https://checkout")
    assert ucall(acc, "POST", f"/studio/jobs/{b['id']}/pay", token(acc, str(uuid.uuid4()), "z@test.com"))[0] == 404
    assert hook(paid, secret="whsec_wrong")[0] == 400
    assert hook(paid, t_=time.time() - 3600)[0] == 400
    code, r = hook(paid)
    assert code == 200 and r["queued"] == b["id"]
    assert s3.list_objects_v2(Bucket="hehulab-voices-data", Prefix="studio/queue/")["KeyCount"] == 1
    assert hook(paid)[1]["already"] == "queued"  # Stripe may send it twice: only one job
    assert ucall(acc, "POST", f"/studio/jobs/{b['id']}/pay", t)[0] == 400
    job = json.loads(s3.get_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/job.json")["Body"].read())
    assert job["payment"]["amount_usd"] == 5.0
    # the owner's key never pays
    code, b2 = call(acc, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም"})
    assert b2["status"] == "queued"


def test_owner_team_prices_discount(acc):
    s3 = boto3.client("s3")
    owner_sub, staff_sub, cust_sub = str(uuid.uuid4()), str(uuid.uuid4()), str(uuid.uuid4())
    owner = token(acc, owner_sub, "fik@hehulab.org", "Fik", email_verified=True)
    staff = token(acc, staff_sub, "helper@test.com", "Helper", email_verified=True)
    cust = token(acc, cust_sub, "cust@test.com", "Cust", email_verified=True)
    # nobody is on the team yet: the Owner page is closed
    assert ucall(acc, "GET", "/studio/admin/overview", owner)[0] == 403
    # the owner key makes Fik the owner (studio_users.sh owner EMAIL)
    assert call(acc, "POST", "/studio/admin/team", {"email": "fik@hehulab.org", "role": "owner"})[0] == 200
    code, me = ucall(acc, "GET", "/studio/admin/me", owner)
    assert code == 200 and me["role"] == "owner" and "team" in me["areas"]
    # an unverified email never gets the role
    assert ucall(acc, "GET", "/studio/admin/me", token(acc, owner_sub, "fik@hehulab.org", email_verified=False))[0] == 403
    # staff with only "customers"
    assert ucall(acc, "POST", "/studio/admin/team", owner, {"email": "helper@test.com", "role": "staff", "areas": ["customers", "team"]})[0] == 200
    assert ucall(acc, "GET", "/studio/admin/me", staff)[1]["areas"] == ["customers"]  # "team" is never given to staff
    assert ucall(acc, "GET", "/studio/admin/overview", staff)[0] == 403
    assert ucall(acc, "POST", "/studio/admin/team", staff, {"email": "x@test.com", "role": "admin"})[0] == 403
    assert ucall(acc, "POST", "/studio/admin/team", owner, {"email": "fik@hehulab.org", "remove": True})[0] == 400  # last owner stays
    # the owner's own video: never charged, cost shown, even with payments on
    acc.PAYMENTS = "live"
    code, b = ucall(acc, "POST", "/studio/jobs", owner, {"kind": "voice", "text": "ሰላም"})
    assert code == 200 and b["status"] == "queued" and b["quote"]["owner_video"] and b["quote"]["cost_usd"] > 0
    acc.PAYMENTS = "off"
    # customer: approve + 20% discount from the Owner page
    ucall(acc, "GET", "/studio/me", cust)
    code, r = ucall(acc, "POST", "/studio/admin/customers", staff, {"email": "cust@test.com", "status": "approved", "discount_pct": 20})
    assert code == 200 and r["changed"]["discount_pct"] == 20
    code, b = ucall(acc, "POST", "/studio/jobs", cust, {"kind": "voice", "text": "ሰላም"})
    assert b["quote"]["price_usd"] == 4.0 and b["quote"]["list_price_usd"] == 5.0
    # prices: the owner changes them, everyone sees them
    code, pr = ucall(acc, "POST", "/studio/admin/prices", owner, {"prices": {"news": {"times": 2.5}}, "minimum_usd": 4, "fast_extra": 0.2})
    assert code == 200 and pr["prices"]["news"]["times"] == 2.5 and pr["prices"]["docu"]["times"] == 2 and pr["prices"]["news"]["per_min"] > 0
    assert ucall(acc, "POST", "/studio/admin/prices", owner, {"prices": {"news": {"times": 0.5}}})[0] == 400  # never below our costs
    assert call(acc, "GET", "/studio/prices", key=None)[1]["minimum_usd"] == 4.0
    assert ucall(acc, "POST", "/studio/admin/prices", staff, {"minimum_usd": 1})[0] == 403
    assert ucall(acc, "POST", "/studio/admin/prices", owner, {"minimum_usd": -1})[0] == 400
    # overview + orders + customers sorted
    code, ov = ucall(acc, "GET", "/studio/admin/overview", owner)
    assert code == 200 and ov["studio"]["total"] == 2 and ov["orders"]["owner_videos"] == 1 and ov["gpu"]["queue"] == 2
    code, orders = ucall(acc, "GET", "/studio/admin/orders", owner)
    assert len(orders["orders"]) == 2
    code, cu = ucall(acc, "GET", "/studio/admin/customers", owner)
    assert {u["email"] for u in cu["users"]} == {"fik@hehulab.org", "cust@test.com"}


def test_promo_codes_and_reports(acc, monkeypatch):
    mails = []
    monkeypatch.setattr(acc, "send_email", lambda to, subject, lines, button=None: mails.append((to, subject, lines)) or True)
    assert call(acc, "POST", "/studio/admin/team", {"email": "fik@hehulab.org", "role": "owner"})[0] == 200
    owner = token(acc, str(uuid.uuid4()), "fik@hehulab.org", "Fik", email_verified=True)
    # make a code for an influencer: 20% off for 3 months, up to 2 people, report to her
    code, r = ucall(acc, "POST", "/studio/admin/promos", owner, {"code": "selam-amen", "person_name": "Amen", "person_email": "amen@test.com",
                    "kind": "percent", "value": 20, "months": 3, "expires": "2099-12-31", "max_people": 2, "report_to_person": True})
    assert code == 200 and r["codes"][0]["code"] == "SELAM-AMEN"
    assert ucall(acc, "POST", "/studio/admin/promos", owner, {"code": "x", "kind": "percent", "value": 5, "expires": "2099-01-01"})[0] == 400
    assert ucall(acc, "POST", "/studio/admin/promos", owner, {"code": "NOEND", "kind": "percent", "value": 5})[0] == 400
    assert ucall(acc, "POST", "/studio/admin/promos", owner, {"code": "OLD1", "kind": "amount", "value": 2, "expires": "2020-01-01"})[0] == 200
    # anyone can check a code (sign-up page)
    assert call(acc, "GET", "/studio/promo/check", key=None)[1]["valid"] is False
    ev = {"rawPath": "/studio/promo/check", "requestContext": {"http": {"method": "GET"}}, "headers": {},
          "queryStringParameters": {"code": "selam-amen"}}
    chk = json.loads(acc.handler(ev)["body"])
    assert chk["valid"] and chk["text"].startswith("20% off") and chk["from"] == "Amen"
    ev["queryStringParameters"] = {"code": "OLD1"}
    assert "ended" in json.loads(acc.handler(ev)["body"])["error"]
    # two people use it, the third cannot
    users = [token(acc, str(uuid.uuid4()), f"u{i}@test.com", f"U{i}", email_verified=True) for i in range(3)]
    for t in users[:2]:
        code, r = ucall(acc, "POST", "/studio/promo", t, {"code": "SELAM-AMEN", "how": "signup"})
        assert code == 200 and r["until"]
    assert "most people" in ucall(acc, "POST", "/studio/promo", users[2], {"code": "SELAM-AMEN"})[1]["error"]
    # the code lowers the price: $5 -> $4 ; with payments off an approved user makes it
    call(acc, "POST", "/studio/admin/customers", {"email": "u0@test.com", "status": "approved"})
    code, b = ucall(acc, "POST", "/studio/jobs", users[0], {"kind": "voice", "text": "ሰላም"})
    assert code == 200 and b["quote"]["price_usd"] == 4.0 and b["quote"]["promo"] == "SELAM-AMEN"
    assert ucall(acc, "GET", "/studio/me", users[0])[1]["promo"]["code"] == "SELAM-AMEN"
    # $5 off -> free: with payments on, no Stripe page, the job just starts
    acc.PAYMENTS = "live"
    ucall(acc, "POST", "/studio/admin/promos", owner, {"code": "FREE5", "kind": "amount", "value": 5, "expires": "2099-01-01"})
    code, _ = ucall(acc, "POST", "/studio/promo", users[2], {"code": "FREE5"})
    code, b = ucall(acc, "POST", "/studio/jobs", users[2], {"kind": "voice", "text": "ሰላም"})
    assert b["status"] == "queued" and b["quote"]["price_usd"] == 0
    acc.PAYMENTS = "off"
    # stats + reports: one email to the owners, one to Amen
    code, st = ucall(acc, "GET", "/studio/admin/promos", owner)
    amen = next(c for c in st["codes"] if c["code"] == "SELAM-AMEN")
    assert amen["signups"] == 2 and amen["orders"] == 1 and amen["signups_week"] == 2
    code, r = ucall(acc, "POST", "/studio/admin/promos/report", owner, {})
    assert r["sent"] == 2 and mails[0][0] == ["fik@hehulab.org"] and mails[1][0] == "amen@test.com"
    assert any("SELAM-AMEN (Amen): 2 new" in l for l in mails[0][2])
    # switch a code off
    ucall(acc, "POST", "/studio/admin/promos", owner, {"code": "SELAM-AMEN", "active": False})
    assert ucall(acc, "GET", "/studio/me", users[0])[1]["promo"] is None


def test_watch_alerts_once(acc, monkeypatch):
    mails = []
    monkeypatch.setattr(acc, "send_email", lambda to, subject, lines, button=None: mails.append(subject) or True)
    call(acc, "POST", "/studio/admin/team", {"email": "fik@hehulab.org", "role": "owner"})
    monkeypatch.setattr(acc, "USER_POOL_ID", "")  # no Cognito in this test
    s3 = boto3.client("s3")
    s3.put_object(Bucket="hehulab-voices-data", Key="studio/worker/started.json", Body=json.dumps({"at": 0, "error": "no capacity"}).encode())
    r = acc.handler({"hehu_watch": True})
    assert any(c["key"] == "gpu_start" and not c["ok"] for c in r["checks"])
    assert any("needs a look" in m for m in mails)
    n = len([m for m in mails if "needs a look" in m])
    acc.handler({"hehu_watch": True})  # the same problem 15 minutes later: no second email
    assert len([m for m in mails if "needs a look" in m]) == n
    monkeypatch.setattr(acc, "USER_POOL_ID", "us-east-1_pool")
    owner = token(acc, str(uuid.uuid4()), "fik@hehulab.org", "Fik", email_verified=True)
    code, h = ucall(acc, "GET", "/studio/admin/health", owner)
    assert code == 200 and h["last_run"] and "gpu_log" in h and h["owners"] == ["fik@hehulab.org"]


def test_gpu_tries_every_zone(api, monkeypatch):
    calls = []

    class FakeEC2:
        def describe_subnets(self, **kw):
            return {"Subnets": [{"SubnetId": "subnet-a"}, {"SubnetId": "subnet-b"}, {"SubnetId": "subnet-c"}]}

        def describe_instances(self, **kw):
            return {"Reservations": []}

        def run_instances(self, **kw):
            calls.append((kw["InstanceType"], kw.get("SubnetId")))
            if kw.get("SubnetId") != "subnet-c":
                raise Exception("InsufficientInstanceCapacity: Insufficient capacity.")
            return {}
    monkeypatch.setattr(api, "ec2", FakeEC2())
    assert api.ensure_worker() == "started"
    assert calls == [("g6e.2xlarge", "subnet-a"), ("g6e.2xlarge", "subnet-b"), ("g6e.2xlarge", "subnet-c")]
    # over the quota: no point trying other zones
    calls.clear()
    api._put(api.P + "worker/started.json", {"at": 0})

    def quota(**kw):
        calls.append(kw.get("SubnetId"))
        raise Exception("VcpuLimitExceeded")
    monkeypatch.setattr(api.ec2, "run_instances", quota)
    with pytest.raises(RuntimeError):
        api.ensure_worker()
    assert len(calls) == len(api.WORKER_TYPES)


def test_presenters(acc):
    s3 = boto3.client("s3")
    for pid in ("rodas", "bilen"):
        for v in (1, 2):
            s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/presenters/src/{pid}_{v}.jpg", Body=b"jpg")
    code, r = call(acc, "GET", "/studio/presenters", key=None)
    assert code == 200 and [x["id"] for x in r["presenters"]] == ["rodas", "bilen"]  # only those with photos
    # the owner names her, picks version 2, switches Bilen off
    owner = "beta-123"
    code, r = call(acc, "POST", "/studio/admin/presenters", {"id": "rodas", "name": "Rodas", "version": 2}, key=owner)
    assert code == 200 and r["presenters"][0]["version"] == 2 and set(r["presenters"][0]["versions"]) == {"1", "2"}
    call(acc, "POST", "/studio/admin/presenters", {"id": "bilen", "active": False}, key=owner)
    assert [x["id"] for x in call(acc, "GET", "/studio/presenters", key=None)[1]["presenters"]] == ["rodas"]
    assert call(acc, "POST", "/studio/admin/presenters", {"id": "x"}, key=owner)[0] == 400
    # a job with the presenter: corner costs more and takes longer than intro/outro only
    scenes = [{"text": "ሰላም " * 30, "image": None, "motion": False, "seconds": 30}] * 4  # ~2 minutes
    _, q0 = call(acc, "POST", "/studio/quote", {"kind": "video", "style": "news", "scenes": scenes}, key=None)
    _, q1 = call(acc, "POST", "/studio/quote", {"kind": "video", "style": "news", "scenes": scenes,
                                                 "presenter": {"id": "rodas", "mode": "ends"}}, key=None)
    _, q2 = call(acc, "POST", "/studio/quote", {"kind": "video", "style": "news", "scenes": scenes,
                                                 "presenter": {"id": "rodas", "mode": "corner"}}, key=None)
    assert q0["price_usd"] <= q1["price_usd"] < q2["price_usd"] and q0["cost_usd"] < q1["cost_usd"] < q2["cost_usd"]  # (lip sync at its real GPU cost)
    assert q0["ready_in_minutes"] < q1["ready_in_minutes"] < q2["ready_in_minutes"]
    code, b = call(acc, "POST", "/studio/jobs", {"kind": "video", "style": "news", "scenes": scenes,
                                                 "presenter": {"id": "rodas", "mode": "corner"}})
    job = json.loads(s3.get_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/job.json")["Body"].read())
    assert job["presenter"] == {"id": "rodas", "name": "Rodas", "mode": "corner", "photo": "studio/presenters/src/rodas_2.jpg"}
    assert call(acc, "POST", "/studio/jobs", {"kind": "video", "style": "news", "scenes": scenes,
                                              "presenter": {"id": "bilen"}})[0] == 400  # switched off


def test_one_account_per_email(acc):
    # before Dec 8: an email+password account (its own id), approved, with a video and a saved look
    old_sub = str(uuid.uuid4())
    old = token(acc, old_sub, "speryamo@gmail.com", "Fikre", email_verified=False)  # old style: id = the login
    ucall(acc, "GET", "/studio/me", old)
    call(acc, "POST", "/studio/admin/customers", {"email": "speryamo@gmail.com", "status": "approved", "discount_pct": 10})
    ucall(acc, "POST", "/studio/me", old, {"brand": {"name": "Fikre News", "voice": "studio_same"}})
    _, b = ucall(acc, "POST", "/studio/jobs", old, {"kind": "voice", "text": "ሰላም"})
    # now: Google login with the same email -> the SAME HehuLab account (approved, discount, look, the video)
    google = token(acc, str(uuid.uuid4()), "SPERYAMO@gmail.com", "Fikre Tewelde", email_verified="true",
                   identities=[{"providerName": "Google"}])
    code, me = ucall(acc, "GET", "/studio/me", google)
    assert code == 200 and me["status"] == "approved" and me["discount_pct"] == 10 and me["brand"]["name"] == "Fikre News"
    assert [j["id"] for j in ucall(acc, "GET", "/studio/my/jobs", google)[1]["jobs"]] == [b["id"]]
    assert ucall(acc, "GET", f"/studio/jobs/{b['id']}", google)[0] == 200
    # email+password, now verified, is the same account too
    pw = token(acc, old_sub, "speryamo@gmail.com", "Fikre", email_verified="true")
    assert ucall(acc, "GET", "/studio/me", pw)[1]["sub"] == me["sub"]
    # the Owner page counts one customer, not two
    users = call(acc, "GET", "/studio/admin/customers")[1]["users"]
    assert [u["email"] for u in users] == ["speryamo@gmail.com"] and users[0]["orders"] == 1


def test_samples(acc):
    s3 = boto3.client("s3")
    assert call(acc, "GET", "/studio/samples", key=None)[1]["samples"] == {}
    _, b = call(acc, "POST", "/studio/jobs", {"kind": "video", "style": "ad", "title": "Mesob Store",
                                             "scenes": [{"text": "ሰላም", "seconds": 5, "motion": False}]})
    out = f"studio/jobs/{b['id']}/out/video.mp4"
    assert call(acc, "POST", "/studio/admin/samples", {"job_id": b["id"], "kind": "ad"})[0] == 400  # not finished yet
    s3.put_object(Bucket="hehulab-voices-data", Key=out, Body=b"mp4")
    s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/status.json",
                  Body=json.dumps({"status": "done", "outputs": [out]}).encode())
    code, r = call(acc, "POST", "/studio/admin/samples", {"job_id": b["id"], "kind": "ad"})
    assert code == 200 and r["samples"]["ad"]["title"] == "Mesob Store"
    assert "Signature" in call(acc, "GET", "/studio/samples", key=None)[1]["samples"]["ad"]["url"]
    t = token(acc, str(uuid.uuid4()), "x@test.com")
    assert ucall(acc, "POST", "/studio/admin/samples", t, {"job_id": b["id"], "kind": "ad"})[0] == 403


def test_music_library(acc):
    s3 = boto3.client("s3")
    t = token(acc, str(uuid.uuid4()), "y@test.com")
    # creators cannot get a music upload link, even by asking for purpose=music
    assert ucall(acc, "POST", "/studio/admin/music/upload", t, {"type": "audio/mpeg"})[0] == 403
    code, up = call(acc, "POST", "/studio/admin/music/upload", {"type": "audio/mpeg"})
    assert code == 200 and up["key"].startswith("studio/music/tracks/") and up["key"].endswith(".mp3")
    assert call(acc, "POST", "/studio/admin/music", {"key": up["key"], "title": "Morning", "mood": "happy",
                                                    "source": "YouTube Audio Library"})[0] == 400  # not uploaded yet
    s3.put_object(Bucket="hehulab-voices-data", Key=up["key"], Body=b"mp3")
    assert call(acc, "POST", "/studio/admin/music", {"key": up["key"], "title": "Morning", "mood": "happy"})[0] == 400  # no source
    code, r = call(acc, "POST", "/studio/admin/music", {"key": up["key"], "title": "Morning", "mood": "happy",
                                                       "source": "YouTube Audio Library"})
    assert code == 200 and r["tracks"][0]["source"] == "YouTube Audio Library"
    mid = r["tracks"][0]["id"]
    pub = call(acc, "GET", "/studio/music")[1]["tracks"]
    assert pub[0]["title"] == "Morning" and "source" not in pub[0] and "Signature" in pub[0]["url"]
    # a video with music: the job keeps the track's file
    _, b = call(acc, "POST", "/studio/jobs", {"kind": "video", "style": "ad", "music": {"id": mid, "volume": "medium"},
                                             "scenes": [{"text": "ሰላም", "seconds": 5, "motion": False}]})
    job = json.loads(s3.get_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/job.json")["Body"].read())
    assert job["music"]["volume"] == "medium" and job["music"]["sections"] == [
        {"from": 0, "to": 0, "mood": "", "id": mid, "key": up["key"], "title": "Morning", "alt": None}]  # (no 2nd song in its folder)
    assert call(acc, "POST", "/studio/jobs", {"kind": "video", "music": {"id": "nope"},
                                             "scenes": [{"text": "x", "motion": False}]})[0] == 400
    assert call(acc, "POST", "/studio/admin/music", {"delete": mid})[1]["tracks"] == []


def add_track(acc, title, folders):
    s3 = boto3.client("s3")
    _, up = call(acc, "POST", "/studio/admin/music/upload", {"type": "audio/mpeg"})
    s3.put_object(Bucket="hehulab-voices-data", Key=up["key"], Body=b"mp3")
    r = call(acc, "POST", "/studio/admin/music", {"key": up["key"], "title": title, "folders": folders, "source": "YouTube"})[1]
    return next(t["id"] for t in r["tracks"] if t["title"] == title)


def test_auto_music_and_change(acc):
    s3 = boto3.client("s3")
    intro = add_track(acc, "Intro drums", ["intro"])
    happy = add_track(acc, "Sunny", ["movie_happy", "ad"])
    sad = add_track(acc, "Rain", ["movie_sad"])
    calm = add_track(acc, "Quiet", ["movie_calm", "docu"])
    assert call(acc, "POST", "/studio/admin/music", {"id": calm, "folders": ["docu", "movie_calm", "bad"]})[0] == 200
    # a movie: 4 happy scenes (wedding), 4 sad scenes (funeral) -> 2 parts; a lone 5-second sad scene would be joined
    scenes = [{"text": "ሓጎስ መርዓ", "seconds": 6}] * 4 + [{"text": "ሓዘን ብኽያት", "seconds": 6}] * 4
    plan = call(acc, "POST", "/studio/music/plan", {"style": "movie", "scenes": scenes, "ends": True})[1]
    assert [(x["from"], x["to"], x["id"]) for x in plan["sections"]] == [(0, 3, happy), (4, 7, sad)]
    assert plan["intro"]["id"] == intro
    short = call(acc, "POST", "/studio/music/plan", {"style": "movie", "scenes": [{"text": "ሓጎስ", "seconds": 6}] * 5
                                                     + [{"text": "ሓዘን", "seconds": 5}]})[1]
    assert [(x["from"], x["to"]) for x in short["sections"]] == [(0, 5)]  # no jump for one short sad scene
    news = call(acc, "POST", "/studio/music/plan", {"style": "news", "scenes": scenes})[1]
    assert news["sections"][0]["folder"] == "news" and news["sections"][0]["id"] == calm  # no news songs yet -> docu
    # order with auto music, then with the creator's own choice per part
    body = {"kind": "video", "style": "movie", "intro": {"text": "ሰላም"}, "music": {"mode": "auto"},
            "scenes": [{**x, "motion": False} for x in scenes]}
    _, b = call(acc, "POST", "/studio/jobs", body)
    job = json.loads(s3.get_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/job.json")["Body"].read())
    assert [x["id"] for x in job["music"]["sections"]] == ["ai"] and job["music"]["intro"]["key"] == "@ai"  # 🎼 Dec 31: "auto" makes a new AI song
    bad = {**body, "music": {"sections": [{"from": 0, "to": 2, "id": happy}]}}
    assert call(acc, "POST", "/studio/jobs", bad)[0] == 400  # must cover every scene
    # change the music of a finished video: only when the copy without music exists
    assert call(acc, "POST", f"/studio/jobs/{b['id']}/music", {"music": {"id": calm}})[0] == 400
    s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/master/nomusic.mp4", Body=b"mp4")
    s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/status.json",
                  Body=json.dumps({"status": "done", "outputs": [], "music_master": True}).encode())
    code, r = call(acc, "POST", f"/studio/jobs/{b['id']}/music", {"music": {"id": calm, "volume": "medium"}})
    assert code == 200
    rj = json.loads(s3.get_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{r['id']}/job.json")["Body"].read())
    assert rj["kind"] == "remix" and rj["parent"] == b["id"] and rj["music"]["sections"][0]["id"] == calm
    assert rj["music"]["intro"]["id"] == calm and rj["quote"]["price_usd"] == 0
    t = token(acc, str(uuid.uuid4()), "other@test.com")
    assert ucall(acc, "POST", f"/studio/jobs/{b['id']}/music", t, {"music": {"id": calm}})[0] in (403, 404)


def test_draft_kept_on_account(acc):
    t = token(acc, str(uuid.uuid4()), "d@test.com")
    assert ucall(acc, "GET", "/studio/me/draft", t)[1]["draft"] is None
    d = {"step": 4, "kind": "ad", "text": "ሰላም", "pics": ["studio/uploads/a.jpg"], "scenes": [{"text": "ሰላም", "pic": 0}]}
    assert ucall(acc, "POST", "/studio/me/draft", t, {"draft": d})[0] == 200
    got = ucall(acc, "GET", "/studio/me/draft", t)[1]["draft"]
    assert got["kind"] == "ad" and got["step"] == 4 and "Signature" in got["pic_urls"][0] and got["saved"]
    other = token(acc, str(uuid.uuid4()), "e@test.com")
    assert ucall(acc, "GET", "/studio/me/draft", other)[1]["draft"] is None  # only mine
    bad = {**d, "pics": ["studio/users/x/profile.json"]}
    assert ucall(acc, "POST", "/studio/me/draft", t, {"draft": bad})[0] == 400
    assert ucall(acc, "POST", "/studio/me/draft", t, {"draft": {**d, "text": "x" * 400_000}})[0] == 400
    ucall(acc, "POST", "/studio/me/draft", t, {})  # "Start a new one": the old one is kept
    r = ucall(acc, "GET", "/studio/me/draft", t)[1]
    assert r["draft"] is None and r["previous"]["kind"] == "ad"
    r = ucall(acc, "POST", "/studio/me/draft", t, {"restore": True})[1]  # ↩️ bring it back
    assert r["draft"]["text"] == "ሰላም" and "Signature" in r["draft"]["pic_urls"][0]
    ucall(acc, "POST", "/studio/me/draft", t, {"keep": False})  # ordered: no copy kept
    assert ucall(acc, "GET", "/studio/me/draft", t)[1]["draft"] is None


def test_owner_login_can_upload_even_if_new(acc):
    # the owner logs in with a brand-new account (status "waiting"): uploads and orders must still work
    call(acc, "POST", "/studio/admin/team", {"email": "boss@test.com", "name": "Boss", "role": "owner"})
    t = token(acc, str(uuid.uuid4()), "boss@test.com", email_verified="true")
    code, r = ucall(acc, "POST", "/studio/uploads", t, {"type": "image/png"})
    assert code == 200, r
    w = token(acc, str(uuid.uuid4()), "new@test.com")
    code, r = ucall(acc, "POST", "/studio/uploads", w, {"type": "image/png"})
    assert code == 403 and "within 1 day" in r["error"]


def test_warm_up_gpu(acc, monkeypatch):
    import studio_api
    started = []
    monkeypatch.setattr(studio_api, "ensure_worker", lambda **k: started.append(1) or "starting")
    w = token(acc, str(uuid.uuid4()), "wait@test.com")
    assert ucall(acc, "POST", "/studio/warm", w, {})[0] == 403  # waiting accounts cannot start the GPU
    code, r = call(acc, "POST", "/studio/warm", {})
    assert code == 200 and r["worker"] == "starting" and started
    s3 = boto3.client("s3")
    until = json.loads(s3.get_object(Bucket="hehulab-voices-data", Key="studio/worker/warm.json")["Body"].read())["until"]
    assert time.time() + 8 * 60 < until < time.time() + 11 * 60


def test_ready_email_once(acc, monkeypatch):
    import studio_api
    mails = []
    monkeypatch.setattr(studio_api, "send_email", lambda to, subject, lines, button=None: mails.append((to, subject, button)) or True)
    t = token(acc, str(uuid.uuid4()), "maker@test.com", email_verified="true")
    s3 = boto3.client("s3")
    call(acc, "POST", "/studio/admin/customers", {"email": "maker@test.com", "status": "approved"})
    _, b = call(acc, "POST", "/studio/jobs", {"kind": "video", "style": "ad", "title": "Mesob ad",
                                             "scenes": [{"text": "ሰላም", "motion": False}]})
    job = json.loads(s3.get_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/job.json")["Body"].read())
    job["email"] = "maker@test.com"
    s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/job.json", Body=json.dumps(job).encode())
    assert studio_api.ready_emails() == []  # still in line: no email
    s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/jobs/{b['id']}/status.json",
                  Body=json.dumps({"status": "done", "outputs": []}).encode())
    assert studio_api.ready_emails() == ["ready:" + b["id"]]
    assert mails[0][0] == "maker@test.com" and "ready" in mails[0][1] and f"/studio/video/?id={b['id']}" in mails[0][2][1]
    assert studio_api.ready_emails() == []  # only once


def test_voices_owner_approves(acc):
    t = token(acc, str(uuid.uuid4()), "c@test.com", email_verified="true")
    ucall(acc, "GET", "/studio/me", t)
    assert call(acc, "POST", "/studio/admin/users", {"email": "c@test.com", "status": "approved"})[0] == 200
    ids = [v["id"] for v in ucall(acc, "GET", "/studio/voices", t)[1]["voices"]]
    assert {"hana", "zuri", "ayana"} <= set(ids) and "news_blend" not in ids  # hidden from customers
    assert "studio_same" not in ids  # 👩 Dec 21: the old voices are gone from the customer's list
    assert "news_blend" in [v["id"] for v in call(acc, "GET", "/studio/admin/voices")[1]["voices"]]
    body = {"kind": "voice", "text": "ሰላም", "voice": "news_blend"}
    assert ucall(acc, "POST", "/studio/jobs", t, body)[0] == 400
    assert call(acc, "POST", "/studio/jobs", body)[0] == 200  # the owner can test it
    r = call(acc, "POST", "/studio/admin/voices", {"id": "news_blend", "public": True, "name": "Studio News"})[1]
    assert next(v for v in r["voices"] if v["id"] == "news_blend")["public"]
    assert "news_blend" not in [v["id"] for v in ucall(acc, "GET", "/studio/voices", t)[1]["voices"]]  # retired: never listed
    assert ucall(acc, "POST", "/studio/jobs", t, body)[0] == 200  # …but still allowed (old videos keep their voice in edits)
    assert ucall(acc, "POST", "/studio/jobs", t, {"kind": "voice", "text": "ሰላም", "voice": "studio_same"})[0] == 200
    for v in ("studio_same", "studiolively_same", "news_blend", "hana", "zuri", "liban", "dawit", "omari"):
        call(acc, "POST", "/studio/admin/voices", {"id": v, "public": False})
    assert call(acc, "POST", "/studio/admin/voices", {"id": "ayana", "public": False})[0] == 400  # keep one on


def test_girl_voice_is_the_default(api):
    """👩 Dec 21 (Fik): Hana is the default voice; the customer picks the girl, the worker picks the style."""
    job = api.validate({"kind": "voice", "text": "ሰላም"})
    assert job["voice"] == "hana"


def test_ten_new_voices(acc, api):
    """🎙️ Dec 27 (Fik): 5 women + 5 men open only when their samples are there; then the six old ones leave the list (old films keep them in edits)."""
    import pytest
    ti = {"kind": "voice", "text": "ሰላም", "voice": "w1", "lang": "ti"}
    with pytest.raises(ValueError):
        api.validate(dict(ti))  # not switched on: the GPU has no card for her
    t = token(acc, str(uuid.uuid4()), "nv@test.com", email_verified="true")
    ucall(acc, "GET", "/studio/me", t)
    assert call(acc, "POST", "/studio/admin/users", {"email": "nv@test.com", "status": "approved"})[0] == 200
    assert "w1" not in [v["id"] for v in ucall(acc, "GET", "/studio/voices", t)[1]["voices"]] and "Hana" in api.voice_names()
    k = lambda i, *ls: {x: f"studio/voices/o/{x}_{i}.mp3" for x in ls}
    api._put(api.P + "config/new_voices.json", {"on": True, "samples": {"w1": k("w1", "ti", "ti_news", "am", "sw", "so", "en"), "m4": k("m4", "ti", "ti_news"), "bad": k("bad", "ti")}})
    try:
        rows = {v["id"]: v for v in ucall(acc, "GET", "/studio/voices", t)[1]["voices"]}
        assert list(rows) == ["w1", "m4"] and rows["w1"]["name"] == "Luwam" and rows["w1"]["sex"] == "f" and rows["m4"]["sex"] == "m"
        assert rows["m4"]["langs"] == ["ti"] and set(rows["w1"]["langs"]) == {"ti", "am", "sw", "so", "en"} and "ti_news_m4" in rows["m4"]["plays"]["ti_news"]
        mine = {v["id"]: v for v in call(acc, "GET", "/studio/admin/voices")[1]["voices"]}
        assert mine["hana"]["retired"] and not mine["w1"]["retired"] and "w2" not in mine
        assert api.validate(dict(ti))["voice"] == "w1" and api.validate({**ti, "voice": "hana"})["voice"] == "hana"  # an old film's edit
        assert api.validate({"kind": "voice", "text": "Hello", "lang": "en"})["voice"] == "w1"
        with pytest.raises(ValueError):
            api.validate({**ti, "voice": "m4", "text": "Hello", "lang": "en"})
        assert api.voice_names() == "women: Luwam; men: Yonas (Tigrinya only)"
        assert call(acc, "POST", "/studio/admin/voices", {"id": "m4", "public": False})[0] == 200
        assert call(acc, "POST", "/studio/admin/voices", {"id": "w1", "public": False})[0] == 400  # keep one that customers can really see
    finally:
        api._put(api.P + "config/new_voices.json", {"on": False})
        api._put(api.P + "config/voices.json", {"voices": []})


def test_series_is_price_only(api):
    """📺 'series' is on the price list, but a season is not ordered through /studio/quote (seasons page later)."""
    code, b = call(api, "POST", "/studio/quote", {"kind": "video", "style": "series", "scenes": [{"text": "ሰላም", "seconds": 30}]}, key=None)
    assert code == 400


def test_chain_waits_then_queues(api, monkeypatch):
    """🔗 Dec 13: 'when the Somali download is finished (and the GPU is off), queue Swahili download + training'."""
    s3 = boto3.client("s3")
    B = "hehulab-voices-data"
    put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o).encode())
    put("studio/jobs/A/status.json", {"status": "running"})
    put("studio/chain/A.json", {"after": "A", "fresh_gpu": True,
                                "jobs": [{"id": "B1", "kind": "dataset"}, {"id": "B2", "kind": "train"}]})
    started, running = [], [True]
    monkeypatch.setattr(api, "ensure_worker", lambda **k: started.append(1) or "starting")
    monkeypatch.setattr(api, "worker_running", lambda: running[0])
    assert api.run_chains() == []  # A still running
    put("studio/jobs/A/status.json", {"status": "done"})
    assert api.run_chains() == []  # A done, but the old GPU is still on
    running[0] = False
    assert api.run_chains() == ["chain:B1", "chain:B2"] and started == [1]
    keys = [o["Key"] for o in s3.list_objects_v2(Bucket=B, Prefix="studio/queue/")["Contents"]]
    assert keys == ["studio/queue/B1", "studio/queue/B2"]
    assert "Contents" not in s3.list_objects_v2(Bucket=B, Prefix="studio/chain/")  # used once
    assert api.run_chains() == []


def test_voice_speed_choice(api):
    """🎚️ Dec 13: faster voice = shorter = cheaper; odd values snap to 0.9 / 1.0 / 1.1 / 1.2."""
    t = "ሰላም " * 200
    normal = api.quote({"kind": "voice", "text": t})["seconds"]
    fast = api.quote({"kind": "voice", "text": t, "speed": 1.2})["seconds"]
    assert fast < normal and abs(fast * 1.2 - normal) < 1
    assert api.speed_of({"speed": 7}) == 1.2 and api.speed_of({"speed": "x"}) == 1.0


def test_animation_kind(api):
    """🎨 Dec 13: Animation, every scene moves, story or kids lesson."""
    scenes = [{"text": "ሓደ ግዜ", "prompt": "a goat dancing", "seconds": 30}] * 2  # 1 minute
    q = api.quote({"kind": "video", "style": "anim", "scenes": scenes})
    assert q["price_usd"] >= 5.0
    assert api.PRICES["anim"]["times"] == 2 and api.PRICES["anim"]["video_share"] == 1.0


def test_ai_music_plan(api):
    """🎼 Dec 13: 'make new music with AI' = one song for the whole video, also the intro/outro."""
    m = api.music_clean({"mode": "ai", "genre": "jazz", "idea": "warm  evening"}, 3, "movie", [], True)
    assert m["ai"] == {"genre": "jazz", "idea": "warm evening"} and m["sections"][0]["key"] == "@ai" and m["intro"]["key"] == "@ai"
    assert api.music_clean({"mode": "ai", "genre": "metal!"}, 2, "ad", [], False)["ai"]["genre"] == "calm"


def test_presenter_real_names(api):
    """Dec 14: the girls keep the names Fik gave them (not the language names)."""
    names = {x["id"]: x["name"] for x in api.presenters_cfg()}
    assert names == {"rodas": "Rodas", "bilen": "Lula", "tigre": "Amna", "kunama": "Nyra", "somali": "Hodan"}


def test_4k_costs_more(api):
    """📺 Dec 14: 4K costs more for every video kind (not voice): its real GPU minutes."""
    scenes = [{"text": "ሰላም " * 60, "seconds": 60}]
    hd = api.quote({"kind": "video", "style": "movie", "scenes": scenes})
    uhd = api.quote({"kind": "video", "style": "movie", "scenes": scenes, "quality": "4k"})
    assert uhd["quality"] == "4k" and hd["quality"] == "hd"
    assert uhd["list_price_usd"] >= hd["list_price_usd"]
    assert uhd["cost_usd"] > hd["cost_usd"]


def test_ai_writer_and_drawn_pictures(api, monkeypatch):
    """✍️🎨 Dec 15: idea → script in the language (Claude, key in SSM); scenes without a picture keep 'draw'."""
    import io
    sent = {}

    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass

    def fake(req, timeout=0):
        sent["body"] = json.loads(req.data)
        return R(json.dumps({"content": [{"type": "text", "text": '{"title": "ጥበበኛ ጤል", "scenes": ['
              '{"text": "ሓንቲ ጤል ነበረት።", "draw": "a goat on a hill"}, {"text": "ተመልሰት።", "draw": "a goat at home"}]}'}]}).encode())
    monkeypatch.setattr(api.urllib.request, "urlopen", fake)
    monkeypatch.setattr(api, "secret", lambda n: "sk-ant-test")
    monkeypatch.setattr(api, "WRITER_VIA", "anthropic")  # (the direct key only)
    r = api.write_script({"idea": "a clever goat", "kind": "anim", "lang": "ti", "minutes": 0.5}, {"sub": "u1", "admin": False})
    assert r["title"] == "ጥበበኛ ጤል" and len(r["scenes"]) == 2 and r["scenes"][0]["draw"] == "a goat on a hill"
    assert "Tigrinya" in sent["body"]["messages"][0]["content"] and sent["body"]["model"] == api.WRITER_MODEL
    q = api.quote({"kind": "video", "style": "movie", "scenes": [{"text": "x " * 40, "draw": "a camel", "seconds": 10}]})
    assert q["price_usd"] > 0
    assert "en" in api.LANGS_READY


def test_ai_writer_through_bedrock(api, monkeypatch):
    """✍️ Dec 15: Claude through Amazon Bedrock (AWS bill, no key); if Bedrock fails, the Anthropic key is the back-up."""
    import io
    seen = {}

    class BR:
        def invoke_model(self, modelId, body):
            seen["model"], seen["body"] = modelId, json.loads(body)
            return {"body": io.BytesIO(json.dumps({"content": [{"type": "text", "text":
                    '{"title": "T", "scenes": [{"text": "ሰላም።", "draw": "a hill"}]}'}]}).encode())}

    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda name, **k: BR() if name == "bedrock-runtime" else real(name, **k))
    monkeypatch.setattr(api, "WRITER_VIA", "auto")
    monkeypatch.setattr(api, "_claude_workspace", lambda: "")  # Claude on AWS not set up → Bedrock
    r = api.write_script({"idea": "hello", "kind": "movie", "lang": "ti", "minutes": 0.5}, {"sub": "u2", "admin": False})
    assert r["scenes"][0]["text"] == "ሰላም።" and seen["model"] == api.BEDROCK_MODEL
    assert seen["body"]["anthropic_version"] == "bedrock-2023-05-31"


def test_ai_writer_claude_on_aws(api, monkeypatch):
    """✍️ Dec 15: Claude Platform on AWS first — SigV4-signed with the server's role + the workspace header."""
    import io
    seen = {}

    class R(io.BytesIO):
        def __enter__(self): return self
        def __exit__(self, *a): pass

    def fake(req, timeout=0):
        seen["url"], seen["h"] = req.full_url, {k.lower(): v for k, v in req.header_items()}
        return R(json.dumps({"content": [{"type": "text", "text": '{"title": "T", "scenes": [{"text": "x", "draw": "y"}]}'}]}).encode())
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIATEST"); monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "s")
    monkeypatch.setattr(api.urllib.request, "urlopen", fake)
    monkeypatch.setattr(api, "WRITER_VIA", "auto")
    monkeypatch.setattr(api, "_claude_workspace", lambda: "wrkspc_1")
    r = api.write_script({"idea": "a happy camel story", "kind": "movie", "lang": "en", "minutes": 0.5}, {"sub": "u3", "admin": False})
    assert r["scenes"][0]["text"] == "x" and "aws-external-anthropic.us-east-1.api.aws" in seen["url"]
    assert seen["h"]["anthropic-workspace-id"] == "wrkspc_1" and seen["h"]["authorization"].startswith("AWS4-HMAC-SHA256")


def test_ai_writer_chat(api, monkeypatch):
    """💬 Dec 15: talk with the AI writer like Claude; a finished script comes back next to the reply."""
    seen = {}

    def fake(prompt, max_tokens, system="", messages=None, **k):
        seen["system"], seen["messages"] = system, messages
        return ('Great idea! Here it is.\n<script>{"title": "ገመል", "scenes": [{"text": "ሓደ ገመል ነበረ።", "draw": "a camel"}]}</script>')
    monkeypatch.setattr(api, "_claude_text", fake)
    r = api.write_script({"mode": "chat", "lang": "ti", "kind": "movie", "series": True, "messages": [
        {"role": "assistant", "content": "Hi!"}, {"role": "user", "content": "a lost camel"},
        {"role": "assistant", "content": "Funny or sad?"}, {"role": "user", "content": "funny, write it"}]}, {"sub": "u4", "admin": False})
    assert r["reply"] == "Great idea! Here it is." and r["script"]["scenes"][0]["draw"] == "a camel"
    assert seen["messages"][0]["role"] == "user" and seen["messages"][-1]["content"] == "funny, write it"
    assert "Tigrinya" in seen["system"] and "episode of a series" in seen["system"]
    monkeypatch.setattr(api, "_claude_text", lambda *a, **k: "Do you want it funny or sad?")
    r = api.write_script({"mode": "chat", "lang": "so", "kind": "ad", "messages": [{"role": "user", "content": "shop ad"}]}, {"sub": "u4", "admin": False})
    assert r["script"] is None and "funny" in r["reply"]


def test_plans_credit_and_access(api, monkeypatch):
    """⭐ Dec 15: a plan opens only what was bought; Creator credit pays for videos; Stripe tells us each month."""
    assert api.opens({"plan": "education"}, "education") and not api.opens({"plan": "education"}, "studio")
    assert api.opens({"plan": "both"}, "studio") and not api.opens({}, "education")
    prof = api.set_plan("u9", "creator", subscription="sub_1", note="bought")
    assert prof["plan"] == "creator"
    prof = api.set_plan("u9", "creator", credit_add=api.plan_cfg()["creator"]["credit"])
    assert prof["credit_usd"] == 18.0
    prof = api.set_plan("u9", "", note="cancelled")
    assert prof["plan"] == "" and prof["credit_usd"] == 18.0  # credit stays after cancelling
    assert api.plan_cfg()["both"]["usd"] < api.plan_cfg()["education"]["usd"] + api.plan_cfg()["creator"]["usd"]


def test_edit_my_video_prices_only_changes(api):
    """✏️ Dec 15: an edit of a finished video pays only for the new / changed scenes (at least $1)."""
    sc = lambda t: {"text": t, "image": None, "draw": "a hill", "motion": False, "seconds": 5}
    base = api.validate({"kind": "video", "style": "movie", "voice": "studio_same", "scenes": [sc("ሓደ።"), sc("ክልተ።"), sc("ሰለስተ።")]})
    base.update({"owner": "u5"})
    api._put(f"{api.P}jobs/1215-120000-abcdef/job.json", base)
    api._put(f"{api.P}jobs/1215-120000-abcdef/status.json", {"status": "done"})
    api._put(f"{api.P}jobs/1215-120000-abcdef/segs/index.json", {"pieces": []})
    edit = api.validate({"kind": "video", "style": "movie", "voice": "studio_same", "base": "1215-120000-abcdef",
                         "scenes": [sc("ሓደ።"), sc("ዝተቐየረ።"), sc("ሓድሽ።"), sc("ሰለስተ።")]})
    assert edit["base"] == "1215-120000-abcdef"
    _, changed = api.edit_check(edit, {"sub": "u5", "admin": False})
    assert changed == [1, 2]
    assert api.edit_changes({**edit, "voice": "other"}, base) == [0, 1, 2, 3]  # another voice: all scenes again
    try:
        api.edit_check(edit, {"sub": "someone-else", "admin": False})
        assert False
    except ValueError:
        pass
    q = api.quote({**edit, "scenes": [edit["scenes"][i] for i in changed]}, minimum=api.EDIT_MINIMUM)
    assert q["price_usd"] < api.MINIMUM and q["price_usd"] >= api.EDIT_MINIMUM


def test_music_folders_outro_and_suspense(api):
    """🎵 Dec 17: own Outro / News intro / News outro folders; dark scenes get the suspense folder."""
    idx = {"tracks": [{"id": "a", "key": "k/a.mp3", "title": "Open", "folders": ["intro"]},
                      {"id": "b", "key": "k/b.mp3", "title": "End", "folders": ["outro"]},
                      {"id": "c", "key": "k/c.mp3", "title": "Dark", "folders": ["movie_suspense"]},
                      {"id": "d", "key": "k/d.mp3", "title": "NewsOpen", "folders": ["news_intro"]}]}
    api._put(api.P + api.MUSIC_INDEX, idx)
    scenes = [{"text": "ኤርምያስ ኣብቲ ጸልማት ዒላ ፈሪሑ ነበረ።", "seconds": 30}]
    plan = api.music_auto("movie", scenes, with_ends=True, seed="x")
    assert plan["intro"]["id"] == "a" and plan["outro"]["id"] == "b"
    assert plan["sections"][0]["mood"] == "suspense" and plan["sections"][0]["id"] == "c"
    news = api.music_auto("news", [{"text": "ዜና", "seconds": 30}], with_ends=True, seed="x")
    assert news["intro"]["id"] == "d"


def test_moment_music_from_its_folder(api, monkeypatch):
    """⚡ Dec 17: scenes marked as a moment get a song from the ⚡ Special moments folder."""
    monkeypatch.setattr(api, "music_index", lambda: {"tracks": [
        {"id": "a", "key": "k/a", "title": "Calm", "folders": ["movie_calm"]},
        {"id": "z", "key": "k/z", "title": "Zap", "folders": ["moments"]}]})
    got = api.music_moments([{"text": "x"}, {"text": "y", "moment": True}])
    assert [(m["at"], m["id"]) for m in got] == [(1, "z")]


def test_fast_is_on_with_more_gpus(api):
    """🚀 Dec 19: AWS approved 4 machines — Fast is on again (+15%, first in line, its own machine)."""
    scenes = [{"text": "ሓደ ግዜ", "prompt": "a camel walking", "seconds": 30}] * 20
    _, std = call(api, "POST", "/studio/quote", {"kind": "video", "style": "movie", "scenes": scenes}, key=None)
    _, fast = call(api, "POST", "/studio/quote", {"kind": "video", "style": "movie", "scenes": scenes, "delivery": "fast"}, key=None)
    assert fast["price_usd"] > std["price_usd"] and fast["delivery"] == "fast"


def test_picture_previews_lock_characters(api, monkeypatch):
    """🎨 Dec 17: describe (with our word list) -> character cards first -> every scene drawn FROM the cards."""
    import base64 as b64
    png = b64.b64encode(b"\x89PNG fake").decode()
    seen = {"edits": [], "chat": None}

    def fake_openai(path, payload=None, files=None, timeout=0):
        if path == "/v1/models":
            return {"data": [{"id": "gpt-5.5"}, {"id": "gpt-image-2.6-flare"}]}
        if path == "/v1/chat/completions":
            seen["chat"] = payload
            return {"choices": [{"message": {"content": json.dumps({
                "characters": [{"id": "c1", "name": "Ruby", "look": "a small brown rabbit"}],
                "scenes": [{"draw": "Ruby hops", "who": ["c1"]}, {"draw": "A storm", "who": []}],
                "opening": "A forest", "closing": "A rainbow", "lesson": "ንተሓጋገዝ", "moment": 2})}}]}
        if path == "/v1/images/edits":
            seen["edits"].append(len(files))
        return {"data": [{"b64_json": png}]}
    monkeypatch.setattr(api, "_openai", fake_openai)
    monkeypatch.setattr(api, "secret", lambda n: "sk-test")

    class FakeLambda:
        def invoke(self, FunctionName, InvocationType, Payload):
            api.preview_task(json.loads(Payload)["hehu_preview"])
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: FakeLambda() if svc == "lambda" else real(svc, **kw))

    code, b = call(api, "POST", "/studio/preview", {"title": "ማንቲለ", "lang": "ti", "kind": "anim", "bookends": True,
                                                   "scenes": ["ሩቢ ማንቲለ ትዘልል።", "ህቦብላ መጸ።"]})
    assert code == 200, b
    assert "ማንቲለ = hare / rabbit" in seen["chat"]["messages"][0]["content"]  # our word list goes with every story
    pid = b["id"]
    code, v = call(api, "GET", f"/studio/preview/{pid}")  # characters done -> this poll starts the scenes
    code, v = call(api, "GET", f"/studio/preview/{pid}")
    assert v["characters"][0]["status"] == "done" and all(s["status"] == "done" for s in v["scenes"])
    assert v["opening"]["status"] == "done" and v["moment"] == 1 and v["lesson"] == "ንተሓጋገዝ"
    assert seen["edits"] and seen["edits"][0] == 1  # scene 1 was drawn FROM Ruby's card
    assert v["scenes"][0]["key"].startswith("studio/uploads/prev-")  # usable as the video's picture
    code, r = call(api, "POST", f"/studio/preview/{pid}/redraw", {"item": "pic_1", "draw": "A big storm at night"})
    code, v = call(api, "GET", f"/studio/preview/{pid}")
    assert v["scenes"][1]["redraws_left"] == 2 and v["scenes"][1]["draw"] == "A big storm at night"


def test_owner_examples_upload_and_remove(api):
    """⭐ Dec 17: the owner uploads / changes / removes the example video of any card (incl. animation and series)."""
    code, r = call(api, "POST", "/studio/admin/samples", {"action": "upload", "kind": "anim"})
    assert code == 200 and "upload_url" in r and r["content_type"] == "video/mp4"
    api.s3.put_object(Bucket=api.BUCKET, Key="studio/samples/anim.en.mp4", Body=b"mp4")  # (English when no language is said)
    code, r = call(api, "POST", "/studio/admin/samples", {"action": "uploaded", "kind": "anim", "title": "The Rabbit"})
    assert code == 200 and r["samples"]["anim"]["title"] == "The Rabbit"
    code, r = call(api, "GET", "/studio/samples", key=None)
    assert "anim" in r["samples"]
    code, r = call(api, "POST", "/studio/admin/samples", {"action": "remove", "kind": "anim"})
    assert code == 200 and "anim" not in r["samples"]


def test_previews_draw_a_few_at_a_time(api, monkeypatch):
    """🎨 Dec 17 (Ebed-Melech = 132 scenes): only PREVIEW_AT_ONCE pictures are asked from OpenAI at the same time."""
    started = []

    class SlowLambda:  # background runs that have not finished yet
        def invoke(self, FunctionName, InvocationType, Payload):
            started.append(json.loads(Payload)["hehu_preview"]["item"])
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: SlowLambda() if svc == "lambda" else real(svc, **kw))
    code, b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": "movie", "scenes": [f"ሰላም {i}" for i in range(20)]})
    pid = b["id"]
    st = api._get(api._pv(pid, "state.json"))
    api._put(api._pv(pid, "state.json"), {**st, "stage": "drawing", "plan": {"characters": [], "opening": "", "closing": "",
             "lesson": "", "moment": None, "scenes": [{"draw": f"scene {i}", "who": []} for i in range(20)]}})
    call(api, "GET", f"/studio/preview/{pid}")
    call(api, "GET", f"/studio/preview/{pid}")
    assert len([x for x in started if x.startswith("pic_")]) == api.PREVIEW_AT_ONCE


def test_music_follows_the_story_in_short_videos(api, monkeypatch):
    """🎵 Dec 17 (rabbit video had ONE song): short strong scenes get their own cue; cartoons use action/sad folders."""
    monkeypatch.setattr(api, "music_index", lambda: {"tracks": [
        {"id": f"{f}{i}", "key": f"k/{f}{i}", "title": f"{f}-{i}", "folders": [f]} for f in api.FOLDERS for i in range(2)]})
    sc = [{"text": "ሩቢ ብሓጎስ ትዘልል ነበረት።", "seconds": 5}, {"text": "ሩቢ ብቕልጡፍ ጎየየት።", "seconds": 5},
          {"text": "ዑፍ ትበኪ ነበረት።", "seconds": 5, "mood": "sad"}, {"text": "ሩቢ ብሓጎስ ትዘልል ነበረት።", "seconds": 5, "moment": True}]
    plan = api.music_auto("anim", sc, True)
    cues = api.music_cues("anim", sc, plan["sections"])
    got = {(c["at"], c["mood"]): c["title"] for c in cues}
    assert got[(1, "action")].startswith("movie_action")  # Ruby running = action music
    assert all(c["at"] != 3 for c in cues)  # the creator's ⚡ moment keeps its own song
    clean = api.music_clean({"mode": "auto"}, len(sc), "anim", sc, True)
    assert {1, 3} <= {m["at"] for m in clean["moments"]}


def test_music_picks_by_feel(api, monkeypatch):
    """🎵 Dec 17: ads get the soft song, action gets the energetic drum song — even when both are in the folder."""
    tr = [{"id": "rock", "key": "k/r", "title": "Rock", "folders": ["ad", "movie_action"], "feel": "energetic", "drums": True},
          {"id": "soft", "key": "k/s", "title": "Soft", "folders": ["ad", "movie_action"], "feel": "soft", "drums": False}]
    for seed in "abcdefgh":
        assert api._choose(tr, "ad", seed)["id"] == "soft"
        assert api._choose(tr, "movie_action", seed)["id"] == "rock"
    monkeypatch.setattr(api, "music_index", lambda: {"tracks": tr})
    saved = {}
    monkeypatch.setattr(api, "_put", lambda k, v: saved.update(v))
    api.music_save({"id": "rock", "feel": "medium", "drums": False})
    assert [t for t in saved["tracks"] if t["id"] == "rock"][0]["feel_by"] == "owner"


def test_long_story_gets_few_cues(api, monkeypatch):
    """🎵 Dec 17 (Ebed-Melech): a 9-minute story must not switch songs every few seconds."""
    monkeypatch.setattr(api, "music_index", lambda: {"tracks": [
        {"id": f"{f}{i}", "key": f"k/{f}{i}", "title": f"{f}-{i}", "folders": [f]} for f in api.FOLDERS for i in range(2)]})
    moods = ["calm", "action", "calm", "suspense", "calm", "sad"] * 22  # 132 scenes, a strong mood every other scene
    sc = [{"text": "ሰላም", "seconds": 4, "mood": m} for m in moods]
    plan = api.music_auto("movie", sc, True)
    cues = api.music_cues("movie", sc, plan["sections"])
    assert 1 <= len(cues) <= 132 * 4 // 60
    assert all(c["mood"] != "sad" for c in cues if all(s.get("mood") != "happy" for s in plan["sections"]))


def test_preview_ignores_a_bad_picture_style(api, monkeypatch):
    """🐞 Dec 18 (Ebed-Melech draft): an old draft sent the brand ("Your look" dict) as the picture style → 500. Never crash."""
    class SlowLambda:
        def invoke(self, FunctionName, InvocationType, Payload):
            pass
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: SlowLambda() if svc == "lambda" else real(svc, **kw))
    code, b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": "movie", "look": {"voice": "x"}, "scenes": ["ሰላም"]})
    assert code == 200
    assert api._get(api._pv(b["id"], "state.json"))["style"] == "photo"
    code, g = call(api, "GET", f"/studio/preview/{b['id']}")
    assert code == 200 and "look" in g


def test_find_my_latest_pictures(api, monkeypatch):
    """🐞 Dec 18: a draft that lost its pvId finds its picture set again by title (never draws it again)."""
    class SlowLambda:
        def invoke(self, FunctionName, InvocationType, Payload):
            pass
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: SlowLambda() if svc == "lambda" else real(svc, **kw))
    code, b = call(api, "POST", "/studio/preview", {"title": "ኣቤድሜሌክ", "lang": "ti", "kind": "movie", "scenes": ["ሰላም"]})
    st = api._get(api._pv(b["id"], "state.json"))
    api._put(api._pv(b["id"], "state.json"), {**st, "stage": "drawing", "plan": {"characters": [], "scenes": [{"draw": "x", "who": []}]}})
    code, f = call(api, "GET", "/studio/preview/latest", None, query={"title": "ኣቤድሜሌክ"}) if "query" in call.__code__.co_varnames else (None, None)
    if code is not None:
        assert code == 200 and f["id"] == b["id"] and f["texts"] == ["ሰላም"]
    assert api.preview_latest("ኣቤድሜሌክ", {"sub": st["owner"]})["statusCode"] == 200
    assert api.preview_latest("other", {"sub": st["owner"]})["statusCode"] == 404


def test_fix_the_picture_in_any_language(api, monkeypatch):
    """🔄 Dec 18: "what's wrong?" → the AI rewrites the hidden picture words, then only that picture is drawn again."""
    class SlowLambda:
        def invoke(self, FunctionName, InvocationType, Payload):
            pass
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: SlowLambda() if svc == "lambda" else real(svc, **kw))
    code, b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": "movie", "scenes": ["ጸልማት ነበረ።"]})
    st = api._get(api._pv(b["id"], "state.json"))
    api._put(api._pv(b["id"], "state.json"), {**st, "stage": "drawing", "plan": {"characters": [], "scenes": [{"draw": "a man in a sunny cell", "who": []}]}})
    monkeypatch.setattr(api, "fix_words", lambda draw, fix, text="": "a man in a dark cell at night")
    code, r = call(api, "POST", f"/studio/preview/{b['id']}/redraw", {"item": "pic_0", "fix": "ጸልማት ክኸውን ኣለዎ"})
    assert code == 200 and r["draw"] == "a man in a dark cell at night"
    assert api._get(api._pv(b["id"], "state.json"))["plan"]["scenes"][0]["draw"] == "a man in a dark cell at night"


def test_fix_words_falls_back_to_the_customers_words(api, monkeypatch):
    monkeypatch.setattr(api, "_openai", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("busy")))
    assert api.fix_words("a sunny cell", "make it dark").endswith("Change: make it dark")


def test_every_drawn_picture_is_paid(api, monkeypatch):
    """🔄 Dec 18: redraws and "Draw all again" count — the price uses every picture drawn in the video's picture sets."""
    monkeypatch.setattr(api, "preview_drawn", lambda pid: 7)
    job = {"kind": "video", "style": "movie", "scenes": [{"text": "ሰላም", "seconds": 5, "draw": "a cat"}],
           "pv_ids": ["1218-080000-abcdef", "1218-090000-abcdef"]}
    assert api.quote(job)["pictures"] == 14
    assert api.quote({**job, "pv_ids": []})["pictures"] == 1


def test_stories_never_get_news_songs(api, monkeypatch):
    tracks = [{"id": "n", "key": "k/n", "title": "News Room", "folders": ["docu", "news"]},
              {"id": "d", "key": "k/d", "title": "Calm", "folders": ["docu"]}]
    for seed in range(10):
        assert api._choose(tracks, "docu", str(seed))["id"] == "d"
    assert api._choose(tracks, "news", "1")["id"] == "n"


def test_failed_pictures_try_again_free(api, monkeypatch):
    """🔁 Dec 18: OpenAI credit ran out mid-set → failed pictures can be drawn again, free, and aren't counted."""
    sent = []

    class L:
        def invoke(self, FunctionName, InvocationType, Payload):
            sent.append(json.loads(Payload))
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: L() if svc == "lambda" else real(svc, **kw))
    code, b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": "movie", "scenes": ["ሀ", "ለ"]})
    pid = b["id"]
    st = api._get(api._pv(pid, "state.json"))
    api._put(api._pv(pid, "state.json"), {**st, "stage": "drawing", "plan": {"characters": [], "scenes": [{"draw": "a", "who": []}, {"draw": "b", "who": []}]}})
    for it in ("pic_0", "pic_1"):
        api._claim(api._pv(pid, f"claims/{it}-0"))
    api._put(api._pv(pid, "items/pic_0.json"), {"status": "done", "key": "k", "try": 0})
    api._put(api._pv(pid, "items/pic_1.json"), {"status": "failed", "try": 0})
    assert api.preview_drawn(pid) == 1
    code, r = call(api, "POST", f"/studio/preview/{pid}/retry", {})
    assert code == 200 and r["again"] == 1 and sent[-1]["hehu_preview"]["item"] == "pic_1"
    assert api._get(api._pv(pid, "items/pic_1.json"))["status"] == "drawing"


def test_camera_moves_points_and_dates_are_kept(api):
    """🎥📝 Dec 18: a scene's camera move, on-screen points and date reach the worker; bad values are dropped."""
    job = api.validate({"kind": "video", "style": "docu", "voice": "studio_same", "scenes": [
        {"text": "ሀ", "seconds": 5, "motion": False, "draw": "a hill", "move": "birdseye", "points": ["Born 1990", " ", 7, "Moved to Asmara"], "date": "May 23, 1998"},
        {"text": "ለ", "seconds": 5, "motion": False, "draw": "a hill", "move": "spin"}]})
    a, b = job["scenes"]
    assert a["move"] == "birdseye" and a["points"] == ["Born 1990", "Moved to Asmara"] and a["date"] == "May 23, 1998"
    assert b["move"] is None and b["points"] == [] and b["date"] == ""


def test_old_music_lists_lose_news_songs(api, monkeypatch):
    """🎵 Dec 18 (Ebed-Melech): a saved list with a news song in a story's intro gets another song."""
    tracks = [{"id": "n", "key": "k/n", "title": "News Room", "folders": ["intro", "news_intro"]},
              {"id": "i", "key": "k/i", "title": "Soft intro", "folders": ["intro"]},
              {"id": "c", "key": "k/c", "title": "Calm", "folders": ["movie_calm"]}]
    monkeypatch.setattr(api, "music_index", lambda: {"tracks": tracks})
    plan = api.no_news_songs({"intro": {"id": "n", "key": "k/n", "title": "News Room"}, "outro": None,
                              "sections": [{"from": 0, "to": 0, "mood": "", "id": "c", "key": "k/c", "title": "Calm"}]},
                             "movie", [{"text": "ሀ", "seconds": 5}], True, "s")
    assert plan["intro"]["id"] == "i" and plan["sections"][0]["id"] == "c"


def test_scene_list_with_times(api):
    """🎞️ Dec 18: the video page shows which scene is playing — opening card, story scenes, ending card, with start times."""
    jid = "1218-175828-6e7fc5"
    job = {"kind": "video", "style": "movie", "opening": {"big": "ኣቤድሜሌክ"}, "closing": {"big": "The End"},
           "scenes": [{"text": "ሓደ ክልተ ሰለስተ"}, {"text": "ኣርባዕተ"}]}
    api._put(f"studio/jobs/{jid}/segs/index.json", {"pieces": [{"dur": 8}, {"dur": 5.5}, {"dur": 4}, {"dur": 8}]})
    lst = api.scene_list(jid, job)
    assert [(x["n"], x["at"], x["card"]) for x in lst] == [(None, 0, "title"), (1, 8, None), (2, 13.5, None), (None, 17.5, "end")]
    assert lst[1]["text"] == "ሓደ ክልተ ሰለስተ"


def test_three_songs_only(api):
    """🎵 Dec 18 (Fik): "only three songs" — the songs that play longest stay, the others take the song before them."""
    sec = lambda a, b, i: {"from": a, "to": b, "mood": "", "id": i, "key": "k/" + i, "title": i}
    out = api.limit_songs([sec(0, 9, "a"), sec(10, 11, "b"), sec(12, 30, "c"), sec(31, 32, "d"), sec(33, 50, "e")], 3)
    assert [(x["from"], x["to"], x["id"]) for x in out] == [(0, 11, "a"), (12, 32, "c"), (33, 50, "e")]


def test_season_theme_song_is_reused(api, monkeypatch):
    """📺 Dec 18 (Fik): one AI theme song for the whole season — the first episode makes it, the next ones reuse it."""
    monkeypatch.setattr(api, "story_music_idea", lambda scenes, genre: "slow, hopeful, oud and strings")
    job = {"kind": "video", "style": "movie", "voice": "studio_same", "title": "Ep 1",
           "music": {"mode": "ai", "genre": "biblical", "season": "Prophets season 1"},
           "scenes": [{"text": "ሀ", "seconds": 5, "motion": False, "draw": "a hill"}]}
    code, b = call(api, "POST", "/studio/jobs", job)
    assert code == 200, b
    j1 = api._get(f"studio/jobs/{b['id']}/job.json")
    assert j1["music"]["ai"]["idea"] == "slow, hopeful, oud and strings" and j1["music"]["ai"]["theme_to"]
    api._put("studio/jobs/x/out/music.mp3", {"fake": 1})
    api._put(j1["music"]["ai"]["theme_to"], {"key": "studio/jobs/x/out/music.mp3"})
    code, b2 = call(api, "POST", "/studio/jobs", {**job, "title": "Ep 2"})
    j2 = api._get(f"studio/jobs/{b2['id']}/job.json")
    assert j2["music"]["ai"] is None and j2["music"]["sections"][0]["key"] == "studio/jobs/x/out/music.mp3"


def test_fix_any_picture(api, monkeypatch):
    """🔄 Dec 18 (Fik): fix a picture of a finished video inside HehuLab — drawn from the picture itself, in the background."""
    sent = []

    class L:
        def invoke(self, FunctionName, InvocationType, Payload):
            sent.append(json.loads(Payload))
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: L() if svc == "lambda" else real(svc, **kw))
    api.s3.put_object(Bucket=api.BUCKET, Key="studio/uploads/a.png", Body=b"png")
    code, r = call(api, "POST", "/studio/picture/fix", {"key": "studio/uploads/a.png", "fix": "ጸልማት ክኸውን ኣለዎ", "style": "bible"})
    assert code == 200 and sent[-1] == {"hehu_fix": {"id": r["id"]}}
    monkeypatch.setattr(api, "fix_words", lambda d, f, t="": "make it night")
    monkeypatch.setattr(api, "draw_one", lambda p, s, refs=(), jobs=None: b"newpng")
    api.handler(sent[-1])
    code, g = call(api, "GET", f"/studio/picture/fix/{r['id']}")
    assert g["status"] == "done" and g["key"] == f"studio/uploads/fix-{r['id']}.png"
    assert call(api, "POST", "/studio/picture/fix", {"key": "studio/jobs/x.png", "fix": "x"})[0] == 400
    q = api.quote({"kind": "video", "style": "movie", "scenes": [{"text": "ሀ", "seconds": 5, "image": g["key"]}]})
    assert q["pictures"] == 0  # fixes are free for the customer (we pay ~$0.05; 40 a day)


def test_samples_first_then_the_rest(api, monkeypatch):
    """✅ Dec 18 (Fik: "customers shouldn't redo everything"): only the characters + 6 sample scenes are drawn until
    the customer approves; then the rest."""
    kicked = []
    monkeypatch.setattr(api, "_kick", lambda pid, item, attempt=0: kicked.append(item))

    class L:
        def invoke(self, **k):
            pass
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: L() if svc == "lambda" else real(svc, **kw))
    code, b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": "movie", "scenes": [f"ሀ {i}" for i in range(20)]})
    pid = b["id"]
    st = api._get(api._pv(pid, "state.json"))
    assert st["approved"] is False
    api._put(api._pv(pid, "state.json"), {**st, "stage": "drawing", "plan": {"characters": [], "scenes": [{"draw": "a", "who": []}] * 20}})
    monkeypatch.setattr(api, "PREVIEW_AT_ONCE", 50)
    code, g = call(api, "GET", f"/studio/preview/{pid}")
    assert sorted(kicked) == sorted(f"pic_{i}" for i in api.sample_scenes(20, [])) and len(kicked) == 6
    assert call(api, "POST", f"/studio/preview/{pid}/approve", {})[0] == 200
    kicked.clear()
    call(api, "GET", f"/studio/preview/{pid}")
    assert len(kicked) == 20  # (the test's items were never written, so all are started)


def test_reference_pictures_get_numbered_jobs(api, monkeypatch):
    sent = {}
    monkeypatch.setattr(api, "_openai", lambda path, body, files=None, **k: sent.update(body=body) or {"data": [{"b64_json": base64.b64encode(b"x").decode()}]})
    api.draw_one("Jeremiah in the pit", "bible", [b"a", b"b"], ["the LOOK only", "Jeremiah (keep this exact person)"])
    assert "Image 1 = the LOOK only. Image 2 = Jeremiah (keep this exact person)." in sent["body"]["prompt"]


def test_check_all_pictures(api, monkeypatch):
    """🔍 Dec 19 (Fik): one button checks every picture against its scene and lists the ones that don't fit."""
    sent = []

    class L:
        def invoke(self, FunctionName, InvocationType, Payload):
            sent.append(json.loads(Payload))
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: L() if svc == "lambda" else real(svc, **kw))
    for k in range(3):
        api.s3.put_object(Bucket=api.BUCKET, Key=f"studio/uploads/s{k}.png", Body=b"png")
    monkeypatch.setattr(api, "check_picture", lambda png, text, draw: (False, "Jeremiah must be inside the pit") if "pit" in text else (True, ""))
    items = [{"n": 60, "key": "studio/uploads/s0.png", "text": "calm"}, {"n": 61, "key": "studio/uploads/s1.png", "text": "in the pit"},
             {"n": 62, "key": "studio/uploads/s2.png", "text": "calm"}]
    code, r = call(api, "POST", "/studio/picture/check", {"items": items})
    assert code == 200 and r["total"] == 3 and len(sent) == 3
    for e in sent:
        api.handler(e)
    code, g = call(api, "GET", f"/studio/picture/check/{r['id']}")
    assert g["done"] and g["problems"] == [{"n": 61, "why": "Jeremiah must be inside the pit"}]


def test_news_named_songs_stay_out_of_stories(api):
    tracks = [{"id": "n", "key": "k/n", "title": "News Room News", "folders": ["intro", "docu"]},
              {"id": "i", "key": "k/i", "title": "Calm intro", "folders": ["intro"]}]
    for seed in range(8):
        assert api._choose(tracks, "intro", str(seed))["id"] == "i"


def test_draw_new_from_the_story(api, monkeypatch):
    sent = []

    class L:
        def invoke(self, FunctionName, InvocationType, Payload):
            sent.append(json.loads(Payload))
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: L() if svc == "lambda" else real(svc, **kw))
    api.s3.put_object(Bucket=api.BUCKET, Key="studio/uploads/k.png", Body=b"png")
    code, r = call(api, "POST", "/studio/picture/fix", {"key": "studio/uploads/k.png", "fix": "Jeremiah alone with a scroll", "fresh": True})
    got = {}
    monkeypatch.setattr(api, "fix_words", lambda d, f, t="": "Jeremiah alone with a scroll")
    monkeypatch.setattr(api, "draw_one", lambda p, s, refs=(), jobs=None: got.update(refs=list(refs), p=p) or b"new")
    api.handler(sent[-1])
    assert got["refs"] == [] and "Jeremiah" in got["p"]
    code, l = call(api, "POST", "/studio/uploads/links", {"keys": ["studio/uploads/k.png", "studio/jobs/x"]})
    assert list(l["links"]) == ["studio/uploads/k.png"]


def test_failed_video_try_again(api, monkeypatch):
    """🔁 Dec 19: a failed video starts again with the same order and no new payment (3 tries)."""
    started = []
    monkeypatch.setattr(api, "start_job", lambda jid, q: started.append(jid) or "w")
    code, me = call(api, "GET", "/studio/me")
    jid = "1219-171517-2e2db2"
    api._put(f"studio/jobs/{jid}/job.json", {"id": jid, "owner": me.get("sub") or me.get("id") or "test-user", "quote": {"price_usd": 5}})
    api._put(f"studio/jobs/{jid}/status.json", {"status": "failed"})
    job = api._get(f"studio/jobs/{jid}/job.json")
    owner = job["owner"]
    r = api.job_again(jid, {"sub": owner, "admin": False})
    assert r["statusCode"] == 200 and started == [jid]
    assert api._get(f"studio/jobs/{jid}/status.json")["status"] == "queued"
    assert api.job_again(jid, {"sub": owner, "admin": False})["statusCode"] == 400  # not failed any more


def test_screen_graphics_clean_and_suggest(api, monkeypatch):
    """📊 Dec 19: graphics are checked, written by the AI in the narration's language, and missing numbers are asked."""
    assert api.gfx_clean({"type": "count", "from": "1,000,000", "to": 2000000, "label": "ሰባት"})["to"] == 2000000
    assert api.gfx_clean({"type": "bar", "bars": [{"label": "a", "value": 1}]}) is None  # a chart needs 2 bars
    assert api.gfx_clean({"type": "nope"}) is None
    assert api.gfx_look_clean({"theme": "custom", "colors": ["#ff0000", "red"], "side": "left"}) == {"theme": "custom", "colors": ["#ff0000"], "side": "left", "glass": "medium", "sound": True}
    seen = {}

    def fake(path, payload=None, **kw):
        seen["sys"] = payload["messages"][0]["content"]
        return {"choices": [{"message": {"content": json.dumps({"graphics": [
            {"n": 1, "type": "count", "from": 1000000, "to": None, "label": "ሰባት", "say": "ሚልዮን"},
            {"n": 2, "type": "points", "items": [{"text": "ኣብ ኣስመራ", "say": "ኣስመራ"}]},
            {"n": 9, "type": "quote", "text": "out of range"}]})}}]}
    monkeypatch.setattr(api, "_openai", fake)
    out = api.gfx_suggest([{"text": "1 ሚልዮን ሰባት"}, {"text": "ኣብ ኣስመራ"}], "ti", "docu")
    assert "Tigrinya" in seen["sys"] and [g["n"] for g in out] == [1, 2]
    assert out[0]["ask"] and out[0]["gfx"]["to"] == 0  # the AI never invents a number: the customer is asked
    job = api.validate({"kind": "video", "style": "docu", "scenes": [{"text": "x", "motion": False, "gfx": out[1]["gfx"]}],
                        "gfx_look": {"theme": "news"}})
    assert job["scenes"][0]["gfx"]["type"] == "points" and job["gfx_look"]["theme"] == "news"


def test_screen_graphics_long_film(api, monkeypatch):
    """📊 Dec 25: a 93-scene film is read in parts at the same time; a part that fails once is tried again, one that always
    fails never loses the others."""
    import re
    tries = {}

    def fake(path, payload=None, **kw):
        n = int(re.search(r"\n(\d+)\. ", payload["messages"][1]["content"]).group(1))
        tries[n] = tries.get(n, 0) + 1
        if n == 25 and tries[n] == 1 or n == 73:
            raise RuntimeError("busy")
        return {"choices": [{"message": {"content": json.dumps({"graphics": [{"n": n, "type": "place", "name": f"Darfur {n}", "say": "x"}]})}}]}
    monkeypatch.setattr(api, "_openai", fake)
    seen = []
    lost = []
    out = api.gfx_suggest([{"text": f"scene {i}"} for i in range(93)], "ti", "movie", None, lambda k, n: seen.append((k, n)), lost)
    assert lost == list(range(73, 94))  # 📊 Dec 26: the page is told which scenes nobody could read
    assert [g["n"] for g in out] == [1, 25, 49] and tries == {1: 1, 25: 2, 49: 1, 73: 2} and seen[-1] == (3, 4)
    monkeypatch.setattr(api, "_openai", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("down")))
    with pytest.raises(RuntimeError):
        api.gfx_suggest([{"text": "x"}], "ti", "docu")


def test_screen_graphics_too_few(api, monkeypatch):
    """📊 Dec 26 (Fik: "why only one graphics?"): a very short answer in a documentary → OpenAI reads that part too; both answers
    are kept, never two on one scene; a second reading that fails keeps the first; stories and "only dates" are not read twice."""
    import re
    asked = []

    def fake(path, payload=None, **kw):
        n, ai = int(re.search(r"\n(\d+)\. ", payload["messages"][1]["content"]).group(1)), payload.get("_ai")
        asked.append((n, ai))
        if ai == "openai" and n == 49:
            raise RuntimeError("busy")
        g = [{"n": k, "type": "lower", "name": f"{ai} {k}"} for k in range(n, n + 12, 2)] if ai else [{"n": 1, "type": "place", "when": "26"}] if n == 1 else []
        return {"choices": [{"message": {"content": json.dumps({"graphics": g})}}]}
    monkeypatch.setattr(api, "_openai", fake)
    film = [{"text": f"scene {i}"} for i in range(58)]
    out = api.gfx_suggest(film, "ti", "docu")
    assert sorted(asked, key=str) == sorted([(1, None), (25, None), (49, None), (1, "openai"), (25, "openai"), (49, "openai")], key=str)
    assert len(out) == 12 and out[0]["gfx"]["type"] == "place" and len({g["n"] for g in out}) == 12
    for kind, only in (("movie", None), ("docu", ["place"])):
        asked.clear()
        api.gfx_suggest(film, "ti", kind, only)
        assert all(ai is None for _, ai in asked)


def test_ai_video_scene_price_and_4k_edit(api, monkeypatch):
    """💲 Dec 25: one more AI-video scene costs 2 x its GPU cost + the part of Stripe's fee."""
    one = api.clip_price("movie")
    assert one == pytest.approx(2 * (5.5 / 60 * api.GPU_RATE + one * 0.064), abs=0.001)
    still = [{"text": "ሓደ ግዜ", "prompt": "a camel", "seconds": 30, "motion": False}] * 4
    moving = [{**s, "motion": True} for s in still]
    monkeypatch.setattr(api, "SHARE_GPUS", False)  # (a helping GPU would add its start-up)
    a = api.quote({"kind": "video", "style": "movie", "scenes": still}, minimum=0)
    b = api.quote({"kind": "video", "style": "movie", "scenes": moving}, minimum=0)
    assert round(b["price_usd"] - a["price_usd"], 2) == round(4 * one, 2) and b["ai_video_scenes"] == 4


def test_hehu_chat_only_known_actions(api, monkeypatch):
    """💬 Dec 19: Hehu answers in the chosen language with Haiku, and only actions from the fixed list get through."""
    seen = {}

    def fake(prompt, max_tokens, system="", messages=None, model=None, bedrock_model=None):
        seen.update(system=system, model=model, msgs=messages)
        return 'ok {"say": "ሰላም!", "chips": ["Story", "Ad"], "actions": [{"do": "set_kind", "kind": "movie"}, {"do": "pay_now"}]}'
    monkeypatch.setattr(api, "_claude_text", fake)
    code, r = call(api, "POST", "/studio/hehu", {"messages": [{"role": "assistant", "content": "hi"}, {"role": "user", "content": "a story"}],
                                               "chat_lang": "ti", "state": {"kind": None}})
    assert code == 200 and r["say"] == "ሰላም!" and [a["do"] for a in r["actions"]] == ["set_kind"]
    assert "Tigrinya" in seen["system"] and seen["model"] == api.HEHU_MODEL and seen["msgs"][0]["role"] == "user"
    # 🌍 Dec 27: Fik was offered Arabic, which we do not have
    monkeypatch.setattr(api, "_claude_text", lambda *a, **k: '{"say": "Which language?", "chips": ["English", "Amharic", "Tigrinya", "Arabic"], "actions": []}')
    code, r = call(api, "POST", "/studio/hehu", {"messages": [{"role": "user", "content": "an ad"}], "state": {}})
    assert r["chips"] == ["English", "Tigrinya", "Amharic", "Somali", "Swahili"]


def test_start_job_wakes_in_background(api, monkeypatch):
    """⚡ Dec 19 (Fik got 503 on Try again): the click only queues the video and asks a background run to start the GPU."""
    sent = []

    class FakeLam:
        def invoke(self, **kw):
            sent.append(json.loads(kw["Payload"]))
    monkeypatch.setattr(api, "ASYNC_WAKE", True)
    monkeypatch.setattr(api, "_lam", lambda: FakeLam())
    code, b = call(api, "POST", "/studio/jobs", {"kind": "voice", "text": "ሰላም።", "voice": "studio_same"})
    assert code == 200 and b["worker"] == "starting" and sent and "hehu_wake" in sent[0]
    assert boto3.client("ec2").describe_instances()["Reservations"] == []  # no machine started inside the click
    assert api.handler(sent[0])["worker"] == "started"  # … the background run starts it


def test_seedream_first_openai_backup(api, monkeypatch):
    """🎨 Dec 21 (Fik): Seedream draws first (cards sent as references); any Seedream error -> OpenAI draws instead."""
    import base64 as b64
    got = {}
    monkeypatch.setattr(api, "PAINTER", "seedream")
    monkeypatch.setattr(api, "secret", lambda name: "sk-or-test" if name == "openrouter_key" else "sk-test")

    class Answer:
        def __init__(self, body): self.body = body
        def read(self): return json.dumps(self.body).encode()
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def fake_open(req, timeout=0):
        got["url"], got["body"] = req.full_url, json.loads(req.data)
        return Answer({"data": [{"b64_json": b64.b64encode(b"\xff\xd8\xffJPEG").decode()}], "usage": {"cost": 0.045}})
    monkeypatch.setattr(api.urllib.request, "urlopen", fake_open)
    monkeypatch.setattr(api, "_openai", lambda *a, **k: (_ for _ in ()).throw(AssertionError("OpenAI must not draw")))
    pic = api.draw_one("The Sun visits the Water.", "cartoon", refs=[b"\x89PNGcard"], jobs=["the Sun"])
    assert pic.startswith(b"\xff\xd8\xff") and api._mime(pic) == "image/jpeg"
    assert got["url"].endswith("/api/v1/images") and got["body"]["model"].startswith("bytedance-seed/seedream-5")
    assert got["body"]["input_references"][0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert "Image 1 = the Sun" in got["body"]["prompt"]

    def broken(req, timeout=0):
        raise api.urllib.error.HTTPError(req.full_url, 402, "no credit", {}, None)
    monkeypatch.setattr(api.urllib.request, "urlopen", broken)
    monkeypatch.setattr(api, "_openai", lambda *a, **k: {"data": [{"b64_json": b64.b64encode(b"\x89PNGopenai").decode()}]})
    assert api.draw_one("The Sun visits the Water.", "cartoon") == b"\x89PNGopenai"


def test_my_own_music(api, monkeypatch):
    """📤 Dec 21 (Fik): a customer uploads their own song (rights tick needed) and uses it for the opening / a part."""
    user = {"sub": "u" + "a" * 24, "admin": False}
    up = json.loads(api.mymusic_upload({"type": "audio/mpeg"}, user)["body"])
    assert up["id"].startswith("my-") and up["key"].startswith(f"studio/mymusic/{user['sub']}/{up['id']}.mp3")
    api.s3.put_object(Bucket=api.BUCKET, Key=up["key"], Body=b"ID3fake")
    no = api.mymusic_save({"id": up["id"], "key": up["key"], "title": "Our church song"}, user)
    assert no["statusCode"] == 400 and "rights" in no["body"]
    ok = json.loads(api.mymusic_save({"id": up["id"], "key": up["key"], "title": "Our church song", "rights": True}, user)["body"])
    assert ok["track"]["mine"] and ok["track"]["title"] == "📤 Our church song"
    mine = json.loads(api.mymusic_list(user)["body"])["tracks"]
    assert [t["id"] for t in mine] == [up["id"]]
    other = {"sub": "u" + "f" * 24, "admin": False}
    assert json.loads(api.mymusic_list(other)["body"])["tracks"] == []  # private
    assert api.music_pick(up["id"])["key"] == up["key"]
    with pytest.raises(ValueError):
        api.music_pick("my-000000000000")


def test_real_places_and_one_picture(api, monkeypatch):
    """🏙️ Dec 21: a drawing that names Asmara (any spelling) gets Asmara's real look; every drawing asks for ONE picture."""
    looks = api.place_looks("ጉዕዞና ካብ ኣስመራ ይጅምር። The street in asmara")
    assert len(looks) == 1 and looks[0].startswith("Asmara = ") and "palm" in looks[0]
    assert api.place_looks("a quiet forest") == []
    sent = {}
    monkeypatch.setattr(api, "_seedream", lambda prompt, refs=(): sent.setdefault("p", prompt) and b"\xff\xd8jpg")
    monkeypatch.setattr(api, "PAINTER", "seedream")
    api.draw_one("A wide view of Massawa harbor at noon", "photo")
    assert "coral-stone" in sent["p"] and "never a collage" in sent["p"]


def test_free_account_draws_3_pictures(api, monkeypatch):
    """🆓 Dec 21 (Fik): an account that never paid may draw 3 AI pictures (12 before Dec 31), then the rest wait for a video or a plan."""
    started = []

    class SlowLambda:
        def invoke(self, FunctionName, InvocationType, Payload):
            started.append(json.loads(Payload)["hehu_preview"]["item"])
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: SlowLambda() if svc == "lambda" else real(svc, **kw))
    monkeypatch.setattr(api, "is_trial", lambda user: True)
    code, b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": "news", "scenes": [f"ዜና {i}" for i in range(4)]})
    pid = b["id"]
    st = api._get(api._pv(pid, "state.json"))
    assert st["trial"] is True
    api._put(f"{api.P}users/{st['owner']}/free_pics.json", {"n": 1})  # 2 free pictures left
    api._put(api._pv(pid, "state.json"), {**st, "stage": "drawing", "plan": {"characters": [], "opening": "", "closing": "",
             "lesson": "", "moment": None, "scenes": [{"draw": f"scene {i}", "who": []} for i in range(4)]}})
    code, v = call(api, "GET", f"/studio/preview/{pid}")
    assert len([x for x in started if x.startswith("pic_")]) == 2
    code, v = call(api, "GET", f"/studio/preview/{pid}")
    assert v["free_limit"] is True and v["free_left"] == 0
    code, b = call(api, "POST", "/studio/preview", {"title": "y", "lang": "ti", "kind": "news", "scenes": ["ዜና"]})
    assert code == 402 and b["free_done"] is True
    monkeypatch.setattr(api, "is_trial", lambda user: False)  # a paying customer is never stopped
    assert call(api, "POST", "/studio/preview", {"title": "y", "lang": "ti", "kind": "news", "scenes": ["ዜና"]})[0] == 200


def test_presenter_only_in_news(api):
    """🎤 Fik (Dec 12 + Dec 21): Rodas and the other presenters are for NEWS only — never movies, documentaries, ads."""
    sc = lambda t: {"text": t, "image": None, "draw": "a hill", "motion": False, "seconds": 4}
    for style in ("movie", "docu", "ad", "anim"):
        job = api.validate({"kind": "video", "style": style, "voice": "studio_same", "presenter": {"id": "rodas", "mode": "corner"},
                            "scenes": [sc("ሓደ።"), sc("ክልተ።")]})
        assert not job.get("presenter"), style


def test_writer_keeps_the_language(api):
    """🔤 Dec 22 (goat story came out in English though Tigrinya was asked)."""
    assert api.right_script(["ሓደ ትብዓት ዘለዎ ወዲ ጤሉ ሰዓበ።"], "ti")
    assert not api.right_script(["A brave boy chased his goat."], "ti")
    assert api.right_script(["A brave boy chased his goat."], "en")


def test_cast_name_and_politics(api):
    """🎭 Dec 22: one cast per video name · 🏛️ politics only outside kids' videos."""
    assert api.cast_id("ሰለስተ ወቕቲ") == "ሰለስተ-ወቕቲ" and api.cast_id("The Goat!") == "the-goat"
    assert "neutral" in api.politics_rule("news") and "children" in api.politics_rule("anim")


def test_men_speak_tigrinya_only(api):
    """👨 Dec 23 (Fik): Liban, Dawit, Omari — Tigrinya only for now."""
    assert api.validate({"kind": "voice", "text": "ሰላም", "voice": "omari", "lang": "ti"})["voice"] == "omari"
    import pytest
    with pytest.raises(ValueError):
        api.validate({"kind": "voice", "text": "Hello", "voice": "omari", "lang": "en"})


# ---------- 📷 Dec 23: sample pictures (RSF soldiers, Darfur, Hemedti) ----------
def _samples_world(api, monkeypatch, plan):
    """Fake OpenAI + Lambda runs that happen right away. -> {"edits": [(prompt, n pictures)], "chat": [payloads]}"""
    png = base64.b64encode(b"\x89PNG fake").decode()
    seen = {"edits": [], "plain": [], "chat": []}

    def fake(path, payload=None, files=None, timeout=0):
        if path == "/v1/models":
            return {"data": [{"id": "gpt-5.5"}, {"id": "gpt-image-2.6-flare"}]}
        if path == "/v1/chat/completions":
            seen["chat"].append(payload)
            sysm = payload["messages"][0]["content"]
            res = {"ok": True} if "You check one picture" in sysm else plan(sysm + str(payload["messages"][1]["content"]))  # (💰 Dec 26: the part "for scenes 21 to 36" is said last)
            return {"choices": [{"message": {"content": json.dumps(res)}}]}
        seen["edits" if path == "/v1/images/edits" else "plain"].append((payload["prompt"], len(files or [])))
        return {"data": [{"b64_json": png}]}

    class L:
        def invoke(self, FunctionName, InvocationType, Payload):
            api.preview_task(json.loads(Payload)["hehu_preview"])
    monkeypatch.setattr(api, "_openai", fake)
    monkeypatch.setattr(api, "secret", lambda n: "sk-test")
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: L() if svc == "lambda" else real(svc, **kw))
    for k in ("soldier.jpg", "darfur.jpg", "hemedti.jpg"):
        api.s3.put_object(Bucket=api.BUCKET, Key=f"studio/uploads/{k}", Body=b"\xff\xd8\xff" + k.encode())
    return seen


GUIDES = [{"type": "people", "name": "RSF soldiers", "keys": ["studio/uploads/soldier.jpg"]},
          {"type": "place", "name": "Darfur", "keys": ["studio/uploads/darfur.jpg"]},
          {"type": "leader", "name": "Hemedti", "keys": ["studio/uploads/hemedti.jpg"], "credit": "Reuters"}]
RSF_STORY = ["ዳርፉር።", "ወተሃደራት።", "ሄመድቲ።", "ካርቱም።"]


def _rsf_plan(sysm):
    return {"characters": [], "guides": {"g1": "sand camouflage and a loose desert scarf", "g2": "dry sandy plain"},
            "scenes": [{"draw": "A dry plain", "guides": ["g2"]}, {"draw": "Soldiers on a truck", "guides": ["g1", "g2", "g9"]},
                       {"draw": "An office", "photo": "g3"}, {"draw": "A city on the Nile", "guides": []}]}


def test_sample_pictures_guide_the_painter(api, monkeypatch):
    seen = _samples_world(api, monkeypatch, _rsf_plan)
    code, b = call(api, "POST", "/studio/preview", {"title": "RSF · Part 1", "cast": "rsf", "lang": "ti", "kind": "docu", "scenes": RSF_STORY, "guides": GUIDES})
    assert code == 200, b
    ask = seen["chat"][0]["messages"]
    assert "SAMPLE PHOTOS" in ask[0]["content"] and "NEVER DRAWN: g3 = Hemedti" in ask[0]["content"]
    assert sum(1 for x in ask[1]["content"] if x["type"] == "image_url") == 2  # the leader's photo is not sent to be drawn
    path = f"/studio/preview/{b['id']}"
    call(api, "GET", path)
    code, v = call(api, "GET", path)
    assert v["approved"] is False and v["samples"] == [0, 1]  # one test picture per sample first
    assert [s["status"] for s in v["scenes"]] == ["done", "done", "done", "waiting"]
    assert v["scenes"][2]["photo"] and "/real-" in v["scenes"][2]["key"] and v["scenes"][2]["credit"] == "📷 Reuters"
    assert v["drawn"] == 2  # the real photo is not drawn and not paid
    soldiers = next(p for p in seen["edits"] if "Soldiers on a truck" in p[0])
    assert soldiers[1] == 2 and "SAMPLE PHOTO of RSF soldiers" in soldiers[0] and "loose desert scarf" in soldiers[0] and "invent new" in soldiers[0]
    call(api, "POST", path + "/approve", {})
    call(api, "GET", path)
    assert any("Nile" in p[0] for p in seen["plain"])  # a city scene is drawn without the desert sample
    # a real person's photo is never redrawn, fixed or animated
    assert call(api, "POST", path + "/redraw", {"item": "pic_2"})[0] == 400
    assert call(api, "POST", "/studio/picture/fix", {"key": v["scenes"][2]["key"], "fix": "smile"})[0] == 400
    job = api.validate({"kind": "video", "style": "docu", "scenes": [{"text": "x", "image": v["scenes"][2]["key"], "motion": True}]})
    assert job["scenes"][0]["motion"] is False
    assert [g["name"] for g in api.guides_saved(api._get(api._pv(b["id"], "state.json"))["owner"], "rsf")] == ["RSF soldiers", "Darfur", "Hemedti"]


def test_the_ai_asks_for_samples(api, monkeypatch):
    items = [{"type": "people", "name": "RSF soldiers", "q": "Who are the RSF soldiers?"}, {"type": "x", "name": "bad"},
             {"type": "place", "name": "Darfur", "q": "q"}, {"type": "leader", "name": "Hemedti", "q": "q"}, {"type": "place", "name": "Khartoum", "q": "q"}]
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: json.dumps({"items": items}))
    code, r = call(api, "POST", "/studio/guides", {"title": "RSF", "lang": "ti", "scenes": RSF_STORY})
    assert code == 200 and [x["name"] for x in r["items"]] == ["RSF soldiers", "Darfur", "Hemedti"]  # 3 at most
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: "no idea")
    assert call(api, "POST", "/studio/guides", {"scenes": ["x"]})[1]["items"] == []


def test_skipped_samples_draw_like_before(api, monkeypatch):
    seen = _samples_world(api, monkeypatch, lambda s: {"characters": [], "scenes": [{"draw": "A"}, {"draw": "B", "photo": "g2"}, {"draw": "C"}]})
    code, b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": "docu", "scenes": ["ሀ", "ለ", "ሐ"],
                   "guides": [{"type": "people", "name": "RSF soldiers", "keys": []}, {"type": "leader", "name": "Hemedti", "keys": ["studio/uploads/not-there.jpg"]}]})
    call(api, "GET", f"/studio/preview/{b['id']}")
    code, v = call(api, "GET", f"/studio/preview/{b['id']}")
    assert all(s["status"] == "done" and not s.get("photo") for s in v["scenes"]) and v["approved"] is True
    assert "NEVER DRAWN" in seen["chat"][0]["messages"][0]["content"]  # no photo: the leader is still never drawn


def test_samples_for_pictures_already_drawn(api, monkeypatch):
    def plan(sysm):
        if "are drawn already" in sysm:
            return {"guides": {"g1": "sand camouflage"}, "scenes": [{"n": 2, "guides": ["g1"], "draw": "RSF men on a truck"}, {"n": 3, "photo": "g3", "draw": "An office"}, {"n": 77}]}
        return {"characters": [{"id": "c1", "name": "Soldier", "look": "a soldier in a turban"}],
                "scenes": [{"draw": "A plain"}, {"draw": "Soldiers", "who": ["c1"]}, {"draw": "A man"}, {"draw": "A city"}]}
    seen = _samples_world(api, monkeypatch, plan)
    code, b = call(api, "POST", "/studio/preview", {"title": "RSF", "lang": "ti", "kind": "docu", "scenes": RSF_STORY})
    path = f"/studio/preview/{b['id']}"
    call(api, "GET", path)
    before = call(api, "GET", path)[1]
    assert call(api, "POST", path + "/guides", {"guides": []})[0] == 400
    assert call(api, "POST", path + "/guides", {"guides": GUIDES})[0] == 200
    v = call(api, "GET", path)[1]
    assert v["guide_fix"]["status"] == "ready" and [r["n"] for r in v["guide_fix"]["scenes"]] == [2, 3] and v["drawn"] == before["drawn"]  # nothing drawn yet
    seen["edits"].clear()
    code, r = call(api, "POST", path + "/guides", {"redraw": [2, 3, 4]})
    assert r["scenes"] == [2, 3]
    after = call(api, "GET", path)[1]
    assert [after["scenes"][i]["key"] == before["scenes"][i]["key"] for i in range(4)] == [True, False, False, True]  # the good ones stay
    assert after["scenes"][2]["photo"] and after["guide_fix"] is None and after["drawn"] == before["drawn"] + 1
    assert len(seen["edits"]) == 1 and seen["edits"][0][1] == 1  # drawn from the sample only, not from the old turban card


def _page(i, title, about="", mime="image/jpeg", by="<a href='x'>A Very Long Photographer Name Here</a>", lic="CC BY-SA 4.0", host="upload.wikimedia.org"):
    return {"index": i, "title": "File:" + title, "imageinfo": [{"mime": mime, "width": 1000, "thumburl": f"https://{host}/{i}.jpg", "descriptionurl": "https://commons.wikimedia.org/x",
            "extmetadata": {"ImageDescription": {"value": about}, "Artist": {"value": by}, "LicenseShortName": {"value": lic}}}]}


def test_samples_from_wikimedia(api, monkeypatch):
    """🔎 Dec 23: Wikimedia first; maps / logos never shown; nothing fits → an empty list (the page offers Google + upload)."""
    pages = [_page(2, "Darfur building.jpg", "a house"), _page(1, "DarfurVillage1.jpg", "a village"), _page(3, "Emblem of the Rapid Support Forces.png"),
             _page(4, "Sudan Nyala locator map.png"), _page(5, "War.svg", mime="image/svg+xml")]
    monkeypatch.setattr(api, "_commons", lambda p: pages)
    asked = []

    def gpt(system, msgs, models, deadline=None, **k):
        asked.append((system, msgs[0]["content"]))
        return '{"pick": [1, 9]}' if "numbered list" in system else '{"searches": ["Darfur village"]}'
    monkeypatch.setattr(api, "_gpt_text", gpt)
    code, r = call(api, "POST", "/studio/guides/find", {"name": "Darfur", "type": "place"})
    assert code == 200 and [p["title"] for p in r["pics"]] == ["File:DarfurVillage1.jpg"]
    assert "Emblem" not in asked[-1][1] and "locator" not in asked[-1][1] and "svg" not in asked[-1][1]
    assert r["pics"][0]["credit"].endswith("· CC BY-SA 4.0") and len(r["pics"][0]["credit"]) <= 36 and "<" not in r["pics"][0]["credit"]
    monkeypatch.setattr(api, "_gpt_text", lambda s, *a, **k: '{"pick": []}')
    assert call(api, "POST", "/studio/guides/find", {"name": "RSF soldiers"})[1] == {"pics": [], "busy": False, "search": "RSF soldiers"}

    def boom(*a, **k):
        raise RuntimeError("busy")
    monkeypatch.setattr(api, "_gpt_text", boom)  # the AI is down: only photos that name it
    assert call(api, "POST", "/studio/guides/find", {"name": "RSF soldiers"})[1]["pics"] == []
    monkeypatch.setattr(api, "_commons", boom)
    assert call(api, "POST", "/studio/guides/find", {"name": "Darfur", "search": "Darfur Sudan"})[1] == {"pics": [], "busy": True, "search": "Darfur Sudan"}


def test_take_a_wikimedia_picture(api, monkeypatch):
    import io
    opened = []
    monkeypatch.setattr(api.urllib.request, "urlopen", lambda req, timeout=0: opened.append(req) or io.BytesIO(b"\xff\xd8\xff photo"))
    monkeypatch.setattr(api, "_commons", lambda p: [_page(1, "Hemedti.jpg", by="Kremlin.ru", lic="CC BY 4.0")])
    code, r = call(api, "POST", "/studio/guides/take", {"title": "File:Hemedti.jpg"})
    assert code == 200 and r["key"].startswith("studio/uploads/wm-") and r["key"].endswith(".jpg") and r["credit"] == "Kremlin.ru · CC BY 4.0"
    assert "hehulab.org" in opened[0].get_header("User-agent") and api._exists(r["key"])
    monkeypatch.setattr(api, "_commons", lambda p: [_page(1, "x.jpg", host="evil.example")])  # only Wikimedia's own picture server
    assert call(api, "POST", "/studio/guides/take", {"title": "File:x.jpg"})[0] == 503 and len(opened) == 1
    assert call(api, "POST", "/studio/guides/take", {"title": "http://evil"})[0] == 400


def test_five_sample_pictures_in_total(api):
    for i in range(9):
        api.s3.put_object(Bucket=api.BUCKET, Key=f"studio/uploads/p{i}.jpg", Body=b"x")
    k = lambda *n: [f"studio/uploads/p{i}.jpg" for i in n]
    g = api.guides_clean([{"type": "people", "name": "A", "keys": k(0, 1, 2, 3)}, {"type": "place", "name": "B", "keys": k(4, 5, 6)}, {"type": "leader", "name": "C", "keys": k(7)}], "x")
    assert [len(x["keys"]) for x in g] == [2, 2, 1]


def test_guide_library(api):
    """📚 Dec 23: Wikimedia samples are shared at once; a customer's upload waits for the owner; 2 × 👎 → back to the owner."""
    s3 = boto3.client("s3")
    for k in ("wm-aaa.jpg", "up-bbb.jpg"):
        s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/uploads/{k}", Body=b"\xff\xd8\xffx")
    api.library_offer({"type": "people", "name": "RSF fighters", "keys": ["studio/uploads/wm-aaa.jpg"], "credit": "A · CC BY"}, "u1")
    e = api.library_find("people", "rsf  Fighters")
    assert e and e["status"] == "live" and e["keys"][0].startswith("studio/guides_shared/pics/")
    api.library_offer({"type": "place", "name": "Darfur", "keys": ["studio/uploads/up-bbb.jpg"]}, "u1")
    assert api.library_find("place", "Darfur") is None  # waits for the owner
    items = json.loads(api.library_admin(None)["body"])["items"]
    pend = [x for x in items if x["status"] == "pending"]
    assert pend and pend[0]["name"] == "Darfur"
    api.library_admin({"key": pend[0]["key"], "action": "approve"})
    assert api.library_find("place", "darfur")
    api.library_admin({"key": pend[0]["key"], "action": "alias", "alias": "Western Sudan"})
    assert api.library_find("place", "western sudan")
    for sub in ("u2", "u3"):
        api.library_report({"type": "place", "name": "Darfur"}, {"sub": sub})
    assert api.library_find("place", "Darfur") is None  # 2 reports → back to the owner


def test_translate_lines(api, monkeypatch):
    """🔤 Dec 24: English subtitle lines, one per scene (and an honest error when the count is wrong)."""
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: '["In 2003, war breaks out.", "Hemedti became its commander."]')
    code, b = call(api, "POST", "/studio/translate", {"lang": "ti", "lines": ["ብ2003 ኲናት ይውላዕ።", "ሄመድቲ ኣዛዚኡ ኮነ።"]})
    assert code == 200 and b["lines"][1] == "Hemedti became its commander."
    code, b = call(api, "POST", "/studio/translate", {"lang": "ti", "lines": ["ሓደ", "ክልተ", "ሰለስተ"]})
    assert code == 503


def test_title_ideas(api, monkeypatch):
    """📝 Dec 25: 3 titles for a pasted story; an AI problem gives none (the customer types one), never an error."""
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: '["ኲናት ሱዳን", "ኲናት ሱዳን", "War in Sudan", "ሓይሊ ዳርፉር"]')
    code, b = call(api, "POST", "/studio/titles", {"lang": "ti", "kind": "docu", "text": "ብ2003 ኲናት ይውላዕ።"})
    assert code == 200 and b["titles"] == ["ኲናት ሱዳን", "ሓይሊ ዳርፉር"]
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: None)
    code, b = call(api, "POST", "/studio/titles", {"lang": "ti", "text": "ብ2003"})
    assert code == 200 and b["titles"] == []


def test_true_cost_card_fee_and_too_long(api, monkeypatch):
    """👑 Dec 24: the cost counts the AI-video scenes really picked, Seedream pictures and the card fee; ⏳ a video of
    more than 10 GPU hours is stopped before paying."""
    base = [{"text": "ሓደ ግዜ", "image": f"studio/uploads/prev-{c}.jpg", "motion": False, "seconds": 6} for c in "abcdefghij"]
    monkeypatch.setattr(api, "SHARE_GPUS", False)
    few = api.quote({"kind": "video", "style": "anim", "scenes": base})
    many = api.quote({"kind": "video", "style": "anim", "scenes": [{**x, "motion": True} for x in base]})
    assert few["ai_clips"] == 0 and many["ai_clips"] == 10 and many["cost_usd"] - few["cost_usd"] == pytest.approx(10 * 5.5 / 60 * api.GPU_RATE, abs=0.02)
    assert few["cost_usd"] == pytest.approx(16.6 / 60 * api.GPU_RATE + 0.10 + 10 * (0.0455 + 0.02), abs=0.02)
    assert few["card_fee_usd"] == round(few["price_usd"] * 0.064 + 0.30, 2) and api.card_fee(0) == 0
    same = api.quote({"kind": "video", "style": "docu", "scenes": base[:1], "closing": {"image": "studio/uploads/prev-a.jpg", "seconds": 6}})
    assert same["pictures"] == 1  # the closing uses a scene's picture again: free
    assert api.too_long(many) is None
    big = [{"text": "ሓደ ግዜ", "image": "studio/uploads/a.jpg", "motion": True, "seconds": 5}] * 130
    code, r = call(api, "POST", "/studio/jobs", {"kind": "video", "style": "docu", "scenes": big})
    assert code == 400 and r["too_long"] and "Part 1" in r["error"] and "before you pay" in r["error"]
    assert api.real_cost({"quote": {"pictures": 10}}, {"status": "done", "took_seconds": 1800}) == round(0.5 * api.GPU_RATE + 0.35, 2)  # (no kind = an old small job: no waiting time)
    assert api.real_cost({"quote": {}}, {"status": "running"}) is None


def test_subscribe_own_clips_and_usual_settings(api):
    """🔔📼⚡ Dec 24: the Subscribe graphic + own intro / outro video for every kind, saved in my look with my usual settings."""
    clip = {"key": "studio/uploads/clip-0123456789ab.mp4", "seconds": 95, "rights": True}
    for style in ("news", "docu", "movie", "ad", "anim"):
        j = api.validate({"kind": "video", "style": style, "scenes": [{"text": "ሰላም", "motion": False}], "own_intro": dict(clip), "yt_sub": {"channel": "Mesob {News}"},
                          "closing": {"big": "x", "sources": "ምንጭታት፡ ሮይተርስ", "channel": "Mesob", "plain": True, "seconds": 6}})
        assert j["own_intro"] == {"key": clip["key"], "seconds": 60.0, "rights": True} and "own_outro" not in j and j["yt_sub"]["channel"]
        assert ("closing" in j) == (style in api.BOOKEND_STYLES)
        if "closing" in j:
            assert j["closing"]["plain"] and j["closing"]["sources"].startswith("ምንጭታት") and j["closing"]["channel"] == "Mesob"
    for bad in ({**clip, "rights": False}, {**clip, "key": "studio/uploads/x.mp4"}, {**clip, "key": "studio/mymusic/a/clip-0123456789ab.mp4"}):
        with pytest.raises(ValueError):
            api.validate({"kind": "video", "style": "news", "scenes": [{"text": "a", "motion": False}], "own_outro": bad})
    code, up = call(api, "POST", "/studio/uploads", {"type": "video/mp4", "purpose": "clip"})
    assert code == 200 and up["key"].startswith("studio/uploads/clip-") and up["play"]
    assert call(api, "POST", "/studio/uploads", {"type": "image/gif", "purpose": "clip"})[0] == 400
    code, m = call(api, "POST", "/studio/me", {"brand": {"name": "Mesob", "yt_sub": True, "own_intro": {**clip, "key": up["key"], "name": "intro.mp4", "play": "old"},
                                                         "usual": {"docu": {"voice": "hana", "music": "auto", "subs": "both", "yt_sub": True, "gfx": "yes"}, "hack": {}}}})
    b = m["brand"]
    assert code == 200 and b["yt_sub"] and b["own_intro"]["play"].startswith("http") and b["own_outro"] is None
    assert list(b["usual"]) == ["docu"] and b["usual"]["docu"]["subs"] == "both"


def test_samples_are_never_asked_twice(api, monkeypatch):
    """📚 Dec 24 (Fik: "it keeps asking me for the RSF soldiers pictures"): what one person gave is used in all their videos,
    under every name; the owner's groups + places are shared at once; a leader's photo always waits for the ✅."""
    s3 = boto3.client("s3")
    for k in ("up-a.jpg", "up-b.jpg", "up-c.jpg", "up-d.jpg"):
        s3.put_object(Bucket="hehulab-voices-data", Key=f"studio/uploads/{k}", Body=b"\xff\xd8\xffx")
    assert api.lib_same("RSF soldiers", "rsf fighters") and api.lib_same("Rapid Support Forces", "RSF soldiers") and api.lib_same("RSF", "Rapid Support Forces")
    assert not api.lib_same("Sudanese army", "RSF soldiers") and not api.lib_same("Darfur", "Khartoum") and not api.lib_same("Eritrean soldiers", "Ethiopian soldiers")
    st = {"owner": "u1", "cast": "one", "guides": [{"type": "people", "name": "RSF soldiers", "keys": ["studio/uploads/up-a.jpg"]}]}
    api.guides_save(st)
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: json.dumps({"items": [{"type": "people", "name": "Rapid Support Forces", "q": "Who?"}, {"type": "place", "name": "Darfur", "q": "Where?"}]}))
    ask = lambda sub: json.loads(api.guides_ask({"scenes": ["ዳርፉር"], "cast": "another video"}, {"sub": sub, "admin": False})["body"])["items"]
    mine, other = ask("u1"), ask("u2")
    assert mine[0]["pics"] and not mine[1]["pics"]   # only the new thing (Darfur) is asked
    assert not other[0]["pics"]                      # another customer: not before the owner's ✅
    api.guides_save({"owner": "boss", "by_admin": True, "cast": "x", "guides": [{"type": "place", "name": "Darfur", "keys": ["studio/uploads/up-b.jpg"]},
                                                                              {"type": "leader", "name": "Hemedti", "keys": ["studio/uploads/up-c.jpg"]}]})
    assert api.library_find("place", "Darfur") and api.library_find("leader", "Hemedti") is None and api.library_find("leader", "Hemedti", "boss")
    api.library_offer({"type": "people", "name": "RSF soldiers", "keys": ["studio/uploads/up-d.jpg"]}, "u9")
    assert api._get(api.lib_key("people", "RSF soldiers"))["by"] == "u1"  # a waiting picture is not replaced by a stranger's


# ---------- 🐞 Dec 25: Fik's 93-scene film "could not plan the pictures" ----------
def _long_plan_world(api, monkeypatch, bad=lambda lo, k: False):
    calls = {}

    def plan(sysm):
        import re
        m = re.search(r"for scenes (\d+) to (\d+)", sysm)
        lo, hi = (int(m[1]), int(m[2])) if m else (1, 4)
        calls[(lo, hi)] = calls.get((lo, hi), 0) + 1
        if bad(lo, calls[(lo, hi)]):
            raise TimeoutError("The read operation timed out")
        return {"characters": [{"id": "c1", "name": "A", "look": "a man"}], "moment": 3,
                "scenes": [{"draw": f"scene {n}", "who": ["c1"], "photo": "g3"} for n in range(lo, hi + 1)]}
    _samples_world(api, monkeypatch, plan)
    code, b = call(api, "POST", "/studio/preview", {"title": "RSF", "lang": "ti", "kind": "docu", "scenes": [f"ሰላም {i}" for i in range(1, 94)], "guides": GUIDES})
    assert code == 200, b
    return b["id"], calls


def test_a_93_scene_film_is_planned_in_small_parts(api, monkeypatch):
    pid, calls = _long_plan_world(api, monkeypatch, bad=lambda lo, k: lo in (1, 33) and k == 1)  # two parts fail once
    st = api._get(api._pv(pid, "state.json"))
    assert st["stage"] == "drawing", st.get("error")
    assert [x["draw"] for x in st["plan"]["scenes"]] == [f"scene {n}" for n in range(1, 94)]  # every scene, in order
    assert max(hi - lo + 1 for lo, hi in calls) <= 16 and calls[(33, 42)] == 2
    assert sum(1 for x in st["plan"]["scenes"] if x.get("photo")) == 2  # a leader's real photo: 2 scenes at most
    assert all(x["who"] == ["c1"] for x in st["plan"]["scenes"])


def test_a_failed_or_dead_plan_says_so(api, monkeypatch):
    pid, _ = _long_plan_world(api, monkeypatch, bad=lambda lo, k: lo == 33)
    code, v = call(api, "GET", f"/studio/preview/{pid}")
    assert v["stage"] == "failed" and "timed out" in v["error"]
    st = api._get(api._pv(pid, "state.json"))
    api._put(api._pv(pid, "state.json"), {**st, "stage": "describing", "error": None, "planned": 20, "beat": api._now().isoformat()})
    code, v = call(api, "GET", f"/studio/preview/{pid}")
    assert v["stage"] == "describing" and (v["planned"], v["plan_total"]) == (20, 93)
    api._put(api._pv(pid, "state.json"), {**st, "stage": "describing", "beat": "2026-01-01T00:00:00+00:00"})
    code, v = call(api, "GET", f"/studio/preview/{pid}")
    assert v["stage"] == "failed"


# ---------- 💲 Dec 25: Qwen does the big text jobs, OpenAI is the back-up ----------
def _two_ais(api, monkeypatch, qwen):
    import io
    asked = []

    def fake(req, timeout=0):
        body = json.loads(req.data)
        who = "qwen" if "openrouter.ai" in req.full_url else "openai"
        asked.append((who, body, timeout))
        out = qwen(body) if who == "qwen" else {"choices": [{"message": {"content": '{"by": "openai"}'}, "finish_reason": "stop"}]}
        return io.BytesIO(json.dumps(out).encode())
    monkeypatch.setattr(api.urllib.request, "urlopen", fake)
    monkeypatch.setattr(api, "secret", lambda n: n)
    monkeypatch.setattr(api, "TEXT_AI", "qwen")
    return asked


def _say(text, why="stop"):
    return {"choices": [{"message": {"content": text}, "finish_reason": why}], "usage": {"cost": 0.0002}}


JOB = {"model": "gpt-5.5", "response_format": {"type": "json_object"}, "messages": [{"role": "user", "content": "x"}]}


def test_qwen_does_the_big_text_jobs(api, monkeypatch):
    asked = _two_ais(api, monkeypatch, lambda b: _say('```json\n{"by": "qwen"}\n```'))
    out = api._openai("/v1/chat/completions", JOB, timeout=40)
    assert json.loads(out["choices"][0]["message"]["content"]) == {"by": "qwen"} and [a[0] for a in asked] == ["qwen"]
    assert asked[0][1]["model"].startswith("qwen/") and asked[0][1]["reasoning"] == {"enabled": False} and "_ai" not in asked[0][1]
    api._openai("/v1/chat/completions", {k: v for k, v in JOB.items() if k != "response_format"})  # the chat stays on OpenAI's cheapest
    assert asked[-1][0] == "openai"
    monkeypatch.setattr(api, "TEXT_AI", "openai")
    api._openai("/v1/chat/completions", JOB)
    assert asked[-1][0] == "openai" and "_ai" not in asked[-1][1]


@pytest.mark.parametrize("bad", [_say("Sorry, I cannot"), _say('{"scenes": [', "length"), _say("[1]"), _say(None), {"error": {"message": "no credit"}}])
def test_openai_takes_over_when_qwen_fails(api, monkeypatch, bad):
    asked = _two_ais(api, monkeypatch, lambda b: bad)
    out = api._openai("/v1/chat/completions", JOB, timeout=40)
    assert json.loads(out["choices"][0]["message"]["content"]) == {"by": "openai"}
    assert [a[0] for a in asked] == ["qwen", "openai"] and asked[0][2] == 24 and asked[1][1]["model"] == "gpt-5.5"
    with pytest.raises(Exception):
        api._openai("/v1/chat/completions", {**JOB, "_ai": "qwen"})


def test_planner_asks_qwen_then_openai(api, monkeypatch):
    monkeypatch.setattr(api, "TEXT_AI", "qwen")
    ais = []

    def pics(story, lo, hi, known=None, reuse=None):
        ais.append(story["ai"])
        return {"scenes": [{"draw": "" if story["ai"] == "qwen" and n == 1 else "x"} for n in range(lo, hi)]}  # Qwen leaves a scene out
    monkeypatch.setattr(api, "describe_pictures", pics)
    assert all(x["draw"] for x in api.describe_try({}, 0, 4)["scenes"]) and ais == ["qwen", "openai"]


def test_each_job_gets_the_right_model(api, monkeypatch):
    """🧪 Dec 25: on OpenAI, Sol plans and Luna checks the pictures."""
    assert api.OPENAI_TEXT_MODELS[0] == "gpt-6-sol"
    asked = []

    def fake(path, payload=None, files=None, timeout=0):
        if path == "/v1/models":
            return {"data": [{"id": x} for x in ("gpt-5.5", "gpt-6-sol", "gpt-6-luna")]}
        asked.append(payload["model"])
        return {"choices": [{"message": {"content": '{"ok": false, "why": "helmet", "draw": "new"}'}}]}
    monkeypatch.setattr(api, "_openai", fake)
    api._OPENAI_PICK.clear()
    assert api.check_picture(b"x", "a", "b") == (False, "helmet") and api.fix_words("a", "b") == "new"
    assert asked == ["gpt-6-luna", "gpt-6-sol"]
    api._OPENAI_PICK.clear()


def test_newest_qwen_with_a_second_opinion(api, monkeypatch):
    """⚖️ A picture Qwen calls wrong is drawn again (paid) only when Luna agrees; Qwen4 Max does the rest."""
    luna = {"ok": True}
    asked = _two_ais(api, monkeypatch, lambda b: _say('{"ok": false, "why": "bad", "draw": "new"}'))
    monkeypatch.setattr(api, "_openai_model", lambda k: k)
    real = api.urllib.request.urlopen

    def fake(req, timeout=0):
        import io
        if "openrouter.ai" in req.full_url:
            return real(req, timeout)
        asked.append(("openai", json.loads(req.data), timeout))
        return io.BytesIO(json.dumps(_say(json.dumps(luna))).encode())
    monkeypatch.setattr(api.urllib.request, "urlopen", fake)
    assert api.check_picture(b"x", "a", "b") == (True, "")
    assert [(a[0], a[1]["model"]) for a in asked] == [("qwen", "qwen/qwen4-35b-a3b"), ("openai", "check")]
    assert not any(k.startswith("_") for a in asked for k in a[1])
    luna.update(ok=False, why="helmet")
    assert api.check_picture(b"x", "a", "b") == (False, "helmet")
    assert api.fix_words("a", "b") == "new" and asked[-1][1]["model"] == "qwen/qwen4-max"


def test_going_back_to_openai_needs_no_deploy(api, monkeypatch):
    monkeypatch.setattr(api, "TEXT_AI", "")
    api._TEXT_AI["at"] = 0
    assert api.text_ai() == "qwen"
    api._put(f"{api.P}config/text_ai.json", {"ai": "openai"})
    assert api.text_ai() == "qwen"  # (looked up once a minute)
    api._TEXT_AI["at"] = 0
    assert api.text_ai() == "openai"
    api._TEXT_AI.update(at=0, ai="qwen")


def test_chat_talks_with_qwen_first(api, monkeypatch):
    answer = {"text": '{"say": "Hi", "chips": ["A"], "actions": [{"do": "set_kind", "kind": "docu"}]}'}
    asked = _two_ais(api, monkeypatch, lambda b: _say(answer["text"]))
    ask = {"messages": [{"role": "user", "content": "a documentary"}], "state": {}}
    user = {"sub": "u1", "admin": True}
    out = api.hehu_chat(ask, user)
    assert out["say"] == "Hi" and out["actions"][0]["kind"] == "docu" and [a[0] for a in asked] == ["qwen"] and asked[0][2] == 10
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: '{"say": "from OpenAI"}')
    for bad in ("Sorry", '{"say": ""}', '{"say": "ok", "actions": ["set_kind"]}', '{"say": "ok", "actions": [{"set_kind": "docu"}]}', '{"say": "ok", "actions": {"do": "tap"}}'):
        answer["text"] = bad
        assert api.hehu_chat(ask, user)["say"] == "from OpenAI"
    monkeypatch.setattr(api, "TEXT_AI", "openai")
    n = len(asked)
    assert api.hehu_chat(ask, user)["say"] == "from OpenAI" and len(asked) == n


def test_an_answer_in_the_wrong_format_goes_to_openai(api, monkeypatch):
    """Dec 25: Qwen4 Max sometimes answers in its own format -> OpenAI does that job, nothing is dropped silently."""
    answer = {}
    asked = _two_ais(api, monkeypatch, lambda b: _say(json.dumps(answer["is"])))
    for need, ok, bad in (({"scenes": list}, {"scenes": [{"draw": "a"}]}, {"scenes": {"1": "a"}}), ({"scenes": list}, {"scenes": []}, {"scenes": ["a"]}),
                          ({"graphics": list}, {"graphics": []}, {"result": []}), ({"ok": bool}, {"ok": False}, {"ok": "no"}), ({"draw": str}, {"draw": "x"}, {"draw": ""})):
        for is_ok, a in ((True, ok), (False, bad)):
            answer["is"] = a
            asked.clear()
            api._openai("/v1/chat/completions", {**JOB, "_need": need}, timeout=40)
            assert [x[0] for x in asked] == (["qwen"] if is_ok else ["qwen", "openai"]), (need, a)
            assert not any(k.startswith("_") for x in asked for k in x[1])


def test_growing_graphics_and_fewer_place_cards(api):
    """📈📍 Dec 25 (Fik): graphs + circles; a place card only when the place or year is new, never beside another graphic."""
    g = api.gfx_clean({"type": "line", "title": "t", "points": [{"x": "2007", "y": "5,000,000"}, {"x": 2016, "y": 15e6}], "say": "x"})
    assert g["points"] == [{"x": "2007", "y": 5000000}, {"x": "2016", "y": 15000000}]
    assert api.gfx_clean({"type": "line", "points": [{"x": "2007", "y": 5}]}) is None  # a graph needs 2 points
    assert api.gfx_clean({"type": "ring", "percent": 75, "label": "a"})["percent"] == 75
    assert api.gfx_clean({"type": "ring", "percent": 140}) is None
    P = lambda n, name, when="": {"n": n, "gfx": {"type": "place", "name": name, "when": when}}
    L = lambda n: {"n": n, "gfx": {"type": "line"}}
    out = api.fewer_places([P(1, "Metema"), P(2, "Gondar"), P(4, "Metema"), P(6, "Gondar"), P(9, "Gondar"), P(11, "Gondar", "1889"), L(13), P(14, "Asmara"), P(16, "Asmara")])
    assert [x["n"] for x in out] == [1, 6, 11, 13, 16]
    assert len(api.fewer_places([P(n, "Darfur") for n in range(1, 94)])) == 1
    job = api.validate({"kind": "video", "style": "docu", "upright_copy": True, "scenes": [{"text": "x", "motion": False, "people": False, "gfx": g}]})
    assert job["upright_copy"] is True and job["scenes"][0]["people"] is False and job["scenes"][0]["gfx"]["type"] == "line"


def test_upright_copy_for_tiktok(acc):
    """📱 Dec 25: one free upright copy of a finished video; pressed twice = the same copy; it is only offered when it can be made."""
    S = lambda jid, name, d: acc.s3.put_object(Bucket=acc.BUCKET, Key=f"studio/jobs/{jid}/{name}", Body=json.dumps(d).encode())
    code, b = call(acc, "POST", "/studio/jobs", {"kind": "video", "style": "news", "title": "ዜና", "scenes": [{"text": "ሰላም " * 5, "motion": False}]})
    jid = b["id"]
    assert call(acc, "POST", f"/studio/jobs/{jid}/upright", {})[0] == 400  # not ready yet
    acc.s3.put_object(Bucket=acc.BUCKET, Key=f"studio/jobs/{jid}/out/video.mp4", Body=b"x")
    S(jid, "status.json", {"status": "done", "outputs": [f"studio/jobs/{jid}/out/video.mp4"]})
    assert call(acc, "GET", f"/studio/jobs/{jid}")[1]["can_upright"] is True
    code, r = call(acc, "POST", f"/studio/jobs/{jid}/upright", {})
    assert code == 200 and r["status"] == "queued"
    job = acc._get(f"studio/jobs/{r['id']}/job.json")
    assert job["kind"] == "upright" and job["parent"] == jid and job["quote"]["price_usd"] == 0 and job["film"] == "ዜና"
    assert call(acc, "POST", f"/studio/jobs/{jid}/upright", {})[1]["id"] == r["id"]
    assert call(acc, "GET", f"/studio/jobs/{jid}")[1]["upright_job"] == r["id"]
    S(jid, "status.json", {"status": "done", "outputs": [f"studio/jobs/{jid}/out/video.mp4", f"studio/jobs/{jid}/out/video_tiktok_facebook.mp4"]})
    assert call(acc, "GET", f"/studio/jobs/{jid}")[1]["can_upright"] is False
    assert call(acc, "POST", f"/studio/jobs/{jid}/upright", {})[1]["status"] == "done"


def test_true_cost_counts_every_ai_call(api):
    """👑 Dec 25: text AI + thrown-away drawings are in our cost."""
    pid = "1225-120000-abcdef"
    job = {"pv_ids": [pid], "quote": {"pictures": 10}}
    st = {"status": "done", "took_seconds": 3600}
    old = api.real_cost(job, st)
    assert old == round(api.GPU_RATE + 0.35, 2)
    api.SPEND["pid"] = pid
    try:
        for _ in range(12):
            api._spend(0.035, "seedream")
        api._spend(api._tokens_usd("gpt-6-sol-2026", {"prompt_tokens": 100000, "completion_tokens": 10000}), "openai")
    finally:
        api.SPEND["pid"] = None
    api._spend(5, "qwen")  # no picture set: nothing is noted
    assert api.real_cost(job, st) == round(api.GPU_RATE + 0.42 + 0.30, 2)


def test_gpus_shared_by_customers(api, monkeypatch):
    """👥 Dec 25 (Fik): one long film = 4 machines · 2 customers = 2 each · a busy machine never counts as free · short = alone."""
    film = lambda jid, sec, clips: api._put(f"studio/jobs/{jid}/job.json", {"kind": "video", "quote": {"seconds": sec},
                                            "scenes": [{"motion": k < clips} for k in range(20)]})
    film("long1", 1020, 5); film("long2", 1020, 5); film("short", 60, 1)
    line = lambda jid: api.s3.put_object(Bucket=api.BUCKET, Key=f"studio/queue/{jid}", Body=b"")
    assert api.machines_wanted() == 1  # warming up
    line("short")
    assert api.machines_wanted() == 1
    line("long1")
    assert api.machines_wanted() == 4
    for j in ("short", "long1"):
        api.s3.delete_object(Bucket=api.BUCKET, Key=f"studio/queue/{j}")
    on = lambda m, job, at=0: api._put(f"studio/worker/on/{m}.json", {"job": job, "at": __import__("time").time() - at})
    on("m1", "short")
    line("short")  # (the same video never counts twice)
    assert api.machines_wanted() == 1
    api.s3.delete_object(Bucket=api.BUCKET, Key="studio/queue/short")
    film("short2", 60, 0); line("short2")
    assert api.machines_wanted() == 2  # the 1st customer's machine is busy → the 2nd gets a new one
    on("m2", "gone", 999)  # a machine that stopped long ago
    assert api.jobs_running() == ["short"]
    for k in range(5):
        film(f"x{k}", 60, 0); line(f"x{k}")
    assert api.machines_wanted() == 4  # never over the AWS limit
    assert api.real_cost({"quote": {}}, {"status": "done", "took_seconds": 1800, "helper_seconds": 1800}) == round(api.GPU_RATE, 2)


def test_people_look_right_place_choice_and_thumbnail_words(api, monkeypatch):
    """👥 The painter gets how the people look · 📍 graph / circle / number: middle or corner · 🖼️ own thumbnail words."""
    seen = []
    monkeypatch.setattr(api, "_seedream", lambda prompt, refs=(): seen.append(prompt) or b"x")
    monkeypatch.setattr(api, "PAINTER", "seedream")
    api.draw_one("RSF fighters ride through a village in Darfur", "photo")
    assert "never a metal helmet" in seen[0] and "never South Asian" in seen[0]
    api.draw_one("a cat on a roof", "photo")
    assert "If people are in the picture" not in seen[1]
    api._put("studio/config/people.json", {"Mahdist army": "white patched tunics"})
    assert "white patched tunics" in api.people_looks("the Mahdist army at Gallabat")
    g = {"type": "ring", "percent": 40, "label": "a"}
    assert api.gfx_clean({**g, "spot": "middle"})["spot"] == "middle" and "spot" not in api.gfx_clean({**g, "spot": "left"})
    assert "spot" not in api.gfx_clean({"type": "place", "name": "Asmara", "spot": "middle"})
    job = api.validate({"kind": "video", "style": "docu", "thumb_text": "  ውግእ   ጋላባት ", "scenes": [{"text": "x", "motion": False}]})
    assert job["thumb_text"] == "ውግእ ጋላባት"


def test_prices_learn_from_real_costs(api):
    """📈 Dec 25 (Fik: "the system should calculate everything for me"): 3 finished videos that cost 1.3 x our guess → the next price is higher."""
    scenes = [{"text": "ሓደ ግዜ", "seconds": 30, "motion": False}] * 10
    before = api.quote({"kind": "video", "style": "docu", "scenes": scenes}, minimum=0)
    want = before["cost_usd"] * 1.3
    try:
        for n in range(3):
            assert api.learn_costs() == n
            jid = f"1225-10000{n}-abcde{n}"
            api._put(f"{api.P}jobs/{jid}/job.json", {"kind": "video", "quote": before})
            secs = (want / api.GPU_RATE * 3600) - 180 - (before.get("pictures") or 0) * 0.035 / api.GPU_RATE * 3600
            api._put(f"{api.P}jobs/{jid}/status.json", {"status": "done", "took_seconds": secs})
        assert api.learn_costs() == 3
        api.load_prices()
        assert api.COST_FIX["fix"] == pytest.approx(1.3, abs=0.02)
        after = api.quote({"kind": "video", "style": "docu", "scenes": scenes}, minimum=0)
        assert after["cost_usd"] == pytest.approx(want, abs=0.03) and after["price_usd"] > before["price_usd"]
        assert call(api, "GET", "/studio/prices", key=None)[1]["cost"]["fix"] == api.COST_FIX["fix"]
    finally:
        api.COST_FIX.update(fix=1.0, info={})


def test_payment_split(api):
    """💳 The customer's sales tax is never our money; Stripe's exact fee is used when we know it."""
    v = api.paid_view({"amount_usd": 10.75, "tax_usd": 0.75})
    assert v["paid_usd"] == 10.0 and v["card_fee_usd"] == 0.94 and not v["fee_exact"]
    assert api.paid_view({"amount_usd": 10, "fee_usd": 1.1})["card_fee_usd"] == 1.1 and api.paid_view({})["card_fee_usd"] == 0


def _qwen_text(api, monkeypatch, said, slow=0):
    asked = []

    def qwen(payload, timeout, check=False, need=None, plain=False):
        asked.append("small" if check else "max")
        time.sleep(slow)
        if isinstance(said, Exception):
            raise said
        return {"choices": [{"message": {"content": said}}]}
    monkeypatch.setattr(api, "TEXT_AI", "qwen")
    monkeypatch.setattr(api, "_qwen", qwen)
    monkeypatch.setattr(api, "_openai", lambda *a, **k: asked.append("openai") or {"choices": [{"message": {"content": '["ካልእ ኣርእስቲ", "ሓዲሽ ኣርእስቲ"]'}}]})
    return asked


def test_every_text_job_asks_qwen_first(api, monkeypatch):
    """💲 Dec 25 (Fik: "I need all Qwen please"): scripts, titles, subtitles, sample photos; OpenAI only when Qwen fails or uses the wrong language."""
    asked = _qwen_text(api, monkeypatch, '["ኲናት ሱዳን", "ሓይሊ ዳርፉር", "ታሪኽ ሱዳን"]')
    assert call(api, "POST", "/studio/titles", {"lang": "ti", "text": "ብ2003"})[1]["titles"][0] == "ኲናት ሱዳን" and asked == ["max"]
    asked = _qwen_text(api, monkeypatch, '["War in Sudan", "Darfur", "History"]')  # English instead of Tigrinya
    assert call(api, "POST", "/studio/titles", {"lang": "ti", "text": "ብ2003"})[1]["titles"][0] == "ካልእ ኣርእስቲ" and asked == ["max", "openai"]
    asked = _qwen_text(api, monkeypatch, RuntimeError("no credit"))
    assert call(api, "POST", "/studio/translate", {"lang": "ti", "lines": ["ሓደ", "ክልተ"]})[0] == 200 and asked == ["max", "openai"]
    asked = _qwen_text(api, monkeypatch, '{"title": "ገመል", "scenes": [{"text": "ሓደ ገመል ነበረ።", "draw": "a camel"}]}')
    r = api.write_script({"idea": "a happy camel", "kind": "movie", "lang": "ti", "minutes": 0.5}, {"sub": "q1", "admin": False})
    assert r["scenes"][0]["text"] == "ሓደ ገመል ነበረ።" and asked == ["max"]


def test_slow_qwen_never_blocks_the_customer(api, monkeypatch):
    asked = _qwen_text(api, monkeypatch, "late", slow=12)
    t = time.time()
    assert "ሓዲሽ" in api._gpt_text("", [{"role": "user", "content": "x"}], ["m"], time.time() + 9) and time.time() - t < 9.5 and asked == ["max", "openai"]
    asked = _qwen_text(api, monkeypatch, "in time", slow=5)  # OpenAI started too, but Qwen still wins
    assert api._gpt_text("", [{"role": "user", "content": "x"}], ["m"], time.time() + 9) == "in time" and asked == ["max", "openai"]


def test_stripe_adds_the_sales_tax(api, monkeypatch):
    """🏛️ Dec 25: every payment page asks Stripe to add and pay the sales tax; an account without it still takes payments, and the owner sees why."""
    sent, refuse = [], [False]

    def fake(path, fields):
        sent.append(fields)
        if refuse[0] and "managed_payments[enabled]" in fields and (refuse[0] == "all" or fields["managed_payments[enabled]"] == "true"):
            raise RuntimeError("Stripe: accept the Managed Payments terms")
        return {"url": "https://pay"}
    monkeypatch.setattr(api, "stripe", fake)
    assert api.pay_page({"mode": "payment"})["url"] == "https://pay" and len(sent) == 1
    assert sent[0]["managed_payments[enabled]"] == "true" and sent[0]["line_items[0][price_data][tax_behavior]"] == "exclusive"
    assert api._get(api.P + "config/stripe_tax.json")["on"] is True
    refuse[0] = True
    assert api.pay_page({"mode": "payment"})["url"] == "https://pay" and sent[-1]["managed_payments[enabled]"] == "false"  # on by default in our account: it must say no itself
    assert "terms" in api._get(api.P + "config/stripe_tax.json")["why"]
    refuse[0] = "all"  # an account that doesn't know the setting: the plain page
    assert api.pay_page({"mode": "payment"})["url"] == "https://pay" and "managed_payments[enabled]" not in sent[-1]
    refuse[0] = False
    monkeypatch.setattr(api, "PAYMENTS", "live")
    for plan, code in (("education", "txcd_10103000"), ("creator", "txcd_10105002"), ("both", "txcd_10105002")):  # 🏛️ parents = personal use
        r = api.plan_checkout({"plan": plan}, {"sub": "u1", "email": "a@b.c", "admin": False}, "https://x")
        assert r["statusCode"] == 200 and sent[-1]["line_items[0][price_data][product_data][tax_code]"] == code


def test_fewer_pictures(api, monkeypatch):
    """💰 Dec 25 (Fik: "add the fewer images"): one picture stays for two scenes next to each other; drawn and paid once, the camera turns halfway."""
    drawn = []

    class Lam:
        def invoke(self, FunctionName, InvocationType, Payload):
            t = json.loads(Payload).get("hehu_preview")
            if t["item"] != "describe":
                drawn.append(t["item"])
                k = int(t.get("try") or 0)
                api._put(api._pv(t["pid"], f"items/{t['item']}.json"), {"status": "done", "key": f"studio/uploads/prev-{t['pid']}-{t['item']}-{k}.png", "try": k})
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: Lam() if svc == "lambda" else real(svc, **kw))
    texts = [f"ሰላም {i}" for i in range(12)]
    plan = lambda: {"characters": [], "opening": "", "closing": "", "lesson": "", "moment": None, "scenes": [
        {"draw": f"scene {i}", "who": ["p1"], "value": 5 if i == 4 else 2, "joins": i in (2, 7), "caption": "ጋላባት" if i == 9 else "", "same_as": None} for i in range(12)]}
    for kind in ("docu", "movie", "news", "ad", "anim"):
        for few in (True, False):
            drawn.clear()
            code, b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": kind, "scenes": texts, "samples": False, "fewer": few,
                                                           "draws": ["", "", "", "", "", "", "", "", "", "", "", "my own words"]})
            pid = b["id"]
            api._plan_done_or_next(pid, api._get(api._pv(pid, "state.json")), plan())
            for _ in range(8):
                code, v = call(api, "GET", f"/studio/preview/{pid}")
            sc = v["scenes"]
            assert all(x["status"] == "done" for x in sc)
            if not few:
                assert len(drawn) == 12 and v["shared"] == 0 and not any(x["turn"] for x in sc)
                continue
            twins = [i for i, x in enumerate(sc) if x.get("reused")]
            assert 3 <= len(twins) <= 4 and len(drawn) == 12 - len(twins) and v["shared"] == len(twins) and {2, 7} <= set(twins)
            assert not {4, 5, 9, 11} & set(twins) and sc[4]["value"] == 5  # big action, a new place and own words keep their own picture
            for i in twins:
                assert sc[i]["key"] == sc[i - 1]["key"] and {sc[i]["move"], sc[i - 1]["move"]} == {"pan_left", "pan_right"} and i - 1 not in twins and sc[i]["value"] == 1
            job = {"kind": "video", "style": kind, "scenes": [{"text": t, "image": x["key"], "seconds": 8, "motion": False} for t, x in zip(texts, sc)], "pv_ids": []}
            assert api.quote(job)["pictures"] == 12 - len(twins)
            # 🔄 the picture is drawn again → both halves show the new one, still one drawing
            call(api, "POST", f"/studio/preview/{pid}/redraw", {"item": "pic_1"})
            code, v = call(api, "GET", f"/studio/preview/{pid}")
            assert v["scenes"][1]["key"].endswith("-1.png") and v["scenes"][2]["key"] == v["scenes"][1]["key"]


def test_fewer_pictures_samples(api):
    scs = [{"draw": "x", "turn": True, "same_as": i - 1 if i % 2 else None} for i in range(20)]
    assert all(i % 2 == 0 for i in api.sample_scenes(20, [], scs)) and len(api.sample_scenes(20, [], scs)) == api.SAMPLE_SCENES


def test_news_story_with_several_photos(api):
    """📰 Dec 25: 1 story with 3 photos = 3 scenes but no logo break inside; the AI mark only for news."""
    sc = [{"text": "ሰላም", "image": f"studio/uploads/{i}.jpg", "seconds": 10, "motion": False, "news_no": n} for i, n in enumerate((1, 1, 1, 2))]
    one = api.quote({"kind": "video", "style": "news", "scenes": sc, "transitions": True})
    old = api.quote({"kind": "video", "style": "news", "scenes": [{k: v for k, v in x.items() if k != "news_no"} for x in sc], "transitions": True})
    assert 2 <= old["seconds"] - one["seconds"] <= 3 and one["pictures"] == 0  # own photos are free
    j = api.validate({"kind": "video", "style": "news", "scenes": sc, "ai_mark": True})
    assert [x["news_no"] for x in j["scenes"]] == [1, 1, 1, 2] and j["ai_mark"] is True
    j = api.validate({"kind": "video", "style": "docu", "scenes": sc, "ai_mark": True})
    assert "ai_mark" not in j and "news_no" not in j["scenes"][0]
    jid = "1225-230000-abcdef"
    api._put(f"{api.P}jobs/{jid}/segs/index.json", {"pieces": [{"dur": 10}] * 3 + [{"dur": 1.5}, {"dur": 10}]})
    got = api.scene_list(jid, {"style": "news", "transitions": True, "scenes": sc})
    assert [x["n"] for x in got] == [1, 2, 3, None, 4]


def test_similar_pictures(api, monkeypatch):
    """🔁 Dec 25: after one fix — which other scenes show the same people? Never the fixed one, never a scene that isn't there."""
    rows = [{"n": i, "text": f"scene {i}", "draw": "RSF fighters"} for i in range(1, 6)]
    asked = []
    monkeypatch.setattr(api, "_gpt_text", lambda s, m, *a, **k: asked.append(m[0]["content"]) or '{"about": "RSF fighters", "scenes": [2, 3, 4, 99, "x"]}')
    code, r = call(api, "POST", "/studio/picture/similar", {"n": 3, "fix": "head wrap, no helmet", "scenes": rows})
    assert code == 200 and r == {"about": "RSF fighters", "scenes": [2, 4]} and "no helmet" in asked[0]
    assert call(api, "POST", "/studio/picture/similar", {"n": 1, "fix": "", "scenes": rows})[1]["scenes"] == []

    def down(*a, **k):
        raise RuntimeError("busy")
    monkeypatch.setattr(api, "_gpt_text", down)
    assert call(api, "POST", "/studio/picture/similar", {"n": 3, "fix": "x", "scenes": rows}) == (200, {"about": "", "scenes": []})


# ---------- 💰 Dec 26: half the cost for long movies · ⭐ credit always counts · 10% off with a plan ----------
def _film(n=60, **kw):
    return {"kind": "video", "style": "docu", "voice": "hana", "scenes": [{"text": "ሰላም ዓለም " * 9, "image": None, "draw": "a hill", "motion": i < 3, "seconds": 10} for i in range(n)], **kw}


def test_painter_switch_changes_painter_and_price(api, monkeypatch):
    api.load_prices(force=True)
    lite = api.quote(_film())
    asked = []

    class R:
        def __init__(self, b): self.b = b
        def read(self): return self.b
        def __enter__(self): return self
        def __exit__(self, *a): return False

    def web(req, timeout=0):
        asked.append(json.loads(req.data))
        if asked[-1]["model"].endswith("flash") and len(asked) > 2:
            raise OSError("busy")
        return R(json.dumps({"data": [{"b64_json": base64.b64encode(b"\x89PNGx").decode()}], "usage": {}}).encode())
    monkeypatch.setattr(api.urllib.request, "urlopen", web)
    monkeypatch.setattr(api, "_SECRETS", {"openrouter_key": "k"})
    api._seedream("a hill")
    assert asked[-1]["model"].endswith("lite") and "resolution" not in asked[-1]
    api._put("studio/config/painter.json", {"painter": "flash"})
    api.load_prices(force=True)
    api._seedream("a hill")
    assert asked[-1]["model"].endswith("flash") and asked[-1]["resolution"] == "2K"
    api._seedream("a hill")  # Flash does not answer → Lite draws it
    assert [a["model"].rsplit("-", 1)[-1] for a in asked[-2:]] == ["flash", "lite"]
    flash = api.quote(_film())
    assert lite["cost_usd"] - flash["cost_usd"] == pytest.approx(60 * 0.017 * 1.3, abs=0.02) and flash["price_usd"] < lite["price_usd"]
    assert api.prices_public()["painter"] == "flash"
    api._put("studio/config/painter.json", {"painter": "lite"})
    api.load_prices(force=True)


def test_no_hurry_is_cheaper_and_uses_one_machine(api, monkeypatch):
    api.load_prices(force=True)
    monkeypatch.setattr(api, "ASYNC_WAKE", False)
    std, slow = api.quote(_film()), api.quote(_film(delivery="nohurry"))
    assert slow["delivery"] == "nohurry" and slow["price_usd"] < std["price_usd"] and slow["ready_in_minutes"] > std["ready_in_minutes"]
    assert api.validate(_film(3, delivery="nohurry"))["delivery"] == "nohurry" and api.validate(_film(3, delivery="x"))["delivery"] == "standard"
    for k in range(3):
        jid = f"1226-06000{k}-aaaaa{k}"
        api._put(f"studio/jobs/{jid}/job.json", _film(delivery="nohurry", quote=slow))
        api.put_in_line(jid)
    assert api.videos_waiting() == 3 and api.machines_wanted() == 1  # three long films: still one machine
    short = _film(4)
    short["scenes"] = [{**x, "motion": False} for x in short["scenes"]]  # (a film nobody has to help with)
    api._put("studio/jobs/1226-060009-bbbbbb/job.json", {**short, "quote": api.quote(short)})
    api.put_in_line("1226-060009-bbbbbb")
    assert api.machines_wanted() == 2  # a normal customer never waits for them
    assert api.line_position("1226-060002-aaaaa2")["before"] == 3 and api.line_position("1226-060009-bbbbbb")["before"] == 0


def _stripe_books(acc, monkeypatch):
    """A pretend Stripe: payment pages are open until paid or closed."""
    pages = {}

    def fake(path, fields):
        if path.endswith("/expire"):
            sid = path.split("/")[2]
            if pages[sid]["status"] != "open":
                raise RuntimeError(f'Stripe: Only Checkout Sessions with a status in ["open"] can be expired. This Session has a status of `{pages[sid]["status"]}`.')
            pages[sid]["status"] = "expired"
            return {}
        sid = f"cs_{len(pages)}"
        pages[sid] = {"status": "open", "cents": int(fields["line_items[0][price_data][unit_amount]"]), "job": fields.get("metadata[job_id]")}
        return {"id": sid, "url": "https://checkout.stripe.com/c/pay/" + sid}
    monkeypatch.setattr(acc, "stripe", fake)
    monkeypatch.setattr(acc, "PAYMENTS", "live")
    monkeypatch.setattr(acc, "ASYNC_WAKE", False)
    monkeypatch.setattr(acc, "_SECRETS", {"stripe_secret": "x", "stripe_webhook": "whsec_abc"})

    def pay(sid):
        assert pages[sid]["status"] == "open"
        pages[sid]["status"] = "complete"
        raw, ts = json.dumps({"type": "checkout.session.completed", "data": {"object": {"id": sid, "payment_status": "paid", "amount_total": pages[sid]["cents"],
                              "metadata": {"job_id": pages[sid]["job"]}}}}), str(int(time.time()))
        sig = hmac.new(b"whsec_abc", f"{ts}.{raw}".encode(), hashlib.sha256).hexdigest()
        r = acc.handler({"rawPath": "/studio/stripe/webhook", "requestContext": {"http": {"method": "POST"}}, "headers": {"stripe-signature": f"t={ts},v1={sig}"}, "body": raw})
        assert r["statusCode"] == 200
    return pages, pay


def test_credit_always_counts_and_comes_back(acc, monkeypatch):
    """⭐ $18 credit on a dearer video: the card pays the rest; an unfinished payment gives the credit back; nothing is used twice."""
    pages, pay = _stripe_books(acc, monkeypatch)
    sub = str(uuid.uuid4())
    t = token(acc, sub, "plan@test.com")
    ucall(acc, "GET", "/studio/me", t)
    sub = next(p["sub"] for p in acc.all_profiles() if p["email"] == "plan@test.com")
    acc.set_plan(sub, "creator", credit_add=18.0)
    money = lambda: (lambda m: (m["credit_usd"], m["credit_waiting_usd"]))(ucall(acc, "GET", "/studio/me", t)[1])
    assert ucall(acc, "GET", "/studio/me", t)[1]["discount_pct"] == 10
    monkeypatch.setattr(acc, "validate", lambda d: _film(80))
    code, a = ucall(acc, "POST", "/studio/jobs", t, {})
    full = acc.quote(_film(80))["price_usd"]
    price = a["quote"]["price_usd"]
    assert code == 200 and price == pytest.approx(full * 0.9, abs=0.01) and price > 18  # 10% off with the plan
    assert pages["cs_0"]["cents"] == round((price - 18) * 100) and money() == (0, 18)
    # a second order while the first payment page is still open: the first page is closed, its credit moves over
    a2 = ucall(acc, "POST", "/studio/jobs", t, {})[1]
    assert pages["cs_0"]["status"] == "expired" and pages["cs_1"]["cents"] == pages["cs_0"]["cents"] and money() == (0, 18)
    # the first one again → counted again, never two open pages with the same credit
    b = ucall(acc, "POST", f"/studio/jobs/{a['id']}/pay", t)[1]
    assert b["checkout_url"] and [p["status"] for p in pages.values()] == ["expired", "expired", "open"]
    pay("cs_2")
    assert money() == (0, 0)  # really used
    job = acc._get(f"studio/jobs/{a['id']}/job.json")
    assert job["payment"]["credit_usd"] == 18 and acc.paid_view(job["payment"])["credit_usd"] == 18
    # paid but Stripe's message is late: the page can't be closed, so the credit is NOT given back
    acc.set_plan(sub, None, credit_add=18.0)
    c = ucall(acc, "POST", f"/studio/jobs/{a2['id']}/pay", t)[1]
    assert c["checkout_url"] and money() == (0, 18)
    pages["cs_3"]["status"] = "complete"
    assert ucall(acc, "POST", f"/studio/jobs/{a2['id']}/pay", t)[0] == 409 and money() == (0, 18)
    ucall(acc, "POST", "/studio/jobs", t, {})
    assert pages["cs_4"]["cents"] == round(price * 100)  # no credit left for this one
    # a payment that was never finished: after a day the credit is back by itself
    pages["cs_3"]["status"] = "expired"
    prof = acc._get(f"studio/users/{sub}/profile.json")
    prof["holds"][a2["id"]]["at"] -= 25 * 3600
    acc._put(f"studio/users/{sub}/profile.json", prof)
    assert money() == (18, 0)
    # enough credit for everything: no card at all, also from "Pay again"
    acc.set_plan(sub, None, credit_add=100.0)
    d = ucall(acc, "POST", f"/studio/jobs/{a2['id']}/pay", t)[1]
    assert d["paid_with_credit"] == price and money()[0] == pytest.approx(118 - price, abs=0.01)


def test_credit_part_never_makes_a_tiny_card_payment(api):
    assert api.credit_part(20, 18) == 18 and api.credit_part(18.2, 18) == 17.7 and api.credit_part(5, 18) == 5 and api.credit_part(5, 0) == 0
    assert api.customer_off({"plan": "creator", "discount_pct": 25}) == 25 and api.customer_off({"plan": "education"}) == 0


def test_big_graphic_scenes_are_drawn_calm(api, monkeypatch):
    """📈 Dec 26 (Fik): the painter leaves room for a big graphic, only in its own scenes; a strange list is harmless."""
    said = []

    def fake(path, payload=None, **kw):
        said.append(payload["messages"][1]["content"])
        return {"choices": [{"message": {"content": json.dumps({"characters": [], "scenes": [{"draw": "x"}] * 4})}}]}
    monkeypatch.setattr(api, "_openai", fake)
    story = {"title": "T", "lang": "ti", "kind": "docu", "scenes": [f"scene {i}" for i in range(8)], "big": [2, 6]}
    api.describe_pictures(story, 0, 4)
    api.describe_pictures(story, 4, 8, known=[])
    api.describe_pictures({**story, "big": []}, 0, 4)
    assert "BIG GRAPHIC: scene 2 will" in said[0] and "BIG GRAPHIC: scene 6 will" in said[1] and "BIG GRAPHIC" not in said[2]

    class Later:
        def invoke(self, **kw):
            pass
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: Later() if svc == "lambda" else real(svc, **kw))
    code, r = call(api, "POST", "/studio/preview", {"title": "T", "lang": "ti", "kind": "docu", "scenes": ["a", "b"], "big": [2, 9, "x", None, True, 2]})
    assert code == 200 and api._get(api._pv(r["id"], "state.json"))["story"]["big"] == [2]


def test_every_part_of_a_long_story_starts_with_the_same_words(api, monkeypatch):
    """💰 the AI charges ~5% for words it just read: so the part's own instruction comes last."""
    seen = []

    def fake(path, payload, timeout=0):
        seen.append(payload["messages"])
        return {"choices": [{"message": {"content": json.dumps({"scenes": [{"draw": "x"}] * 16})}}]}
    monkeypatch.setattr(api, "_openai", fake)
    story = {"lang": "ti", "title": "T", "scenes": [f"ሰላም {i}" for i in range(60)]}
    for lo in (20, 36):
        api.describe_pictures(story, lo, lo + 16, known=[{"id": "c1", "name": "Ruby", "look": "a rabbit"}])
    a, b = seen
    assert a[0] == b[0] and a[1]["content"].split("THIS PART ONLY")[0] == b[1]["content"].split("THIS PART ONLY")[0]
    assert "scenes 21 to 36" in a[1]["content"] and "scenes 37 to 52" in b[1]["content"]


def test_open_website_with_the_fake_card_gives_nothing_away(acc, monkeypatch):
    """🔒 Dec 26: no password on the website + Stripe in test mode: a stranger can't get videos or credit with the card 4242…; approved testers can."""
    _stripe_books(acc, monkeypatch)
    monkeypatch.setattr(acc, "PAYMENTS", "test")
    t = token(acc, str(uuid.uuid4()), "stranger@test.com")
    assert ucall(acc, "GET", "/studio/me", t)[1]["can_order"] is False
    assert ucall(acc, "POST", "/studio/jobs", t, {"kind": "voice", "text": "ሰላም"})[0] == 403
    assert ucall(acc, "POST", "/studio/plan", t, {"plan": "creator"})[0] == 403
    call(acc, "POST", "/studio/admin/users", {"email": "stranger@test.com", "status": "approved"})
    assert ucall(acc, "POST", "/studio/jobs", t, {"kind": "voice", "text": "ሰላም"})[1]["checkout_url"]
    monkeypatch.setattr(acc, "PAYMENTS", "live")  # real money: everybody may order
    assert ucall(acc, "GET", "/studio/me", token(acc, str(uuid.uuid4()), "new@test.com"))[1]["can_order"] is True


# ---------- 🏔️ Dec 26: Oregon ----------
class West:
    """A pretend Oregon."""
    def __init__(self, fail=""):
        self.on, self.asked, self.fail = [], [], fail

    def describe_instances(self, **kw):
        return {"Reservations": [{"Instances": [{"InstanceId": i} for i in self.on]}]}

    def describe_subnets(self, **kw):
        return {"Subnets": [{"SubnetId": f"sn-{z}", "AvailabilityZone": f"us-west-2{z}"} for z in "abc"]}

    def describe_spot_price_history(self, **kw):
        now = datetime.now(timezone.utc)
        return {"SpotPriceHistory": [{"InstanceType": t, "AvailabilityZone": f"us-west-2{z}", "SpotPrice": p, "Timestamp": now}
                                     for t, z, p in (("g6e.2xlarge", "a", "1.31"), ("g6e.2xlarge", "b", "1.17"), ("g6e.2xlarge", "c", "2.10"), ("g6e.xlarge", "a", "0.90"))]}

    def describe_images(self, **kw):
        return {"Images": [{"ImageId": "ami-west", "CreationDate": "2026", "State": "available"}]}

    def run_instances(self, **kw):
        self.asked.append(kw)
        if self.fail:
            raise RuntimeError(self.fail)
        self.on.append(f"i-{len(self.asked)}")


def _oregon(api, monkeypatch, mode, fail=""):
    west, east = West(fail), []
    monkeypatch.setattr(api, "_WEST", [west])
    monkeypatch.setattr(api, "ASYNC_WAKE", False)
    monkeypatch.setattr(api, "workers_on", lambda: len(east))

    class East:
        def describe_subnets(self, **kw):
            return {"Subnets": [{"SubnetId": "e"}]}

        def run_instances(self, **kw):
            east.append(kw)
    monkeypatch.setattr(api, "ec2", East())
    monkeypatch.setattr(api, "latest_ami", lambda: "ami-east")
    api._put("studio/config/oregon.json", {"mode": mode})
    api.load_prices(force=True)
    return west, east


def _slow(api, n, **more):
    jid = f"1226-09000{n}-cccc0{n}"
    job = _film(delivery="nohurry", owner="u1", **more)
    job["quote"] = {**api.quote(job), **({"owner_video": True} if more.get("mine") else {})}
    api._put(f"studio/jobs/{jid}/job.json", job)
    api.start_job(jid, job["quote"])
    return jid


def _line(api, q):
    return [o["Key"].rsplit("/", 1)[-1] for o in api.s3.list_objects_v2(Bucket=api.BUCKET, Prefix=f"studio/{q}/").get("Contents", [])]


@pytest.fixture()
def west_off(api):
    yield
    api._put("studio/config/oregon.json", {"mode": "off"})
    api._put("studio/worker/oregon.json", {})
    for q in ("queue/", "queue_fast/", "queue_slow/", "queue_oregon/", "worker/on/", "parts_open/", "worker/started", "worker/warm"):
        for o in api.s3.list_objects_v2(Bucket=api.BUCKET, Prefix="studio/" + q).get("Contents", []):
            api.s3.delete_object(Bucket=api.BUCKET, Key=o["Key"])
    api.load_prices(force=True)


def test_oregon_makes_the_no_hurry_films(api, monkeypatch, west_off):
    west, east = _oregon(api, monkeypatch, "on")
    jid = _slow(api, 1)
    assert _line(api, "queue_oregon") == [jid] and not _line(api, "queue_slow") and len(west.asked) == 1 and not east  # no Virginia machine for it
    ask = west.asked[0]
    assert ask["SubnetId"] == "sn-b" and ask["InstanceMarketOptions"]["MarketType"] == "spot" and ask["ImageId"] == "ami-west"  # the cheapest zone
    ud = ask["UserData"]
    assert ud.startswith("#!/bin/bash\nexport AWS_DEFAULT_REGION=us-east-1") and "HEHU_PLACE=oregon HEHU_RATE=1.17 WORKER_ID=oregon-$(hostname)" in ud and "boot.sh" in ud
    assert api.line_position(jid)["before"] == 0
    _slow(api, 2)
    assert len(west.asked) == 1  # one after another on the same machine
    api.oregon_note(started_at=0)
    _slow(api, 3)
    assert len(west.asked) == 2 and not east  # three films: a second machine
    normal = _film(4)
    normal["scenes"] = [{**x, "motion": False} for x in normal["scenes"]]
    api._put("studio/jobs/1226-090009-dddddd/job.json", {**normal, "quote": api.quote(normal)})
    api.start_job("1226-090009-dddddd", {})
    assert len(east) == 1 and _line(api, "queue") == ["1226-090009-dddddd"]  # both Oregon machines have work: Virginia is the back-up


def test_oregon_has_no_machine_then_virginia(api, monkeypatch, west_off):
    west, east = _oregon(api, monkeypatch, "on", fail="InsufficientInstanceCapacity")
    a = _slow(api, 1)
    assert len(west.asked) == 3 and all(x["SubnetId"] != "sn-c" for x in west.asked)  # every zone, never the one over $1.80
    assert _line(api, "queue_slow") == [a] and not _line(api, "queue_oregon") and len(east) == 1
    _slow(api, 2)
    assert len(west.asked) == 3 and len(_line(api, "queue_slow")) == 2  # it rests 30 minutes before Oregon is asked again


def test_oregon_test_mode_only_for_the_owner(api, monkeypatch, west_off):
    west, east = _oregon(api, monkeypatch, "test")
    assert api.quote(_film(delivery="nohurry"))["gpu_rate"] == api.GPU_RATE  # prices stay
    _slow(api, 1)
    assert not west.asked and len(east) == 1
    _slow(api, 2, mine=True)
    assert len(west.asked) == 1 and len(_line(api, "queue_oregon")) == 1
    assert json.loads(api.warm({"sub": "o", "admin": True})["body"])["worker"] == "oregon"


def test_oregon_price_and_true_cost(api, monkeypatch, west_off):
    before = api.quote(_film(delivery="nohurry"))
    _oregon(api, monkeypatch, "on")
    q, std = api.quote(_film(delivery="nohurry")), api.quote(_film())
    assert q["gpu_rate"] == 1.46 and q["cost_usd"] < before["cost_usd"] and q["price_usd"] < before["price_usd"] and std["gpu_rate"] == api.GPU_RATE
    assert api.quote(_film(delivery="nohurry", presenter={"mode": "ends"}))["gpu_rate"] == api.GPU_RATE
    st = {"status": "done", "took_seconds": 3600 - 180}
    job = {"kind": "video"}
    assert api.real_cost(job, st) == 2.24 and api.real_cost(job, {**st, "gpu_rate": 1.17, "oregon_usd": 0.5}) == 1.67


def test_owner_sees_the_oregon_cost(api, monkeypatch, west_off):
    """🏔️ Dec 26 (Fik: "is this price correct with Oregon?"): his own film costs less there; the customer price never moves, and a cheap
    Oregon film does not teach Virginia's prices to be too low."""
    a, b = api.quote(_film()), api.quote(_film(), own_rate=1.44)
    assert b["price_usd"] == a["price_usd"] and b["cost_usd"] == a["cost_usd"] and "cost_own_usd" not in a and b["cost_own_usd"] < a["cost_usd"]
    slow, same = api.quote(_film(delivery="nohurry"), own_rate=1.44), api.quote(_film(delivery="nohurry"), own_rate=api.GPU_RATE)
    assert same["cost_own_usd"] == same["cost_usd"] and slow["cost_own_usd"] <= b["cost_own_usd"]  # (Standard: the 2nd Oregon machine helps)
    film = _film(delivery="nohurry")
    q = api.quote(film)
    secs = 3600
    for k in range(3):
        api._put(f"studio/jobs/1226-1000{k}0-aaaaaa/job.json", {**film, "quote": q})
        api._put(f"studio/jobs/1226-1000{k}0-aaaaaa/status.json", {"status": "done", "took_seconds": secs, "gpu_rate": 1.1})
    assert api.learn_costs() == 3
    cheap = api._get("studio/config/cost_learned.json")["fix"]
    for k in range(3):
        api._put(f"studio/jobs/1226-1000{k}0-aaaaaa/status.json", {"status": "done", "took_seconds": secs})
    api.learn_costs()
    assert api._get("studio/config/cost_learned.json")["fix"] == cheap


def test_oregon_machine_disappears(api, monkeypatch, west_off):
    west, east = _oregon(api, monkeypatch, "on")
    a, b = _slow(api, 1), _slow(api, 2)
    now = time.time()
    for jid in (a, b):
        api.s3.delete_object(Bucket=api.BUCKET, Key=f"studio/queue_oregon/{jid}")
        api._put(f"studio/jobs/{jid}/status.json", {"id": jid, "status": "running", **({"oregon_left_at": now - 100} if jid == b else {})})
    api._put("studio/worker/on/oregon-1.json", {"job": a, "place": "oregon", "iid": "i-gone", "since": now - 3800, "at": now - 200, "rate": 1.2})
    api._put("studio/worker/on/oregon-2.json", {"job": b, "place": "oregon", "iid": "i-gone2", "since": now - 3800, "at": now - 200, "rate": 1.2})
    assert api.jobs_running() == [] and api.oregon_lost() == [a]  # b was handed back already: Virginia is making it
    st = api._get(f"studio/jobs/{a}/status.json")
    assert st["status"] == "queued" and st["oregon_usd"] == pytest.approx(1.2, abs=0.01) and _line(api, "queue_slow") == [a]
    assert not api.oregon_beats()


def _order(api, n, **more):
    jid = f"1231-09000{n}-eeee0{n}"
    job = {**_film(owner="fik", email="fik@test.com", title="ኣል ፋሽቃ"), **more}
    job["quote"] = {**api.quote(job), "owner_video": True, **more.get("quote", {})}
    api._put(f"studio/jobs/{jid}/job.json", job)
    api.start_job(jid, job["quote"])
    return jid


def test_oregon_first_for_every_film(api, monkeypatch, west_off):
    """🏔️ Dec 31 (Fik: "start with Oregon because it's cheap, as a backup use Virginia" + "2 spot GPU, use those first")."""
    west, east = _oregon(api, monkeypatch, "test")
    monkeypatch.setattr(api, "helpers_worth", lambda jid, every_shot=False: 2)
    a = _order(api, 1)
    assert _line(api, "queue_oregon") == [a] and len(west.on) == 2 and not east  # one film: both cheap machines, nothing in Virginia
    for more in ({"presenter": {"id": "x"}}, {"delivery": "fast"}, {"pro_ad": {"parts": []}}, {"kind": "voice"}):
        assert api.for_oregon({"kind": "video", "quote": {"owner_video": True}, **more}), more
    b = _order(api, 2)
    assert _line(api, "queue_oregon") == [a, b] and api.line_position(b)["starts_in_min"] == 10
    c = _order(api, 3)
    assert _line(api, "queue") == [c] and east  # both have a film: Virginia is the back-up
    f = _order(api, 4, delivery="fast")
    assert _line(api, "queue_fast") == [f]
    # both machines are gone and AWS has no other: every film goes to Virginia, each in its own line
    west.on, west.fail = [], "InsufficientInstanceCapacity"
    api.oregon_note(started_at=0)
    api.ensure_worker()
    assert not _line(api, "queue_oregon") and sorted(_line(api, "queue")) == [a, b, c]


def test_virginia_helps_with_much_3d(api, monkeypatch, west_off):
    """🛠️ Dec 31 (Fik: "if there is 3D, Virginia, so that the customer does not wait 3 hours")."""
    west, east = _oregon(api, monkeypatch, "test")
    a = _order(api, 1, quote={"shots_min": 150})
    assert _line(api, "queue_oregon") == [a] and len(west.on) == 2 and len(east) == 2 and api._get("studio/worker/warm.json")["until"] > time.time() + 600
    api.s3.delete_object(Bucket=api.BUCKET, Key=f"studio/queue_oregon/{a}")
    api._put("studio/worker/on/oregon-1.json", {"job": a, "place": "oregon", "at": time.time()})
    api._put(f"studio/parts_open/{a}", {"run": "1", "shots": True})
    api._put(f"studio/parts/{a}/1/todo/shots.json", {"tasks": [{"id": f"s{i}"} for i in range(5)]})
    api._put(f"studio/parts/{a}/1/claim/shots/s0", {})
    assert api.shots_free(a) == 4 and api.virginia_helps() == 2
    for i in range(1, 5):
        api._put(f"studio/parts/{a}/1/claim/shots/s{i}", {})
    assert api.virginia_helps() == 0 and api.ensure_worker() == "running" and len(east) == 2  # nothing left to draw: nobody is started again
    api.oregon_note(started_at=0)
    west.on.clear()
    small = _order(api, 2, quote={"shots_min": 20})
    assert small in _line(api, "queue_oregon") and len(east) == 2  # a little 3D: Oregon alone
    # the helpers' real price is in the true cost
    st = {"status": "done", "took_seconds": 3600 - 180, "gpu_rate": 1.44, "helper_seconds": 7200}
    assert api.real_cost({"kind": "video"}, {**st, "helper_usd": 3.0}) == 4.44 and api.real_cost({"kind": "video"}, st) == 5.92


def test_the_short_is_there_before_the_film(api, monkeypatch, west_off):
    """📣 Dec 31: links on the page while the film is made, one email, never again."""
    sent = []
    monkeypatch.setattr(api, "send_email", lambda to, subject, *a, **k: sent.append(subject) or True)
    _oregon(api, monkeypatch, "off")
    a = _order(api, 5, created=datetime.now(timezone.utc).isoformat())
    early = {"thumbs": [f"studio/jobs/{a}/early/thumb_1_map.jpg"], "short": f"studio/jobs/{a}/early/short.mp4", "said": [{"scene": 1, "text": "x"}]}
    api._put(f"studio/jobs/{a}/status.json", {"id": a, "status": "running", "progress": 40, "early": early})
    r = json.loads(api.get_job(a, {"sub": "fik", "admin": False})["body"])
    assert r["early_ready"] and [d["name"] for d in r["downloads"]] == ["thumb_1_map.jpg", "short.mp4"] and "early" not in r
    assert "early:" + a in api.ready_emails() and any("Start advertising" in s for s in sent)
    n = len(sent)
    assert "early:" + a not in api.ready_emails() and len(sent) == n
    api._put(f"studio/jobs/{a}/status.json", {"id": a, "status": "done", "early": early, "outputs": [f"studio/jobs/{a}/out/video.mp4"]})
    r = json.loads(api.get_job(a, {"sub": "fik", "admin": False})["body"])
    assert "early_ready" not in r and [d["name"] for d in r["downloads"]] == ["video.mp4"]


def test_hundreds_is_a_word_never_a_zero(api):
    """🔤 Dec 26 (Fik: "if it's hundreds of flights, why does it show 0?")."""
    t = "ኣብዚ ዓመት ኣማኢት ናይ ጽዕነት በረራታት ካብ ኢማራት"
    zero = {"type": "count", "from": 0, "to": 0, "label": "ኣማኢት በረራታት", "say": "ኣማኢት ናይ ጽዕነት"}
    g = api.no_zero(api.gfx_clean(zero), t)
    assert g["word"] == "ኣማኢት" and g["label"] == "በረራታት"
    assert api.no_zero(api.gfx_clean(zero), "ብዙሓት በረራታት") is None  # no amount word in the scene: no graphic, never a 0
    assert api.no_zero(api.gfx_clean({**zero, "to": 250, "word": "ኣማኢት"}), t).get("word") is None
    assert api.no_zero(api.gfx_clean({**zero, "from": 90}), t)["from"] == 90  # falls to 0: a real number
    assert api.big_word("Tens of thousands fled") == "Tens of thousands" and api.big_word("the thousandsfold") == ""
    assert api.gfx_clean({"type": "bar", "spot": "middle", "bars": [{"label": "a", "value": 1}, {"label": "b", "value": 2}]})["spot"] == "middle"


def test_graphics_reader_gives_the_word(api, monkeypatch):
    def fake(path, payload=None, **kw):
        return {"choices": [{"message": {"content": json.dumps({"graphics": [
            {"n": 1, "type": "count", "from": None, "to": None, "word": "ኣማኢት", "label": "በረራታት", "say": ""},
            {"n": 2, "type": "count", "from": 0, "to": None, "word": "300", "label": "ሰባት", "say": ""},
            {"n": 3, "type": "count", "from": 0, "to": 0, "label": "x", "say": ""}]})}}]}
    monkeypatch.setattr(api, "_openai", fake)
    out = {x["n"]: x for x in api.gfx_suggest([{"text": "ኣማኢት በረራታት"}, {"text": "ኣሽሓት ሰባት"}, {"text": "ብዙሓት"}], "ti", "docu")}
    assert out[1]["gfx"]["word"] == "ኣማኢት" and "ask" not in out[1]
    assert out[2]["gfx"]["word"] == "ኣሽሓት"  # an invented number is not used
    assert not out.get(3, {}).get("gfx", {}).get("word")


def test_watch_starts_a_machine_when_the_only_one_is_busy(api, monkeypatch):
    """🐞 Dec 26: the training kept one machine busy, one order waited, and the watch thought "1 waiting, 1 machine on = enough"."""
    api._put(api.P + "worker/on/m1.json", {"job": "training", "at": time.time()})
    api.s3.put_object(Bucket=api.BUCKET, Key=api.P + "queue/women", Body=b"")
    asked = []
    monkeypatch.setattr(api, "workers_on", lambda: 1)
    monkeypatch.setattr(api, "ensure_worker", lambda **k: asked.append(1) or "started")
    api.watch(send=False)
    assert asked == [1]
    monkeypatch.setattr(api, "workers_on", lambda: 2)  # both have a machine: nothing more
    api.watch(send=False)
    assert asked == [1]


# ---------- 🎞️ Dec 27: free real clips ----------
def _foot_world(api, monkeypatch, picks, fail=()):
    """Four pretend libraries, a pretend AI, and background runs done at once."""
    import io
    api._SECRETS.update({"pixabay_key": "PIXKEY", "pexels_key": "PEXKEY", "dvids_key": "DVKEY"})
    seen = {"urls": [], "ai": []}
    jpg, mp4 = b"\xff\xd8\xff poster", b"\x00\x00\x00 ftypmp42" + b"v" * 5000

    class R(io.BytesIO):
        headers = {"Content-Type": "video/mp4"}

    def web(req, timeout=0):
        u = req.full_url
        seen["urls"].append(u)
        if any(f in u for f in fail):
            raise OSError("down " + u)
        if "pixabay.com/api" in u:
            v = {"url": "https://cdn.pixabay.com/v.mp4", "width": 1920, "height": 1080, "size": 9000, "thumbnail": "https://cdn.pixabay.com/t.jpg"}
            rows = [{"id": 7, "tags": "sudan, desert, camel", "duration": 14, "pageURL": "https://pixabay.com/videos/id-7/", "user": "Amin", "videos": {"medium": v, "tiny": v}},
                    {"id": 8, "tags": "soldier, ai generated", "duration": 14, "pageURL": "https://pixabay.com/8", "user": "Bot", "videos": {"medium": v}},
                    {"id": 9, "tags": "upright", "duration": 14, "pageURL": "https://pixabay.com/9", "user": "X", "videos": {"medium": {**v, "width": 1080, "height": 1920}}}]
            return R(json.dumps({"hits": rows}).encode())
        if "api.pexels.com" in u:
            assert req.get_header("Authorization") == "PEXKEY"
            f = {"link": "https://videos.pexels.com/1.mp4", "file_type": "video/mp4", "width": 1920, "height": 1080}
            return R(json.dumps({"videos": [{"id": 5, "duration": 9, "url": "https://www.pexels.com/video/market-in-khartoum-5/", "image": "https://images.pexels.com/5.jpg", "user": {"name": "ሰላም"}, "video_files": [f]}]}).encode())
        if "dvidshub.net/search" in u:
            return R(json.dumps({"results": [{"id": "video:3", "title": "Embassy evacuation, Sudan", "duration": 40, "thumbnail": "https://cdn.dvidshub.net/3.jpg", "url": "https://www.dvidshub.net/video/3", "country": "SD"}]}).encode())
        if "dvidshub.net/asset" in u:
            return R(json.dumps({"results": {"image": "https://cdn.dvidshub.net/big.jpg", "files": [{"src": "https://cdn.dvidshub.net/3.mp4", "width": 1280, "height": 720, "size": 5000}, {"src": "https://cdn.dvidshub.net/huge.mp4", "width": 1920, "height": 1080, "size": 10**9}]}}).encode())
        return R(jpg if u.endswith(".jpg") else mp4)
    monkeypatch.setattr(api.urllib.request, "urlopen", web)

    def page(i, title, lic, secs=79):
        return {"pageid": i, "index": i, "title": "File:" + title, "videoinfo": [{"duration": secs, "thumburl": "https://upload.wikimedia.org/t.jpg", "descriptionurl": "https://commons.wikimedia.org/x",
                "derivatives": [{"src": "//upload.wikimedia.org/a.webm", "type": 'video/webm; codecs="vp9"', "width": 1280, "height": 720, "bandwidth": 2e6}],
                "extmetadata": {"LicenseShortName": {"value": lic}, "Artist": {"value": "<b>French army</b>"}, "ImageDescription": {"value": "Evacuation from Khartoum"}}}]}
    monkeypatch.setattr(api, "_commons", lambda p: seen["urls"].append(p["gsrsearch"]) or [page(1, "Evacuation_Sudan.webm", "CC BY 3.0"), page(2, "Shared.webm", "CC BY-SA 4.0"), page(3, "Talk.webm", "CC BY 4.0", 4000)])

    def gpt(system, msgs, models, deadline=None, ok=None, **k):
        seen["ai"].append((system, msgs[0]["content"]))
        a = json.dumps({"scenes": [{"n": 1, "place": "Sudan", "searches": ["Sudan desert", "Sudan"]}, {"n": 2, "place": "Sudan", "searches": ["Khartoum evacuation"]}, {"n": 99, "searches": ["x"]}]}) if "searches" in system else json.dumps({"picks": picks(msgs[0]["content"])})
        assert ok is None or ok(a)
        return a
    monkeypatch.setattr(api, "_gpt_text", gpt)

    class L:
        def invoke(self, FunctionName, InvocationType, Payload):
            api.foot_task(json.loads(Payload)["hehu_foot"])
    monkeypatch.setattr(api, "_lam", lambda: L())
    return seen


def _clip_no(text, words, scene=1):
    return int(re.search(r"clip (\d+): " + words, text.split(f"SCENE {scene}:")[1]).group(1))


def test_free_clips_are_offered_and_copied(api, monkeypatch):
    seen = _foot_world(api, monkeypatch, lambda t: [{"n": 1, "clip": _clip_no(t, "sudan, desert"), "shows": "Desert in Sudan"}, {"n": 2, "clip": _clip_no(t, "Embassy", 2), "shows": "Evacuation"},
                                                    {"n": 2, "clip": _clip_no(t, "sudan, desert")}, {"n": 1, "clip": 999}])
    code, r = call(api, "POST", "/studio/footage", {"kind": "docu", "title": "RSF", "scenes": ["ምድረበዳ", "ካርቱም", "ሰብ"], "skip": [3]})
    assert code == 200
    code, v = call(api, "GET", f"/studio/footage/{r['id']}")
    assert v["status"] == "done" and [(x["n"], x["clip"]["library"]) for x in v["offers"]] == [(1, "Pixabay"), (2, "DVIDS")]
    assert "file" not in v["offers"][0]["clip"] and "KEY" not in json.dumps(v)  # no key, no download address
    listed = seen["ai"][1][1]
    assert "ai generated" not in listed and "upright" not in listed and "Shared" not in listed and "Talk" not in listed and "market in khartoum" in listed and "Evacuation Sudan" in listed
    assert "3. " not in seen["ai"][0][1]  # a scene with an own photo is not searched
    n = len(seen["urls"])
    call(api, "POST", "/studio/footage", {"kind": "docu", "scenes": ["ምድረበዳ", "ካርቱም"]})
    assert len([u for u in seen["urls"][n:] if "asset" not in u]) == 0  # the same searches the same day: not asked again
    # yes → our own copy, then the order
    code, t = call(api, "POST", "/studio/footage/take", {"id": r["id"], "clip": v["offers"][0]["clip"]["id"]})
    assert t["status"] == "ready" and api.FOOT_KEY.fullmatch(t["footage"]["key"]) and api.is_real_photo(t["image"]) and t["footage"]["credit"] == "Amin / Pixabay"
    assert call(api, "GET", f"/studio/footage/take/{t['take']}")[1]["footage"]["key"] == t["footage"]["key"]
    n = len(seen["urls"])
    assert call(api, "POST", "/studio/footage/take", {"id": r["id"], "clip": v["offers"][0]["clip"]["id"]})[1]["footage"]["key"] == t["footage"]["key"] and len(seen["urls"]) == n  # copied once
    assert call(api, "POST", "/studio/footage/take", {"id": r["id"], "clip": "pixabay-666"})[0] == 404
    sc = {"text": "ሰላም", "image": t["image"], "motion": True, "footage": {**t["footage"], "from": 500}}
    job = api.validate({"kind": "video", "style": "docu", "voice": "hana", "scenes": [sc, {"text": "x", "image": "studio/uploads/p.jpg"}]})
    f = job["scenes"][0]["footage"]
    assert f["from"] == 12 and "play" not in f and job["scenes"][0]["motion"] is False and "footage" not in job["scenes"][1]
    base = json.loads(json.dumps(job))
    assert api.edit_changes(job, base) == []
    job["scenes"][0]["footage"]["from"] = 3
    assert api.edit_changes(job, base) == [0]
    for bad in ({"key": "studio/config/prices.json", "credit": "x"}, {"key": f["key"], "credit": ""}):
        with pytest.raises(ValueError):
            api.validate({"kind": "video", "style": "docu", "voice": "hana", "scenes": [{**sc, "footage": bad}]})
    free = api.quote(base)["price_usd"]
    assert free <= api.quote({**base, "scenes": [{**base["scenes"][0], "image": "studio/uploads/prev-1.jpg"}, base["scenes"][1]]})["price_usd"]


def test_free_clips_when_libraries_or_the_ai_fail(api, monkeypatch):
    _foot_world(api, monkeypatch, lambda t: [], fail=("pixabay", "pexels"))
    r = call(api, "POST", "/studio/footage", {"kind": "docu", "scenes": ["a"]})[1]
    assert call(api, "GET", f"/studio/footage/{r['id']}")[1] | {"id": 0} == {"id": 0, "status": "done", "offers": [], "libs": ["Wikimedia", "Pixabay", "Pexels", "DVIDS"]}  # nothing fits = nothing offered
    r = call(api, "POST", "/studio/footage", {"kind": "docu", "scenes": ["ሀ", "ለ"], "n": 2, "words": "Khartoum street"})[1]  # the customer's own search: everything found
    v = call(api, "GET", f"/studio/footage/{r['id']}")[1]
    assert {x["n"] for x in v["offers"]} == {2} and {x["clip"]["library"] for x in v["offers"]} == {"Wikimedia", "DVIDS"}

    def boom(*a, **k):
        raise RuntimeError("https://x/?key=PIXKEY&q=1 busy")
    monkeypatch.setattr(api, "_gpt_text", boom)
    r = call(api, "POST", "/studio/footage", {"kind": "docu", "scenes": ["a"]})[1]
    v = call(api, "GET", f"/studio/footage/{r['id']}")[1]
    assert v["status"] == "failed" and "PIXKEY" not in json.dumps(v)
    assert call(api, "POST", "/studio/footage", {"scenes": []})[0] == 400 and call(api, "GET", "/studio/footage/0123456789ab")[0] == 404


def test_scenes_that_need_no_drawing_never_wait(api, monkeypatch):
    """🐞 Dec 27: a scene with a real clip (or an own photo) stayed "waiting" with drawing words, so the film never got ready to make."""
    _samples_world(api, monkeypatch, lambda s: {"characters": [], "scenes": [{"draw": "A"}, {"draw": "B"}, {"draw": "C"}]})
    b = call(api, "POST", "/studio/preview", {"title": "x", "lang": "ti", "kind": "docu", "scenes": ["ሀ", "ለ", "ሐ"], "skip": [False, True, False]})[1]
    path = f"/studio/preview/{b['id']}"
    call(api, "GET", path)
    v = call(api, "GET", path)[1]
    assert [(x["draw"], x["status"]) for x in v["scenes"]] == [("A", "done"), ("", "waiting"), ("C", "done")] and v["scenes"][1]["own_draw"] == "B" and v["drawn"] == 2
    assert call(api, "POST", path + "/redraw", {"item": "pic_1", "draw": "B"})[0] == 200  # the clip was removed: now it is drawn
    v = call(api, "GET", path)[1]
    assert v["scenes"][1]["draw"] == "B" and v["scenes"][1]["status"] == "done" and v["drawn"] == 3


# ---------- 📣 Dec 27: the professional ad ----------
def _ad_world(api, monkeypatch, answers=()):
    s3 = boto3.client("s3")
    faces = [{"who": "Habesha woman", "sex": "w", "look": "a woman", "key": "studio/avatars/f1/1.jpg"}, {"who": "Habesha man", "sex": "m", "look": "a man", "key": "studio/avatars/f1/2.jpg"}]
    s3.put_object(Bucket="hehulab-voices-data", Key="studio/avatars/latest.json", Body=json.dumps({"set": "f1", "faces": faces}).encode())
    said, left = [], list(answers)

    class Lam:
        def invoke(self, **k):
            p = json.loads(k["Payload"])
            if "hehu_ad" in p:
                api.handler(p)
    monkeypatch.setattr(api, "_lam", lambda: Lam())
    monkeypatch.setattr(api, "_openai_model", lambda k: "m")

    def ai(path, payload=None, **k):
        said.append(payload)
        a = left.pop(0)
        if isinstance(a, Exception):
            raise a
        return {"choices": [{"message": {"content": json.dumps(a, ensure_ascii=False)}}]}
    monkeypatch.setattr(api, "_openai", ai)
    return said


AD = {"kind": "video", "style": "ad", "voice": "hana", "lang": "en", "pro_ad": {"name": "Meksova", "color": "#2563EB", "side": "left", "motif": "truck", "avatar": {"id": "f1/2"}, "parts": [
    {"type": "hook", "title": "You *drive*", "say": "You drive all week. Who does the books?", "face": True},
    {"type": "count", "title": "Miles", "big": "775 miles", "say": "Meksova counts every mile.", "face": True},
    {"type": "list", "title": "Costs", "rows": [{"name": "Fuel", "value": "$1,120"}], "say": "It reads your receipts."},
    {"type": "close", "title": "Start free", "button": "meksova.com", "say": "Start free today.", "face": True}]}}


def test_pro_ad_order_price_and_edit(api, monkeypatch):
    _ad_world(api, monkeypatch)
    plain = json.loads(json.dumps(AD))
    plain["pro_ad"]["avatar"] = None
    q0 = call(api, "POST", "/studio/quote", plain, key=None)[1]
    q1 = call(api, "POST", "/studio/quote", AD, key=None)[1]
    assert q0["price_usd"] == 5.0 and q0["avatar_usd"] == 0 and q1["avatar_usd"] > .5 and q1["price_usd"] == round(5 + q1["avatar_usd"], 2)
    fee = 1 / (1 - 2 * .064)
    assert abs(q1["avatar_usd"] - 2 * fee * (q1["cost_usd"] - q0["cost_usd"])) < .04
    code, b = call(api, "POST", "/studio/jobs", AD)
    assert code == 200, b
    s3 = boto3.client("s3")
    job = api._get(f"studio/jobs/{b['id']}/job.json")
    a = job["pro_ad"]
    assert a["avatar"]["key"] == "studio/avatars/f1/2.jpg" and "He is speaking" in a["avatar"]["prompt"] and a["pill"] == "AI presenter" and job["scenes"] == [] and not api.for_oregon(job)
    assert call(api, "GET", f"/studio/jobs/{b['id']}")[1]["can_edit"] is False
    st = api._get(f"studio/jobs/{b['id']}/status.json")
    api._put(f"studio/jobs/{b['id']}/status.json", {**st, "status": "done", "outputs": [f"studio/jobs/{b['id']}/out/video.mp4", f"studio/jobs/{b['id']}/out/video_tiktok_facebook.mp4"]})
    v = call(api, "GET", f"/studio/jobs/{b['id']}")[1]
    assert v["can_edit"] and v["pro_ad"] and not v["can_upright"] and v["scene_list"] == []
    e = call(api, "GET", f"/studio/jobs/{b['id']}/edit")[1]
    assert e["pro_ad"]["name"] == "Meksova" and e["voice"] == "hana"
    # an edit: words without the presenter changed → the presenter is not paid again, also when newer faces were drawn
    s3.put_object(Bucket="hehulab-voices-data", Key="studio/avatars/latest.json", Body=b'{"set": "f2", "faces": []}')
    ed = json.loads(json.dumps({**AD, "base": b["id"]}))
    ed["pro_ad"]["parts"][2]["say"] = "It reads every receipt."
    code, r = call(api, "POST", "/studio/jobs", ed)
    assert code == 200 and r["quote"]["avatar_usd"] == 0 and r["quote"]["price_usd"] < 5, r
    ed["pro_ad"]["parts"][3]["say"] = "Start today."
    code, r = call(api, "POST", "/studio/jobs", ed)
    assert 0 < r["quote"]["avatar_usd"] < q1["avatar_usd"]


def test_pro_ad_refuses(api, monkeypatch):
    _ad_world(api, monkeypatch)
    for change, word in (({"name": ""}, "name of your business"), ({"parts": []}, "empty"), ({"avatar": {"id": "f1/9"}}, "presenter again"),
                         ({"parts": [{"type": "quote", "title": "I love it", "who": "Sara", "say": "x"}]}, "real name"), ({"parts": [{"type": "photo", "pic": "studio/config/prices.json"}]}, "upload"),
                         ({"parts": [{"type": "hook", "say": "a" * 500}] * 4}, "minute and a half")):
        bad = json.loads(json.dumps(AD))
        bad["pro_ad"].update(change)
        code, b = call(api, "POST", "/studio/quote", bad, key=None)
        assert code == 400 and word in b["error"], (change, b)


def test_ad_writer_keeps_only_true_numbers(api, monkeypatch):
    lie = {"motif": "truck", "parts": [{"type": "hook", "title": "Save *50%*", "say": "You save 50% today. Drive easy."}, {"type": "count", "big": "10,000 users", "label": "love it", "say": "Join them."},
                                       {"type": "screen", "pic": 1, "title": "Your miles", "say": "It counts your miles."}, {"type": "quote", "title": "I love it", "who": "Bob", "say": "x"},
                                       {"type": "price", "big": "$29", "label": "a month", "say": "Only 29 dollars a month."}, {"type": "close", "title": "Start now", "say": "Go to meksova dot com."}]}
    said = _ad_world(api, monkeypatch, [lie, lie])
    ask = {"do": "write", "name": "Meksova", "sell": "app", "lang": "en", "length": 30, "form": {"about": "Books for truckers", "offer": "$29.00 a month", "contact": "meksova.com"},
           "pics": [{"key": "studio/uploads/a.png", "label": "the miles page", "screen": True}, {"key": "studio/uploads/b.png", "label": "receipt", "screen": True}, {"key": "studio/config/x.png"}]}
    r = call(api, "POST", "/studio/ad/plan", ask)[1]
    v = call(api, "GET", f"/studio/ad/plan/{r['id']}")[1]
    text = json.dumps(v["parts"])
    assert v["status"] == "done" and v["motif"] == "truck" and "50" not in text and "10,000" not in text and "Bob" not in text and "$29" in text and len(said) == 2 and "not in the facts" in said[1]["messages"][1]["content"]
    assert [p["pic"] for p in v["parts"] if p["pic"]] == ["studio/uploads/a.png", "studio/uploads/b.png"] and v["parts"][-1]["type"] == "close" and v["parts"][-1]["button"] == "meksova.com"
    assert v["parts"][0]["say"] == "Drive easy."
    assert call(api, "POST", "/studio/quote", {**AD, "pro_ad": {**AD["pro_ad"], "parts": v["parts"], "avatar": None}}, key=None)[0] == 200
    assert call(api, "POST", "/studio/ad/plan", {"do": "write"})[0] == 400 and call(api, "GET", "/studio/ad/plan/0123456789ab")[0] == 404


MINE = """ንስኹም ትዝውሩ፡ መክሶቫ ድማ ሕሳብኩም ይሕዝ።
ማይልታትኩም ይቖጽር፡ ናይ ኣይ ኤፍ ቲ ኤይ ሪፖርት ድማ የዳሉ።
ቅብሊትኩም ስካን ግበሩ፡ ምስ ሰነዳትኩም ይዕቅቦ።
ወጻኢታትኩምን ኣታዊኹምን ይምዝግብ። ንመንግስቲ ዝኽፈል ታክስ ይግምግም።
ኢንካም ስቴትመንት፡ ባላንስ ሺት፡ ጆርናል፡ ኩሉ ኣብ ኢድኩም።
ኣጠቓቕምኡ ቀሊል እዩ። ኣካውንታንት ክትኮኑ ኣየድልየኩምን።
ብሸውዓተ ቋንቋታት ይሰርሕ።
ንሰላሳ መዓልቲ ብነጻ ፈትንዎ፡ ክሬዲት ካርድ ኣየድልን።
ሎሚ ኣብ መክሶቫ ዶት ኮም ጀምሩ።"""


@pytest.mark.parametrize("answer", ["good", "short", "nothing", "liar"])
def test_ad_says_the_customers_script_word_for_word(api, monkeypatch, answer):
    """🗣️ Dec 27: Fik's own script came back with a quarter of its words missing. Whatever the AI answers, every word stays."""
    lines = MINE.split("\n")
    good = [{"line": i + 1, "type": t, "title": "ሕሳብ *ቀሊል*", "say": "changed", "rows": [{"name": "ታክስ"}], "pic": 1 if t == "screen" else None, "big": "7" if t == "count" else ""}
            for i, t in enumerate(["hook", "checks", "screen", "checks", "steps", "quote", "count", "close", "list"])]
    parts = {"good": good, "short": good[:3], "nothing": [], "liar": [{**p, "title": "99% off", "big": "500"} for p in good]}[answer]
    _ad_world(api, monkeypatch, [{"parts": parts}] * 2)
    ask = {"do": "write", "name": "Meksova", "sell": "app", "lang": "ti", "length": 15, "form": {"about": "Books. 7 languages.", "contact": "meksova.com", "script": MINE}, "pics": [{"key": "studio/uploads/a.png", "label": "receipt", "screen": True}]}
    v = call(api, "GET", "/studio/ad/plan/" + call(api, "POST", "/studio/ad/plan", ask)[1]["id"])[1]
    assert v["status"] == "done" and [p["say"] for p in v["parts"] if p["say"]] == lines
    assert v["parts"][0]["type"] == "hook" and v["parts"][-1]["type"] == "close" and v["parts"][-1]["button"] == "meksova.com" and "99%" not in json.dumps(v["parts"])
    assert all(p["title"] or p["big"] or p["rows"] or p["pic"] for p in v["parts"]) and [p["pic"] for p in v["parts"] if p["pic"]] == ["studio/uploads/a.png"]


def test_ad_lines(api):
    one = "You drive. We do the books! Is it easy? Yes, it is very easy. Start at meksova dot com today."
    got = api.ad_lines(one)
    assert " ".join(got) == one and len(got) > 2
    assert len(api.ad_lines("\n".join(f"This is line number {i}." for i in range(30)))) == 12
    long = "word " * 200
    assert " ".join(api.ad_lines(long)) == long.strip() and max(len(x) for x in api.ad_lines(long)) < 500 and api.ad_lines(" \n ") == []


def test_ad_names_are_written_as_they_sound(api, monkeypatch):
    bad = {"parts": [{"type": "hook", "title": "Meksova", "say": "Meksova ሕሳብኩም ይሕዝ።"}, {"type": "close", "title": "ጀምሩ", "say": "ኣብ meksova.com ጀምሩ።"}]}
    good = {"parts": [{"type": "hook", "title": "Meksova", "say": "መክሶቫ ሕሳብኩም ይሕዝ።"}, {"type": "close", "title": "ጀምሩ", "say": "ኣብ መክሶቫ ዶት ኮም ጀምሩ።"}]}
    said = _ad_world(api, monkeypatch, [bad, good])
    ask = {"do": "write", "name": "Meksova", "sell": "app", "lang": "ti", "length": 6, "form": {"about": "Books", "contact": "meksova.com"}}
    v = call(api, "GET", "/studio/ad/plan/" + call(api, "POST", "/studio/ad/plan", ask)[1]["id"])[1]
    assert "Latin letters" in said[1]["messages"][1]["content"] and "Meksova" in said[1]["messages"][1]["content"] and v["parts"][0]["say"].startswith("መክሶቫ") and v["parts"][0]["title"] == "Meksova"


def test_ad_shows_only_the_customers_words(api, monkeypatch):
    """🖥️ Dec 27 (Fik: "the word hisab is in the preview but I did not write it"): no other word on the screen, and Meksova stays Meksova for the eyes."""
    text = "ንስኹም ትዝውሩ፡ Meksova ድማ መዝገብኩም ይሕዝ።\nማይልታትኩም ይቖጽር፡ ናይ IFTA ሪፖርት ድማ የዳሉ።\nሎሚ ኣብ meksova.com ጀምሩ።"
    said = _ad_world(api, monkeypatch, [{"words": {"Meksova": "መክሶቫ", "meksova.com": "መክሶቫ ዶት ኮም", "IFTA": "Ifta"}}, {"words": {}},
                                        {"parts": [{"line": 1, "type": "hook", "title": "ሕሳብ *መን* ይሕዝ?", "big": "$29.99"}, {"line": 2, "type": "checks", "title": "*ማይልታትኩም* ይቖጽር", "rows": [{"name": "ሕሳብ"}]}, {"line": 3, "type": "close", "title": "ሎሚ *ጀምሩ*"}]}])
    ask = {"do": "write", "name": "Meksova", "sell": "app", "lang": "ti", "length": 15, "form": {"about": "Books. $29.99", "contact": "meksova.com", "script": text}}
    p = call(api, "GET", "/studio/ad/plan/" + call(api, "POST", "/studio/ad/plan", ask)[1]["id"])[1]["parts"]
    assert "ሕሳብ" not in json.dumps(p, ensure_ascii=False) and [x["say"] for x in p] == text.split("\n") and p[0]["title"] == "ንስኹም ትዝውሩ" and p[0]["big"] == ""
    assert [r["name"] for r in p[1]["rows"]] == ["ማይልታትኩም ይቖጽር", "ናይ IFTA ሪፖርት ድማ የዳሉ"] and p[2]["title"] == "ሎሚ *ጀምሩ*" and len(said) == 3
    assert "መክሶቫ ድማ" in p[0]["sounds"] and "ኣይ ኤፍ ቲ ኤይ" in p[1]["sounds"] and "መክሶቫ ዶት ኮም" in p[2]["sounds"]
    job = api.validate({**AD, "lang": "ti", "pro_ad": {**AD["pro_ad"], "avatar": None, "parts": p}})
    assert job["pro_ad"]["parts"][0]["sounds"] == p[0]["sounds"]


def test_ad_script_in_another_language(api, monkeypatch):
    good = {"lines": {"1": "ሰላም ንዓኹም ኣብ Meksova።", "2": "ሎሚ ጀምሩ።"}, "words": {"Meksova": "መክሶቫ"}}
    lie = {"lines": {"1": "You drive all week 50", "2": "Start 99"}}
    _ad_world(api, monkeypatch, [lie, good])
    assert api.ad_sounds(["You drive all week with Meksova.", "Start your free month today."], "ti") == (["ሰላም ንዓኹም ኣብ Meksova።", "ሎሚ ጀምሩ።"], ["ሰላም ንዓኹም ኣብ መክሶቫ።", None])
    _ad_world(api, monkeypatch, [lie, lie])
    with pytest.raises(ValueError, match="Tigrinya"):
        api.ad_sounds(["You drive all week with Meksova."], "ti")
    assert api.ad_sounds(["You drive all week."], "en") == (["You drive all week."], [None])  # the right language: nothing asked, nothing changed
    assert api.ad_sounds(["Waxaan qabannaa xisaabta."], "so") == (["Waxaan qabannaa xisaabta."], [None])


def test_ad_from_the_customers_words(api, monkeypatch):
    said = _ad_world(api, monkeypatch, [{"name": "Mesob", "sell": "shop", "about": "Coffee.", "offer": "Free over $40", "numbers": "", "contact": ""}] * 2)

    def closed(link):
        raise OSError("no")
    monkeypatch.setattr(api, "read_site", closed)
    ask = {"do": "site", "link": "mesob.com", "tell": "We sell fresh coffee in Columbus. Free delivery over $40."}
    v = call(api, "GET", "/studio/ad/plan/" + call(api, "POST", "/studio/ad/plan", ask)[1]["id"])[1]
    assert v["form"]["offer"] == "Free over $40" and "fresh coffee" in said[0]["messages"][1]["content"]
    v = call(api, "GET", "/studio/ad/plan/" + call(api, "POST", "/studio/ad/plan", {"do": "site", "link": "mesob.com"})[1]["id"])[1]
    assert v["status"] == "failed" and call(api, "POST", "/studio/ad/plan", {"do": "site", "tell": "hi"})[0] == 400


def test_ad_from_website(api, monkeypatch):
    _ad_world(api, monkeypatch, [{"name": "Mesob Store", "sell": "shop", "about": "Coffee from Asmara.", "offer": "Free delivery over $40. 90% off!", "numbers": ["500 g for $14", "9,999 customers"], "contact": "mesobstore.com"}])
    monkeypatch.setattr(api, "read_site", lambda link: "Mesob Store sells coffee from Asmara. 500 g for $14. Free delivery over $40. " * 3)
    v = call(api, "GET", "/studio/ad/plan/" + call(api, "POST", "/studio/ad/plan", {"do": "site", "link": "mesobstore.com"})[1]["id"])[1]
    assert v["form"]["name"] == "Mesob Store" and v["form"]["numbers"] == "500 g for $14" and "90" not in v["form"]["offer"] and v["sell"] == "shop"


def test_read_site_never_opens_private_places(api, monkeypatch):
    for ip in ("127.0.0.1", "169.254.169.254", "10.0.0.5", "::1", "192.168.1.1"):
        monkeypatch.setattr(api.socket, "getaddrinfo", lambda *a, ip=ip, **k: [(0, 0, 0, "", (ip, 443))])
        with pytest.raises(ValueError):
            api.read_site("https://evil.example.com")
    for link in ("file:///etc/passwd", "http://localhost", "https://a.com:9001/x", "https://u:p@a.com"):
        with pytest.raises((ValueError, UnicodeError)):
            api.read_site(link)


def test_steps_and_map_graphics(api, monkeypatch):
    monkeypatch.setattr(api.urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(OSError("down")))
    assert api.find_place("Al-Fashaga, Sudan") == api.find_place("Al-Fashaga District, Sudan") == (14.0, 36.25)  # Dec 31: Wikipedia has no position for it
    assert api.find_place("Ad-Damazin, Sudan") == api.find_place("Damazin, Sudan") and api.find_place("Upper Atbara and Setit Dam, Sudan") == (14.25, 35.93)
    assert api.shot_places([{"name": "ኣል ፋሽቃ", "en": "Al-Fashaga, Sudan", "lat": 14.2, "lon": 36.3, "role": "name"}, {"name": "Damazin", "en": "Ad Damazin, Sudan", "role": "name"}], "ti")[1]["name"] == "ዳማዚን"
    assert api.find_place("Gallabat, Sudan") == (12.97, 36.15) and api.find_place("Khartoum")[0] == 15.55 and api.find_place("Nowhereville") is None
    g = api.gfx_clean(api.with_places({"type": "map", "places": [{"name": "ጋላባት", "en": "Gallabat"}, {"name": "x", "en": "Nowhereville"}, {"name": "ካርቱም", "en": "Khartoum"}], "distance": "900"}))
    assert [p["name"] for p in g["places"]] == ["ጋላባት", "ካርቱም"] and g["distance"] == 900 and g["unit"] == "km"
    assert api.gfx_clean({"type": "map", "places": [{"name": "guess"}]}) is None and api.gfx_clean({"type": "map", "places": [{"name": "a", "lat": 95, "lon": 0}]}) is None
    s = api.gfx_clean({"type": "steps", "mark": "sword", "metal": "silver", "items": [{"text": "one"}, "two", {"text": ""}]})
    assert s["mark"] == "number" and s["metal"] == "silver" and [x["text"] for x in s["items"]] == ["one", "two"] and api.gfx_clean({"type": "steps", "items": ["one"]}) is None
    _samples = lambda path, payload=None, **k: {"choices": [{"message": {"content": json.dumps({"graphics": [{"n": 1, "type": "map", "places": [{"name": "ካርቱም", "en": "Khartoum"}, {"name": "ጋላባት", "en": "Gallabat"}], "distance": None}]})}}]}
    monkeypatch.setattr(api, "_openai", _samples)
    monkeypatch.setattr(api, "_openai_model", lambda k: "m")
    out = api.gfx_suggest([{"text": "ካብ ካርቱም ናብ ጋላባት"}], "ti", "movie")
    assert out[0]["gfx"]["type"] == "map" and len(out[0]["gfx"]["places"]) == 2
    assert call(api, "POST", "/studio/places", {"q": "Keren"})[1] == {"found": True, "lat": 15.78, "lon": 38.45, "cc": "ER"} and call(api, "POST", "/studio/places", {"q": "zzqq"})[1] == {"found": False}
    v = api.validate({"kind": "video", "style": "docu", "voice": "hana", "scenes": [{"text": "ሀ", "image": "studio/uploads/a.jpg", "motion": False, "gfx": g}]})
    assert v["scenes"][0]["gfx"]["places"][0].get("at", [12.97])[0] == 12.97


def test_3d_scenes(api):
    """🛠️ Dec 28: a 3D scene stands on a scene like a free clip: cleaned, never AI video, never drawn, priced, no second payment in an edit."""
    shot = {"id": "convoy", "size": "army", "flag": "sd", "light": "morning", "force": "wrap"}
    pic = "studio/uploads/real-3d-0123456789ab.jpg"
    sc = {"text": "ሰራዊት ናብ ዶብ ቀሪቡ።", "image": pic, "motion": True, "footage": {"key": "x", "credit": "Me", "seconds": 99, "shot": {**shot, "bad": 1}}}
    job = lambda *l, style="docu": api.validate({"kind": "video", "style": style, "voice": "hana", "scenes": list(l)})
    j = job(sc, {"text": "ሰላም", "image": "studio/uploads/a.jpg", "motion": False})
    f = j["scenes"][0]["footage"]
    assert f["shot"] == shot and f["key"] == "3d/convoy-army-sd-morning-wrap" and f["credit"] == api.SHOT_MARK and f["seconds"] == 8 and j["scenes"][0]["motion"] is False
    b = job({**sc, "footage": {"key": "x", "shot": {"id": "border", "size": "army", "flag": "zz", "light": "?", "force": "army"}}})["scenes"][0]["footage"]
    assert b["shot"] == {"id": "border", "size": "few", "flag": "none", "light": "morning", "force": "wrap"}
    for bad in ({**sc, "image": "studio/uploads/a.jpg"}, {**sc, "footage": {"key": "x", "shot": {"id": "palace"}}}):
        with pytest.raises(ValueError):
            job(bad)
    with pytest.raises(ValueError):
        job(sc, style="anim") if False else api.shot_clean(sc["footage"], pic, "anim")
    plain = job({"text": sc["text"], "image": pic, "motion": False}, {"text": "ሰላም", "image": "studio/uploads/a.jpg", "motion": False})
    q, q0 = api.quote(j, minimum=0), api.quote(plain, minimum=0)
    assert abs(q["price_usd"] - q0["price_usd"] - api.shot_price(shot)) < 0.02 and q["scenes_3d"] == 1 and "scenes_3d" not in q0 and q["pictures"] == 0
    assert abs(q["cost_usd"] - q0["cost_usd"] - 22 / 60 * api.GPU_RATE) < 0.02 and q["ready_in_minutes"] - q0["ready_in_minutes"] == 22
    assert api.edit_changes(j, json.loads(json.dumps(j))) == []
    code, up = call(api, "POST", "/studio/uploads", {"type": "image/jpeg", "purpose": "scene3d"})
    assert code == 200 and api.is_real_photo(up["key"])


def test_3d_map_and_cameras(api):
    """🗺️🎥 Dec 28 (Fik: "the 3D map and the four camera shots into the Studio"): real places only, one price, the old choices keep their old names."""
    pic = "studio/uploads/real-3d-0123456789ab.jpg"
    foot = lambda shot: api.shot_clean({"key": "x", "shot": shot}, pic, "docu")
    base = {"id": "convoy", "size": "many", "flag": "sd", "light": "evening", "force": "wrap"}
    assert foot({**base, "cam": "drone"})["key"] == "3d/convoy-many-sd-evening-wrap-drone" and foot({**base, "cam": "drone"})["shot"]["cam"] == "drone"
    for cam in ("gate", "zz", None, 5):
        assert foot({**base, "cam": cam}) == foot(base) and "cam" not in foot(base)["shot"]
    assert "cam" not in foot({**base, "id": "border", "cam": "drone"})["shot"]
    p = [{"name": "ጎንደር", "lat": 12.6, "lon": 37.47, "role": "road", "x": 1}, {"name": "መተማ", "lat": "12.95", "lon": 36.17, "role": "road"}, {"name": "ጋላባት", "lat": 12.97, "lon": 36.15, "role": "attack"}]
    m = foot({"id": "map", "lang": "ti", "places": p + [{"name": "", "lat": 1, "lon": 1}, {"name": "?", "lat": 99, "lon": 0}, "bad", None], "size": "army"})
    assert re.fullmatch(r"3d/map-[0-9a-f]{16}", m["key"]) and m["seconds"] == 14 and m["credit"] == api.SHOT_MARK
    assert set(m["shot"]) == {"id", "lang", "places"} and [x["role"] for x in m["shot"]["places"]] == ["road", "road", "attack"] and set(m["shot"]["places"][0]) == {"name", "lat", "lon", "role"}
    assert foot({"id": "map", "lang": "ti", "places": p})["key"] == m["key"] != foot({"id": "map", "lang": "ti", "places": p[:2]})["key"]
    assert foot({"id": "map", "lang": "xx", "places": [{**p[0], "role": "?"}] * 12})["shot"] == {"id": "map", "lang": "en", "places": [{"name": "ጎንደር", "lat": 12.6, "lon": 37.47, "role": "name"}] * 8}
    wrap = foot({"id": "map", "lang": "ti", "places": p, "force": "wrap"})
    for shot, key in (({"id": "cars"}, "3d/cars-city-follow-morning"), ({"id": "cars", "place": "highway", "cam": "drone", "light": "night"}, "3d/cars-highway-drone-morning"), ({"id": "cars", "light": "night"}, "3d/cars-city-follow-night"),
                      ({"id": "plane", "kind": "drone", "act": "takeoff", "light": "noon"}, "3d/plane-drone-fly-noon"), ({"id": "ship", "kind": "warship", "cam": "bow", "x": 1}, "3d/ship-warship-bow-morning")):
        w = foot(shot)
        assert w["key"] == key and "-".join(["3d/" + w["shot"]["id"], *list(w["shot"].values())[1:]]) == key and w["seconds"] == 8 and api.shot_min(w["shot"]) == api.SHOT_GPU_MIN[shot["id"]]  # 🚗✈️🚢
    rsf = foot({"id": "map", "lang": "ti", "places": p, "force": "wrap", "who": "  ኣር ኤስ  ኤፍ " + " " * 40})
    assert rsf["shot"]["who"] == "ኣር ኤስ ኤፍ" and rsf["key"] != wrap["key"] and "who" not in foot({"id": "map", "places": p, "force": "none", "who": "RSF"})["shot"] and "who" not in wrap["shot"]
    assert wrap["shot"]["force"] == "wrap" and wrap["key"] != m["key"] and "force" not in foot({"id": "map", "lang": "ti", "places": p[:2], "force": "army"})["shot"] and "force" not in foot({"id": "map", "places": p, "force": 5})["shot"]
    for bad in ([], None, "x", [{"name": "a"}], [5], {"a": 1}):
        with pytest.raises(ValueError):
            foot({"id": "map", "places": bad})
    assert api.shot_min(m["shot"]) == api.SHOT_GPU_MIN["map"] and api.shot_min({**base, "cam": "side"}) == api.SHOT_GPU_MIN["many"]
    j = api.validate({"kind": "video", "style": "docu", "voice": "hana", "scenes": [{"text": "ሀ", "image": pic, "motion": True, "footage": {"key": "x", "shot": {"id": "map", "lang": "ti", "places": p}}}]})
    assert j["scenes"][0]["motion"] is False and api.quote(j, minimum=0)["scenes_3d"] == 1


def test_costs_page(acc, monkeypatch):
    """💰 Dec 29 (Fik): each finished video with Seedream / Qwen / OpenAI / GPU, my cost and profit, and the net income of each day."""
    monkeypatch.setattr(acc, "openrouter_says", lambda: {"daily": 1.9})
    pid = "1229-010101-aaaaaa"
    acc.SPEND["pid"] = pid
    acc._spend(1.0, "seedream"), acc._spend(0.5, "qwen"), acc._spend(0.1, "openai")
    acc.SPEND["pid"] = None
    acc._spend(0.2, "qwen")  # the chat: no film, but it costs money today
    boto3.client("s3").put_object(Bucket=acc.BUCKET, Key=acc._pv(pid, "spent/300000-0123456789"), Body=b"")  # an old note without a name
    now = acc._now()
    made = now.isoformat()

    def put(jid, job, st):
        acc._put(f"{acc.P}jobs/{jid}/job.json", {"id": jid, "created": made, "kind": "video", **job})
        acc._put(f"{acc.P}jobs/{jid}/status.json", {"id": jid, "ended": now.timestamp(), **st})
    d = now.strftime("%m%d")
    put(f"{d}-100000-aaaaaa", {"title": "ጋላባት", "pv_ids": [pid], "owner": "c1", "quote": {}, "payment": {"amount_usd": 21, "tax_usd": 1, "fee_usd": 1.5, "paid": made}},
        {"status": "done", "took_seconds": 3600 - acc.COST["idle_min"] * 60, "ai_spent": {"qwen": 0.05}})
    put(f"{d}-100001-bbbbbb", {"title": "test", "owner": "admin", "quote": {"owner_video": True}}, {"status": "failed", "took_seconds": 1800 - acc.COST["idle_min"] * 60})
    put(f"{d}-100002-cccccc", {"title": "unpaid", "owner": "c1", "quote": {}}, {"status": "awaiting_payment"})
    b = call(acc, "GET", "/studio/admin/costs")[1]
    v = {x["title"]: x for x in b["videos"]}
    a = v["ጋላባት"]
    assert (a["seedream"], a["qwen"], a["openai"], a["ai"], a["fee"], a["paid"]) == (1.0, 0.55, 0.1, 0.3, 1.5, 20) and abs(a["gpu"] - acc.GPU_RATE) < 0.01
    assert a["cost"] == round(3.45 + acc.GPU_RATE, 2) and a["profit"] == round(20 - 3.45 - acc.GPU_RATE, 2) and v["test"]["profit"] == -v["test"]["cost"] < 0 and "unpaid" not in v
    t = b["days"][0]
    assert t["day"] == acc.ny_day() == b["since"] and t["videos"] == 1 and t["failed"] == 1 and t["income"] == 20 and t["qwen"] == 0.75 and len(b["days"]) == acc.COST_DAYS
    assert abs(t["net"] - (20 - 3.65 - 1.5 * acc.GPU_RATE)) < 0.02 and b["openrouter"] == {"daily": 1.9}
    # 🔁 a try that failed stays in the cost of the video
    jid = f"{d}-100001-bbbbbb"
    assert call(acc, "POST", f"/studio/jobs/{jid}/again")[0] == 200
    acc._put(f"{acc.P}jobs/{jid}/status.json", {"id": jid, "status": "done", "took_seconds": 1800 - acc.COST["idle_min"] * 60, "ended": now.timestamp()})
    assert abs(acc.real_cost(acc._get(f"{acc.P}jobs/{jid}/job.json"), acc._get(f"{acc.P}jobs/{jid}/status.json")) - acc.GPU_RATE) < 0.02
    # staff never see the money · in January the new orders are still first
    assert acc.admin_route("/studio/admin/costs", "GET", {}, {"areas": ["overview", "orders"], "role": "staff"})["statusCode"] == 403
    monkeypatch.setattr(acc, "_now", lambda: datetime(2027, 1, 3, 12, tzinfo=timezone.utc))
    assert acc.newest_first(["1231-1", "0101-1", "0102-1", "1215-1"]) == ["0102-1", "0101-1", "1231-1", "1215-1"]


def test_ai_picks_the_3d_scenes(api, monkeypatch):
    """🤖🛠️ Dec 30 (Fik: "the chat box should select which one is attack, which one is places"): real positions only, nothing half true, no two alike."""
    P = lambda name, en, lat, lon, role="road": {"name": name, "en": en, "lat": lat, "lon": lon, "role": role}
    real = {"Gondar, Ethiopia": (12.6, 37.47), "Gallabat, Sudan": (12.97, 36.15), "Lagos, Nigeria": (6.45, 3.4)}
    monkeypatch.setattr(api, "find_place", lambda q: real.get(q))
    said = [
        {"n": 1, "id": "map", "tag": "place", "best": 3, "places": [P("ጋላባት", "Gallabat, Sudan", 13, 36, "name")]},
        {"n": 4, "id": "map", "tag": "attack", "best": 5, "force": "wrap", "places": [P("ጎንደር", "Gondar, Ethiopia", 12.6, 37.5), P("ጋላባት", "Gallabat, Sudan", 13, 36, "attack")]},
        {"n": 5, "id": "plane", "kind": "fighter", "best": 5},  # next to scene 4
        {"n": 7, "id": "convoy", "tag": "move", "size": "army", "force": "wrap", "cam": "drone", "flag": "sd", "best": 4, "why": "300 vehicles"},
        {"n": 9, "id": "convoy", "size": "army", "force": "wrap", "cam": "drone", "flag": "sd", "light": "evening", "best": 4},  # the same film again
        {"n": 11, "id": "map", "best": 5, "places": [P("ሓደ", "Nowhere, Sudan", 13, 36), P("ጋላባት", "Gallabat, Sudan", 13, 36, "attack")]},  # half of the way is missing
        {"n": 13, "id": "map", "best": 5, "places": [P("ላጎስ", "Lagos, Nigeria", 37.1, -8.6)]},  # another Lagos
        {"n": 15, "id": "horse", "best": 5}, {"n": 99, "id": "border", "best": 5}, {"n": 17, "id": "ship", "best": 1}, "x"]
    asked = []

    def ai(path, payload=None, **k):
        asked.append(payload)
        return {"choices": [{"message": {"content": json.dumps({"shots": said})}}]}
    monkeypatch.setattr(api, "_openai", ai)
    monkeypatch.setattr(api, "_openai_model", lambda k: "m")
    scenes = [{"text": "ኣር ኤስ ኤፍ ኣጥቂዖም"} for _ in range(50)]
    got = api.shots_suggest(scenes, "ti", "docu")
    assert [(x["n"], x["tag"]) for x in got] == [(1, "📍 Place"), (4, "🎯 Attack"), (7, "🚙 On the move")]
    assert {k: v for k, v in got[1]["shot"]["places"][1].items() if k not in ("lat", "lon")} == {"name": "ጋላባት", "at": [12.97, 36.15], "cc": "SD", "role": "attack"} and got[1]["shot"]["who"] == "ኣር ኤስ ኤፍ" and "force" not in got[0]["shot"]
    assert got[2]["shot"]["cam"] == "drone" and "At most 5 scenes" in asked[0]["messages"][0]["content"]
    assert [x["n"] for x in api.shots_suggest(scenes[:12], "ti", "docu")] == [1, 4, 7]  # a short film gets up to 3, never next to each other
    assert [x["n"] for x in api.shots_suggest(scenes[:2], "ti", "docu")] == [1]
    for x in got:  # what the AI picked is a valid order too
        assert api.shot_clean({"shot": x["shot"]}, "studio/uploads/real-3d-1.jpg", "docu")["shot"] == x["shot"]
    said[:] = []
    assert api.shots_suggest(scenes, "ti", "docu") == []


def test_hehu_can_pick_3d(api):
    assert "pick_3d" in api.HEHU_ACTIONS and '"pick_3d"' in api.HEHU_RULES.format(chat_lang="x", state="x", voices="x")


def test_an_edit_pays_only_the_touched_part(api, monkeypatch):
    """✏️ Dec 30 (Fik's rule): new words keep the picture, the AI clip and the 3D scene; another movement = a new clip."""
    S = lambda t, i, **k: {"text": t, "image": f"studio/uploads/prev-{i}.jpg", "motion": False, "prompt": "", "draw": "", "seconds": 5.0, "headline": "", **k}
    shot = api.shot_make({"id": "border"})
    base = {"style": "docu", "scenes": [S("a", 0, motion=True, prompt="x"), S("b", 1), S("c", 2, footage=shot)]}
    monkeypatch.setattr(api, "clips_kept", lambda b: {0})
    pay = lambda l: (lambda j: api.edit_paid(j, base, api.edit_changes(j, base)))({**base, "base": "z", "scenes": l})
    a, b, c = base["scenes"]
    assert pay([a, b, c]) == []
    one = pay([{**a, "text": "new"}, b, {**c, "text": "new"}])
    assert one[0]["clip_kept"] and not one[0]["motion"] and one[0]["image"] == "kept" and one[1]["footage"] is None
    assert pay([{**a, "prompt": "y"}, b, c])[0]["motion"] is True
    assert len(pay([a, {**b, "date": "Keren"}, c])) == 1 and pay([a, {**b, "date": "", "points": [], "gentle": False, "move": None}, c]) == []
    monkeypatch.setattr(api, "clips_kept", lambda b: set())  # an old film: its raw clip was not kept
    assert pay([{**a, "text": "new"}, b, c])[0]["motion"] is True


def test_from_where_to_where(api, monkeypatch):
    """🍰 Dec 30: the easy map question → roles, order, names; positions are real; no arrow from nowhere."""
    real = {"Gondar, Ethiopia": (12.6, 37.47), "Gallabat, Sudan": (12.97, 36.15)}
    monkeypatch.setattr(api, "find_place", lambda q: real.get(q))
    G = {"name": "ጎንደር", "en": "Gondar, Ethiopia", "lat": 12.6, "lon": 37.4, "role": "road"}
    X = {"name": "ጋላባት", "en": "Gallabat, Sudan", "lat": 13, "lon": 36.2, "role": "attack"}
    said = [G, X, {"name": "ሓደ", "en": "Nowhere, Sudan", "role": "road"}]
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: json.dumps({"places": said}))
    go = lambda: json.loads(api.places_find({"way": {"from": "ጎንደር", "attack": "ጋላባት"}, "lang": "ti"})["body"])
    r = go()
    assert [(p["name"], p["role"], p["cc"], p.get("at")) for p in r["places"]] == [("ጎንደር", "road", "ET", None), ("ጋላባት", "attack", "SD", [12.97, 36.15])] and r["lost"] == ["ሓደ"] and not r["no_start"]
    said[:] = [X]
    r = go()
    assert r["no_start"] and r["places"][0]["role"] == "name"
    assert api.places_find({"way": {"from": " "}})["statusCode"] == 400
    w = api.shot_make({"id": "convoy", "size": "war", "cam": "clouds"})
    assert w["seconds"] == 14 and w["shot"]["size"] == "war" and api.shot_min(w["shot"]) > api.shot_min({"id": "convoy", "size": "army"})
    assert api.shot_clean({"shot": w["shot"], "whole": True}, "studio/uploads/real-3d-1.jpg", "docu")["whole"] is True


def test_battle_bridge_night_clock(api, monkeypatch):
    """🔥🌉🌙🕔 Dec 30 (Fik: "night, gunfire, smoke and fire, drone, the bridge, clock"): only choices that exist, their sounds, the hour as it was typed."""
    pic = "studio/uploads/real-3d-0123456789ab.jpg"
    foot = lambda shot, **k: api.shot_clean({"key": "x", "shot": shot, **k}, pic, "docu")
    for shot, key in (({"id": "battle"}, "3d/battle-fire-ground-wrap-morning"), ({"id": "battle", "act": "fire", "cam": "drone", "force": "army", "light": "night"}, "3d/battle-fire-drone-army-night"),
                      ({"id": "battle", "act": "strike", "force": "army", "light": "noon"}, "3d/battle-strike-ground-wrap-noon"), ({"id": "bridge", "act": "falls", "light": "night", "force": "army"}, "3d/bridge-falls-ground-night"),
                      ({"id": "convoy", "size": "few", "light": "night"}, "3d/convoy-few-none-night-wrap"), ({"id": "border", "light": "night", "flag": "sd"}, "3d/border-few-sd-night-wrap"), ({"id": "ship", "light": "night"}, "3d/ship-cargo-side-morning")):
        f = foot(shot, sound=True)
        assert f["key"] == key and f["seconds"] == 8 and f.get("sound", False) == (shot["id"] in ("battle", "bridge"))
    assert "sound" not in foot({"id": "bridge", "act": "whole"}, sound=True) and "sound" not in foot({"id": "battle"})
    assert api.shot_min({"id": "battle", "act": "fire"}) == api.SHOT_GPU_MIN["battle"] and api.shot_min({"id": "bridge"}) == api.SHOT_GPU_MIN["bridge"]
    p = [{"name": "Doka", "lat": 13.5, "lon": 35.8, "role": "name"}]
    assert foot({"id": "map", "places": p, "view": "north"})["shot"]["view"] == "north" and foot({"id": "map", "places": p, "view": "up"})["shot"] == foot({"id": "map", "places": p})["shot"]
    sc = {"text": "ሰዓት ክልተ።", "image": "studio/uploads/a.jpg", "motion": False}
    job = lambda c, style="docu": api.validate({"kind": "video", "style": style, "voice": "hana", "scenes": [{**sc, **c}]})
    for style in ("docu", "news", "movie", "anim"):
        assert job({"clock": {"time": " 05:00 ", "label": "Friday,  December 25", "x": 1}}, style)["scenes"][0]["clock"] == {"time": "05:00", "label": "Friday, December 25"}
    for none in (None, "05:00", {"time": ""}, {"time": "soon"}, {"label": "x"}):
        assert "clock" not in job({"clock": none})["scenes"][0]
    a, b = job({}), job({"clock": {"time": "05:00"}})
    assert api.edit_changes(b, json.loads(json.dumps(b))) == [] and api.edit_changes(b, a) == [0]
    loud = {**sc, "image": pic, "footage": foot({"id": "battle"}, sound=True)}
    assert api.scene_sig(loud) != api.scene_sig({**loud, "footage": foot({"id": "battle"})})
    said = [{"n": 2, "id": "battle", "tag": "fight", "act": "fire", "light": "night", "best": 5}, {"n": 6, "id": "bridge", "tag": "bridge", "act": "falls", "best": 4}]
    monkeypatch.setattr(api, "_openai", lambda *a, **k: {"choices": [{"message": {"content": json.dumps({"shots": said})}}]})
    monkeypatch.setattr(api, "_openai_model", lambda k: "m")
    got = api.shots_suggest([{"text": "x"}] * 20, "ti", "docu")
    assert [(x["n"], x["tag"], x["shot"]["id"], x["shot"]["light"]) for x in got] == [(2, "🔥 Battle", "battle", "night"), (6, "🌉 The bridge", "bridge", "morning")]
    assert "set_clock" in api.HEHU_ACTIONS


def test_every_scene_in_3d(api, monkeypatch):
    """🛠️ Dec 31 (Fik: "if a customer wants every scene to be a 3D model"): every scene gets one, few different films, nothing invented, paid once."""
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: 1 / 0)
    places = lambda *n: [{"name": x, "en": f"{e}, " + ("Ethiopia" if e == "Metema" else "Sudan"), "role": r} for x, e, r in n]
    G, M = ("ጋላባት", "Gallabat", "road"), ("Metema", "Metema", "road")

    def ai(path, body, timeout=0, **k):
        nums = [int(x.split(".")[0]) for x in body["messages"][1]["content"].split("\n")[2:] if x[:1].isdigit()]
        assert "EVERY SCENE IN 3D" in body["messages"][0]["content"]
        out = []
        for n in nums:
            out.append({"n": n, "id": "map", "places": places(M, G)} if n == 3 else {"n": n, "id": "battle", "act": "strike"} if n in (5, 9) else {"n": n, "id": "convoy", "size": "many"} if n % 4 == 0 else {"n": n, "id": "same"})
        return {"choices": [{"message": {"content": json.dumps({"shots": out})}}]}
    monkeypatch.setattr(api, "_openai", ai)
    scenes = [{"text": "ጽሑፍ"} for _ in range(60)]
    scenes[30]["text"] = ""  # a scene with the customer's own photo
    got = api.shots_suggest(scenes, "ti", "docu", True, True)
    assert [x["n"] for x in got] == [n for n in range(1, 61) if n != 31]
    films = {json.dumps(x["shot"], sort_keys=True) for x in got}
    assert len(films) <= 28 and all(a["shot"] != b["shot"] for a, b in zip(got, got[1:]) if b["n"] == a["n"] + 1)  # never the same film twice in a row
    by = {x["n"]: x for x in got}
    assert by[1]["shot"]["id"] == "map" and [p["name"] for p in by[3]["shot"]["places"]] == ["መተማ", "ጋላባት"] and {p["role"] for p in by[1]["shot"]["places"]} == {"name"}  # Tigrinya only
    assert by[5]["shot"]["act"] == "strike" and by[9]["shot"]["act"] == "burn"  # it is hit once
    seen = set()
    for x in got:  # the same film never shows the same moment twice before all three were used
        k = json.dumps(x["shot"], sort_keys=True)
        assert x["first"] == (k not in seen) and (x["first"] or "part" in x or sum(1 for y in got if y["shot"] == x["shot"]) > 3)
        seen.add(k)
    # price: each different film once; much 3D = helpers, never Oregon alone
    pic = "studio/uploads/real-3d-1.jpg"
    foots = [api.shot_clean({"shot": x["shot"], "part": x.get("part")}, pic, "docu") for x in got]
    assert foots[-1].get("part") == got[-1].get("part")
    job = {"kind": "video", "style": "docu", "scenes": [{"text": "x" * 40, "image": pic, "footage": f} for f in foots]}
    q, one = api.quote(job, own_rate=1.0), api.quote({**job, "scenes": job["scenes"][:1]})
    assert q["scenes_3d"] == 59 and q["films_3d"] == len(films) and abs(q["scenes_3d_usd"] - sum(api.shot_price(json.loads(x)) for x in films)) < 0.02 and 0 < q["cost_own_usd"] < q["cost_usd"] and one["films_3d"] == 1
    assert q["ready_in_minutes"] < q["shots_min"] and not api.too_long(q)
    slow = api.quote({**job, "delivery": "nohurry"})
    assert slow["ready_in_minutes"] > q["ready_in_minutes"] and (slow["ready_in_minutes"] <= 600 or "normal delivery" in api.too_long(slow))
    monkeypatch.setitem(api.OREGON, "mode", "test")
    assert api.for_oregon({"kind": "video", "quote": {"owner_video": True}}) and api.for_oregon({"kind": "video", "quote": {"owner_video": True, "shots_min": 400}}) and not api.for_oregon({"kind": "video", "quote": {}})
    assert api.shots_everywhere({}, [{"text": "a"}] * 5) == []  # no place, nothing fits: no 3D is invented


def test_maps_in_the_films_language(api, monkeypatch):
    """🔤 Dec 31 (Fik: "the narration is Tigrinya, so the map should be Tigrinya only: Gallabat, Metema…")."""
    asked = []

    def ai(system, msgs, models, deadline=None, ok=None, **k):
        names = json.loads(msgs[0]["content"].split("Names: ")[1].split("\n")[0])
        asked.append(names)
        raw = json.dumps({"names": [{"Kunaynah": "ኩናይና", "Muqdisho?": "x", "Lost": "Lost"}.get(n, "ስም") if "Tigrinya" in msgs[0]["content"] else "Magaalo" for n in names]})
        assert ok(raw)
        return raw
    monkeypatch.setattr(api, "_gpt_text", ai)
    assert api.local_names(["Gallabat, Sudan", "metema", "ጎንደር", "RSF"], "ti") == ["ጋላባት", "መተማ", "ጎንደር", "ኣር ኤስ ኤፍ"] and asked == []
    assert api.local_names(["Kunaynah"], "ti") == ["ኩናይና"] and api.local_names(["Kunaynah"], "ti") == ["ኩናይና"] and len(asked) == 1  # kept: one spelling
    assert api.local_names(["Lost"], "ti") == ["Lost"] and not api.name_fits("Lost", "ti") and api.name_fits("Gallabat", "so") and not api.name_fits("ጋላባት", "en")
    r = json.loads(api.places_find({"q": "Gallabat, Sudan", "lang": "ti"})["body"])
    assert r["found"] and r["name"] == "ጋላባት" and "name" not in json.loads(api.places_find({"q": "Gallabat, Sudan"})["body"])
    assert json.loads(api.places_find({"q": "ጋላባት", "lang": "ti"})["body"])["lat"] == 12.97
    r = json.loads(api.places_find({"names": ["ጋላባት", "Lost"], "lang": "ti"})["body"])
    assert r == {"names": ["ጋላባት", "Lost"], "left": ["Lost"]}
    # the last check before an order: 3D map + moving map; another language only when the customer picked it; the finished film's maps stay
    pic = "studio/uploads/real-3d-1.jpg"
    P1 = [{"name": "Metema", "lat": 12.96, "lon": 36.16, "role": "road"}, {"name": "Gallabat", "lat": 12.97, "lon": 36.15, "role": "attack"}]
    foot = lambda lang, **k: api.shot_clean({"shot": {"id": "map", "lang": lang, "places": P1, "force": "wrap", "who": "RSF"}, **k}, pic, "docu")
    job = lambda: {"lang": "ti", "scenes": [{"text": "a", "image": pic, "footage": foot("ti")}, {"text": "b", "image": pic, "footage": foot("en")}, {"text": "c", "image": pic, "footage": foot("en", own_lang=True)},
                                            {"text": "d", "gfx": {"type": "map", "title": "", "say": "", "places": [{"name": "Gallabat", "lat": 1, "lon": 2}], "distance": None, "unit": "km"}}]}
    j = api.maps_in_language(job())
    s = [api.shot_of(x) for x in j["scenes"]]
    assert [p["name"] for p in s[0]["places"]] == [p["name"] for p in s[1]["places"]] == ["መተማ", "ጋላባት"] and s[0]["who"] == "ኣር ኤስ ኤፍ" and s[1]["lang"] == "ti" and s[0] == s[1]
    assert j["scenes"][0]["footage"]["key"] == api.shot_make(s[0])["key"] and s[2]["places"][0]["name"] == "Metema" and j["scenes"][2]["footage"]["own_lang"] and j["scenes"][3]["gfx"]["places"][0]["name"] == "ጋላባት"
    old = job()
    assert api.maps_in_language(job(), old) == old  # ✏️ nothing of a finished film is drawn and paid again
    assert api.gfx_clean({"type": "map", "places": [{"name": "x", "lat": 1, "lon": 2}], "lang": "so"})["lang"] == "so"


def test_maps_of_the_whole_world(api, monkeypatch):
    """🌍 Dec 31 (Fik: "Addis Ababa, Asmara or the United States: every map should be in Tigrinya, right?")."""
    sys_path = __import__("pathlib").Path(api.__file__).parents[1] / "worker/map_names.py"
    ns = {}
    exec(sys_path.read_text(), ns)
    for lang in ("ti", "am"):
        assert len(ns["NAMES"][lang]) > 230 and all(api.name_fits(n, lang) for n in ns["NAMES"][lang].values())
    import io
    asked = []

    def wiki(req, timeout=0):
        asked.append(req.full_url)
        return io.BytesIO(json.dumps({"query": {"pages": {"1": {"index": 1, "title": "Alexandria, Virginia", "coordinates": [{"lat": 38.8, "lon": -77.05}]}}}}).encode())
    monkeypatch.setattr(api.urllib.request, "urlopen", wiki)
    assert api.find_place("Alexandria, Egypt")[0] == 31.2 and not asked
    assert api.find_place("Alexandria, Virginia") == (38.8, -77.05) and api.find_place("Alexandria")[0] == 31.2  # two towns, one name
    p = api.shot_places([{"name": "Addis Ababa", "en": "Addis Ababa, Ethiopia", "lat": 9, "lon": 38.7, "role": "name"}, {"name": "Asmara", "en": "Asmara, Eritrea", "lat": 15.3, "lon": 38.9, "role": "name"}], "ti")
    assert [x["name"] for x in p] == ["ኣዲስ ኣበባ", "ኣስመራ"]


def _paint_set(api, monkeypatch):
    """A pretend painter: every picture that is started is ready at once. → the list of started pictures"""
    started = []

    class SlowLambda:
        def invoke(self, FunctionName, InvocationType, Payload):
            t = json.loads(Payload).get("hehu_preview")
            if t and t["item"] != "describe":
                started.append(t["item"])
                api._put(api._pv(t["pid"], f"items/{t['item']}.json"), {"status": "done", "key": f"{api.P}uploads/prev-{t['pid']}-{t['item']}-{t.get('try', 0)}.png", "try": t.get("try", 0)})
    real = api.boto3.client
    monkeypatch.setattr(api.boto3, "client", lambda svc, **kw: SlowLambda() if svc == "lambda" else real(svc, **kw))
    return started


def test_pay_first_then_all_pictures(api, monkeypatch):
    """💳 Dec 31 (Fik): 3 free pictures → the price → pay → all pictures, 10 changes included → Make costs nothing more; or he stops and gets the rest back as credit."""
    started = _paint_set(api, monkeypatch)
    monkeypatch.setattr(api, "PAYMENTS", "live")
    pages = []
    monkeypatch.setattr(api, "pay_page", lambda f: pages.append(f) or {"id": "cs_%d" % len(pages), "url": "https://pay"})
    monkeypatch.setattr(api, "close_page", lambda x: True)
    monkeypatch.setattr(api, "start_job", lambda jid, q: "ok")
    user = {"sub": "0" * 8 + "-1111-1111-1111-" + "1" * 12, "email": "a@x.org", "name": "A", "admin": False}
    prof = lambda u=user: api._get(f"{api.P}users/{u['sub']}/profile.json")
    monkeypatch.setattr(api, "who", lambda e: dict(user))
    api.profile(user)
    api._put(f"{api.P}users/{user['sub']}/profile.json", {**prof(), "status": "approved"})
    n, texts = 12, [f"This is sentence number {i} of the story about the market." for i in range(12)]

    def new_set(title="x", **k):
        code, b = call(api, "POST", "/studio/preview", {"title": title, "lang": "en", "kind": "docu", "scenes": texts, "quick": True, "device": "abc", **k})
        assert code == 200, b
        st = api._get(api._pv(b["id"], "state.json"))
        api._plan_done_or_next(b["id"], st, {"characters": [{"id": "c1", "name": "Sara", "look": "a woman"}], "opening": "", "closing": "", "lesson": "", "moment": None,
                                             "scenes": [{"draw": f"scene {i}", "who": ["c1"], "value": i % 5} for i in range(n)]})
        return b["id"]
    pid = new_set()
    assert not started  # (no character card before the payment)
    v = call(api, "GET", f"/studio/preview/{pid}")[1]
    v = call(api, "GET", f"/studio/preview/{pid}")[1]
    assert len(started) == 3 and all(x.startswith("pic_") for x in started) and len(v["firsts"]) == 3 and v["whole"] == 13 and v["free_left"] == 0
    assert call(api, "POST", f"/studio/preview/{pid}/approve", {})[0] == 402  # first the payment
    order = {"kind": "video", "style": "docu", "voice": "studio_same", "lang": "en", "title": "Market", "scenes": [{"text": t, "image": None, "draw": "a market", "motion": False, "seconds": 5} for t in texts]}
    code, c = call(api, "POST", "/studio/prepay", {"pid": pid, "order": order, "check": True})
    assert code == 200 and c["pictures"] == 13 and not prof().get("prepaid")  # only the price
    code, b = call(api, "POST", "/studio/prepay", {"pid": pid, "order": order})
    assert b["price_usd"] == c["price_usd"] == c["to_pay"]
    assert code == 200 and not b["paid"] and b["checkout_url"] and pages[0]["metadata[prepay]"] == pid
    price = b["price_usd"]
    assert price == api.quote({**api.validate(order), "pics_min": 13})["price_usd"]
    assert prof()["prepaid"][pid]["status"] == "waiting" and not api._get(api._pv(pid, "state.json"))["approved"]
    api.prepay_paid(pid, user["sub"], {"payment_intent": "pi", "total_details": {"amount_tax": 100}})
    api.prepay_paid(pid, user["sub"], {"payment_intent": "pi"})  # Stripe may tell us twice
    st = api._get(api._pv(pid, "state.json"))
    assert st["approved"] and st["prepaid"] and "char_0" in started
    for _ in range(6):
        v = call(api, "GET", f"/studio/preview/{pid}")[1]
    assert v["pictures"] == 13 and v["prepaid"]
    assert [x["set"] for x in call(api, "GET", "/studio/me")[1]["prepaid"]] == [pid]
    for k in range(3):  # 3 changes are included
        assert call(api, "POST", f"/studio/preview/{pid}/redraw", {"item": f"pic_{k}"})[0] == 200
    assert api.drawn_to_pay(pid) == 13 and api.preview_drawn(pid) == 16
    v = call(api, "GET", f"/studio/preview/{pid}")[1]
    assert v["changes"] == 3 and v["drawn"] == 13
    done = {**order, "pv_ids": [pid], "scenes": [{**sc, "draw": "", "image": v["scenes"][i]["key"]} for i, sc in enumerate(order["scenes"])]}
    code, b = call(api, "POST", "/studio/jobs", done)
    assert code == 200 and b["status"] == "queued" and b["quote"]["price_usd"] == price and b["credit_left"] == 0, b
    job = api._get(f"{api.P}jobs/{b['id']}/job.json")
    assert job["payment"]["amount_usd"] == round(price + 1, 2) and job["payment"]["tax_usd"] == 1 and prof()["prepaid"][pid]["status"] == "used"
    # the second film: paid, then stopped before Make → only the drawn pictures are paid
    pid2 = new_set("y")
    for _ in range(3):
        call(api, "GET", f"/studio/preview/{pid2}")
    p2 = prof()
    p2["credit_usd"] = 3.0
    api._put(f"{api.P}users/{user['sub']}/profile.json", p2)
    code, b = call(api, "POST", "/studio/prepay", {"pid": pid2, "order": order})
    assert b["credit_used"] == 3.0 and prof()["credit_usd"] == 0
    code, b = call(api, "POST", "/studio/prepay", {"pid": pid2, "order": order})  # he closed the page and comes back
    assert b["credit_used"] == 3.0 and prof()["credit_usd"] == 0 and len(prof()["prepaid"]) == 2
    api.prepay_paid(pid2, user["sub"], {"payment_intent": "pi2"})
    call(api, "GET", f"/studio/preview/{pid2}")
    cost = round(api.preview_drawn(pid2) * api.picture_price("docu"), 2)
    code, b = call(api, "POST", "/studio/prepay/stop", {"pid": pid2})
    assert code == 200 and b["pictures_usd"] == cost and b["back_usd"] == round(price - cost, 2) and prof()["credit_usd"] == b["back_usd"]
    assert call(api, "POST", "/studio/prepay/stop", {"pid": pid2})[0] == 404
    # a payment that was never finished: the credit comes back
    p3 = prof()
    p3["prepaid"]["1231-000000-abcdef"] = {"usd": 9, "credit": 2, "status": "waiting", "at": 0}
    api._put(f"{api.P}users/{user['sub']}/profile.json", p3)
    before = p3["credit_usd"]
    call(api, "GET", "/studio/me")
    assert prof()["credit_usd"] == round(before + 2, 2) and "1231-000000-abcdef" not in prof()["prepaid"]


def test_free_pictures_once_for_a_person(api, monkeypatch):
    """🆓 Dec 31: a new email on the same computer, or with the same story, gets no second free set; one limit a day for everybody together."""
    _paint_set(api, monkeypatch)
    U = lambda k: {"sub": f"{k}" * 8 + "-1111-1111-1111-" + f"{k}" * 12, "email": f"{k}@x.org", "name": "A", "admin": False, "ip": "9.9.9.9"}
    assert api.free_stop(U(1), "story one", "pc1") is None
    api.free_note(U(1), "story one", "pc1")
    assert api.free_stop(U(2), "another", "pc1") == "used" and api.free_stop(U(2), "story one", "pc2") == "used" and api.free_stop(U(2), "another", "pc2") is None
    for k in (2, 3, 4):
        api.free_note(U(k), f"s{k}", f"pc{k}")
    assert api.free_stop(U(5), "s5", "pc5") == "used" and api.free_stop({**U(5), "ip": "8.8.8.8"}, "s5", "pc5") is None
    api._put(api.P + "config/free.json", {"day_usd": 0.05})
    api.free_day(4)
    assert api.free_stop({**U(5), "ip": "8.8.8.8"}, "s5", "pc5") == "today"


def test_examples_in_every_language_and_rotating_pictures(api, monkeypatch):
    """🌍🔁 Dec 31 (Fik): English first, every language its own example; two friends who tap the same idea get different pictures."""
    put = lambda k, v=b"x": api.s3.put_object(Bucket=api.BUCKET, Key=k, Body=v)
    put(f"{api.P}samples/docu.mp4")  # from before the languages: Tigrinya
    api._put(f"{api.P}samples/docu.json", {"title": "old"})
    get = lambda l: call(api, "GET", "/studio/samples", None, query={"lang": l})[1]["samples"]
    assert get("so")["docu"]["lang"] == "ti"
    put(f"{api.P}samples/docu.en.mp4")
    put(f"{api.P}samples/docu.so.mp4")
    assert get("so")["docu"]["lang"] == "so" and get("sw")["docu"]["lang"] == "en" and get("ti")["docu"]["title"] == "old"
    api.samples_set({"action": "remove", "kind": "docu", "lang": "ti"})
    assert set(api.samples_have()["docu"]) == {"en", "so"}
    first = call(api, "GET", "/studio/ideas")[1]["ideas"]  # our own 3D drawings, until he picks his
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../public")
    assert len(first) == 7 and all(set(x["text"]) == set(api.SAMPLE_LANGS) for x in first)
    pic = lambda k: f"{api.P}uploads/prev-1231-000000-aaaaaa-pic_{k}-0.png"
    monkeypatch.setattr(api, "to_language", lambda lines, a, b: [f"{b}:{x}" for x in lines])
    b = json.loads(api.ideas_save({"write": True, "ideas": [{"text": {"en": "Fighters at the border"}, "pics": [pic(0), pic(1), pic(2), f"{api.P}uploads/real-x.jpg", "bad"]}]})["body"])["ideas"][0]
    assert b["text"]["so"] == "so:Fighters at the border" and len(b["pics"]) == 3  # no real photo of a person
    tap = lambda seen="": call(api, "GET", f"/studio/ideas/{b['id']}", None, query={"seen": seen})[1]["k"]
    assert [tap(), tap(), tap(), tap()] == [0, 1, 2, 0]
    assert tap("1") == 2 and call(api, "GET", "/studio/ideas")[1]["ideas"][0]["n"] == 3
    assert all(os.path.exists(root + k) for x in api.IDEAS_FIRST for k in x["pics"])  # (every drawing is really there)


def test_a_missing_place_is_never_silent(api, monkeypatch):
    """🗺️ Dec 31 (his film: al-Fashaga and ጌሳን were missing)."""
    monkeypatch.setattr(api, "_osm_place", lambda *a: None)
    monkeypatch.setattr(api, "_wiki_place", lambda *a: None)
    assert api.find_place("Kassala, Sudan") and api.find_place("ከረን") == api.find_place("Keren, Eritrea") and api.find_place("Minneapolis, USA")[0] == 44.98
    assert api.find_place("Atbara river", (14.1, 36.1))[0] < 15 < api.find_place("Atbara, Sudan")[0]  # the river near the story, not the town far in the north
    monkeypatch.setattr(api, "in_english", lambda names, *a: ["Geissan, Sudan"])
    monkeypatch.setattr(api, "local_names", lambda names, *a, **k: names)
    r = call(api, "POST", "/studio/places", {"q": "ጌሳን sudan", "lang": "ti"})[1]
    assert r == {"found": True, "lat": 10.78, "lon": 34.8, "cc": "SD", "name": "ጌሳን"}
    lost = []
    got = api.shot_places([{"name": "Gallabat", "en": "Gallabat, Sudan", "role": "name"}, {"name": "Xyzzy", "en": "Xyzzy, Sudan", "role": "name"}], None, lost)
    assert [p["name"] for p in got] == ["Gallabat"] and lost == ["Xyzzy"]
    assert api.lost_places([{"n": 5, "name": "A"}, {"n": 2, "name": "A"}]) == [{"n": 2, "name": "A"}]
    m = lambda n, *at: {"n": n, "gfx": {"type": "map", "places": [{"name": "x", "lat": a, "lon": 1} for a in at]}}
    assert [x["n"] for x in api.fewer_maps([m(1, 1), m(2, 2), m(5, 1), m(9, 3), m(12, 4), m(15, 5)], [0] * 24)] == [1, 9, 12]


def test_new_3d_scenes(api):
    """🚂🛖🚁 Dec 31 (Fik: "every 3D drawing should be included now")."""
    for shot, key in (({"id": "train"}, "3d/train-passenger-side-morning"), ({"id": "village", "cam": "street", "light": "night"}, "3d/village-street-morning"), ({"id": "heli", "kind": "rescue", "cam": "drone", "light": "evening"}, "3d/heli-rescue-drone-evening"),
                      ({"id": "tank", "cam": "front"}, "3d/tank-front-morning"), ({"id": "march", "force": "army"}, "3d/march-side-army-morning")):
        f = api.shot_make(shot)
        assert f["key"] == key and f["seconds"] == 8 and api.shot_min(f["shot"]) == api.SHOT_GPU_MIN[shot["id"]]


def test_one_box_reads_the_story_and_3d_scenes_are_not_drawn(api, monkeypatch):
    """🍰 Dec 31: the customer pastes anything; scenes that become 3D while the story is read get no picture (hold → skip → draw)."""
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: 'x {"idea": true, "kind": "movie", "sure": false, "lang": "so", "minutes": 9, "title": "Sheeko"}')
    assert call(api, "POST", "/studio/guess", {"text": "a story about a goat in Somali"})[1] == {"idea": True, "kind": "movie", "sure": False, "lang": "so", "minutes": 3, "title": "Sheeko"}
    monkeypatch.setattr(api, "_gpt_text", lambda *a, **k: 1 / 0)
    b = call(api, "POST", "/studio/guess", {"text": "ኵናት ሱዳን ካብ ነዊሕ ጀሚሩ።"})[1]
    assert b["lang"] == "ti" and b["kind"] == "docu" and b["sure"] is False and b["title"] == ""  # the AI is down: the page asks
    started = _paint_set(api, monkeypatch)
    pid = call(api, "POST", "/studio/preview", {"title": "x", "lang": "en", "kind": "docu", "scenes": [f"line {i}" for i in range(6)], "quick": True, "hold": True})[1]["id"]
    api._plan_done_or_next(pid, api._get(api._pv(pid, "state.json")), {"characters": [], "opening": "", "closing": "", "lesson": "", "moment": None,
                           "scenes": [{"draw": f"scene {i}", "who": [], **({"same_as": 0} if i == 1 else {})} for i in range(6)]})
    call(api, "GET", f"/studio/preview/{pid}")
    assert not started
    assert call(api, "POST", f"/studio/preview/{pid}/skip", {"scenes": [1, 4]})[1]["whole"] == 4  # scene 2 shared the picture of scene 1: now it gets its own
    v = call(api, "GET", f"/studio/preview/{pid}")[1]
    assert sorted(started) == ["pic_2", "pic_4", "pic_5"] or len(started) == 3 and not {"pic_0", "pic_3"} & set(started)
    assert v["whole"] == 4


def test_an_example_in_another_language(api, monkeypatch):
    """🌍 Dec 31: Owner → Examples → "Make it in Somali": the same pictures, the words and the voice new, English subtitles; it becomes the example by itself."""
    monkeypatch.setattr(api, "start_job", lambda jid, q: "ok")
    monkeypatch.setattr(api, "to_language", lambda lines, a, b, most=None: [f"{b}:{x}" if x else "" for x in lines])
    pic = lambda k: f"{api.P}uploads/prev-1231-000000-aaaaaa-pic_{k}-0.png"
    sc = lambda k: {"text": f"Scene {k} about the market.", "image": pic(k), "draw": "", "motion": k == 0, "prompt": "goats", "seconds": 5, "gfx": {"type": "place", "name": "Keren", "when": "2026"} if k == 1 else None}
    code, b = call(api, "POST", "/studio/jobs", {"kind": "video", "style": "docu", "voice": "studio_same", "lang": "en", "title": "Market", "scenes": [sc(k) for k in range(3)]})
    api._put(f"{api.P}jobs/{b['id']}/status.json", {"status": "done", "outputs": [f"{api.P}jobs/{b['id']}/out/video.mp4"], "progress": 100})
    api.s3.put_object(Bucket=api.BUCKET, Key=f"{api.P}jobs/{b['id']}/out/video.mp4", Body=b"x")
    api._put(f"{api.P}jobs/{b['id']}/segs/index.json", {"v": 2, "pieces": []})
    api.samples_set({"job_id": b["id"], "kind": "docu"})
    assert set(api.samples_have()["docu"]) == {"en"}
    for step in ("words", "go"):  # (Jan 1: the words are read first)
        api.sample_task({"kind": "docu", "lang": "so", "step": step, "user": {"sub": "admin", "email": "", "name": "", "role": "owner"}})
    mk = json.loads(api.samples_making()["body"])["making"]["docu"]["so"]
    assert mk["status"] == "film", mk
    job = api._get(f"{api.P}jobs/{mk['job']}/job.json")
    assert job["lang"] == "so" and job["title"] == "so:Market" and [x["text"] for x in job["scenes"]][0] == "so:Scene 0 about the market." and job["scenes"][0]["sub"] == "Scene 0 about the market."
    assert [x["image"] for x in job["scenes"]] == [pic(0), pic(1), pic(2)] and job["subs"] == "en" and job["base"] == b["id"] and job["sample_of"] == "docu" and job["scenes"][1]["gfx"]["name"] == "so:Keren"
    api._put(f"{api.P}jobs/{mk['job']}/status.json", {"status": "done", "outputs": [f"{api.P}jobs/{mk['job']}/out/video.mp4"], "progress": 100})
    api.s3.put_object(Bucket=api.BUCKET, Key=f"{api.P}jobs/{mk['job']}/out/video.mp4", Body=b"y")
    api.auto_sample(mk["job"], {**job, "owner": "admin"}, {})
    assert set(api.samples_have()["docu"]) == {"en", "so"} and json.loads(api.samples_making()["body"])["making"] == {}
    api.sample_task({"kind": "ad", "lang": "so", "user": {"sub": "admin"}})
    assert json.loads(api.samples_making()["body"])["making"]["ad"]["so"]["status"] == "failed"


def test_scenario_and_no_map_over_a_3d_scene(api):
    """❓🔴 Dec 31: a 3D scene that did not happen says so; a moving map never hides a 3D film or an AI video."""
    pic = f"{api.P}uploads/real-3d-1.jpg"
    f = api.shot_clean({"shot": {"id": "tank", "cam": "side"}, "maybe": True}, pic, "docu")
    assert f["maybe"] is True and "maybe" not in api.shot_clean({"shot": {"id": "tank"}}, pic, "docu")
    m = {"type": "map", "places": [{"name": "Kassala", "lat": 15.45, "lon": 36.4}, {"name": "Doka", "lat": 13.5, "lon": 35.8}]}
    monkey = {"kind": "video", "style": "docu", "voice": "studio_same", "lang": "en", "scenes": [{"text": "One.", "image": pic, "motion": False, "gfx": m, "footage": {"shot": {"id": "tank"}, "key": "3d/x"}}, {"text": "Two.", "image": None, "draw": "a hill", "motion": True, "gfx": m}, {"text": "Three.", "image": None, "draw": "a hill", "motion": False, "gfx": m}]}
    code, b = call(api, "POST", "/studio/jobs", monkey)
    assert code == 200, b
    assert [bool(x["gfx"]) for x in api._get(f"{api.P}jobs/{b['id']}/job.json")["scenes"]] == [False, False, True]


def test_every_town_in_its_own_country(api):
    """🗺️ Dec 31 (Fik saw Gallabat inside Ethiopia): Gallabat is Sudan, Metema is Ethiopia, on every map, also when an order comes in without a country."""
    two = [{"name": "ጋላባት", "lat": 12.97, "lon": 36.15}, {"name": "Metema", "lat": 12.96, "lon": 36.16}, {"name": "Gedaref", "lat": 14.03, "lon": 35.38}]
    got = api.on_its_side(two)
    assert [p["cc"] for p in got] == ["SD", "ET", "SD"] and [api.country_at(p["lat"], p["lon"]) for p in got] == ["SD", "ET", "SD"]
    assert api.on_its_side(got) == got and got[0]["at"] == [12.97, 36.15] and "at" not in got[2]  # (again = the same; Gedaref is far from any border)
    assert call(api, "POST", "/studio/places", {"side": two})[1]["places"] == got
    assert call(api, "POST", "/studio/places", {"side": [{"name": "Asmara", "lat": 9.0, "lon": 38.7, "cc": "ER"}]})[0] == 400  # (Asmara in the middle of Ethiopia)
    bad = []
    assert api.on_its_side([{"name": "Asmara", "lat": 9.0, "lon": 38.7, "cc": "ER"}, two[2]], bad)[0]["name"] == "Gedaref" and bad == ["Asmara"]
    assert api.on_its_side([{"name": "ባድመ", "lat": 14.73, "lon": 37.8}])[0]["cc"] == "ER" and api.country_at(15.33, 38.93) == "ER" and api.country_at(19.0, 39.0) == ""
    job = {"lang": "ti", "scenes": [{"text": "x", "gfx": {"type": "map", "places": [dict(p) for p in two[:2]]}}, {"text": "y", "footage": api.shot_make({"id": "map", "lang": "ti", "places": [{**two[0], "role": "name"}]})}]}
    old = json.loads(json.dumps(job))
    api.maps_in_language(job, old)
    assert job == old  # ✏️ the maps of a finished film stay
    job["scenes"][0]["gfx"]["places"][1]["name"] = "መተማ"
    job["scenes"][1]["footage"]["shot"]["view"] = "north"
    api.maps_in_language(job, old)
    assert [p["cc"] for p in job["scenes"][0]["gfx"]["places"]] == ["SD", "ET"] and job["scenes"][1]["footage"]["shot"]["places"][0]["cc"] == "SD"
    ad = {"pro_ad": {"parts": [{"type": "map", "places": two[:2]}]}, "scenes": []}
    assert api.maps_in_language(ad)["pro_ad"]["parts"][0]["places"][1]["cc"] == "ET"


def test_music_is_never_a_random_song(api, monkeypatch):
    """🎼 Dec 31 (Fik: "remove it, it is not precise"): "auto" = our AI makes new music; his own pick stays alone; an edit keeps the film's music."""
    monkeypatch.setattr(api, "story_music_idea", lambda *a: "slow oud")
    lib = {"id": "a1", "key": "k1.mp3", "title": "One", "folders": ["docu"]}
    monkeypatch.setattr(api, "music_index", lambda: {"tracks": [lib, {**lib, "id": "b2", "key": "k2.mp3", "title": "Two"}]})
    body = {"kind": "video", "style": "docu", "voice": "studio_same", "title": "t", "scenes": [{"text": "ሰላም", "seconds": 5, "motion": False}] * 2}
    m = api.validate({**body, "music": {"mode": "auto", "volume": "medium"}})["music"]
    assert m["ai"] == {"genre": "calm", "idea": "slow oud"} and m["volume"] == "medium" and all(s["key"] == "@ai" for s in m["sections"])
    m = api.validate({**body, "music": {"id": "a1"}})["music"]
    assert [(s["id"], s["alt"]) for s in m["sections"]] == [("a1", None)] and "own" not in m["sections"][0]
    f = api.film_music({"music": {"ai": None, "sections": [{"from": 0, "to": 1, "id": "a1"}, {"from": 2, "to": 5, "id": "b2"}], "moments": [{"at": 4}], "intro": None}}, 3)
    assert f["sections"][-1]["to"] == 2 and f["moments"] == [] and f["film"] and api.film_music({}, 3) is None


def test_city_model(api, monkeypatch):
    """🏙️ Jan 1 (Fik's picture of a white city model): a real town, its houses checked before anybody pays, kept once, © OpenStreetMap."""
    import city_data
    lat, lon, k = 15.3353, 38.9411, 111320 * __import__("math").cos(__import__("math").radians(15.3353))
    box = lambda x, y, w: [{"lat": lat + b / 111320, "lon": lon + a / k} for a, b in ((x, y), (x + w, y), (x + w, y + w), (x, y + w), (x, y))]
    town = [{"type": "way", "geometry": box(x, y, 14), "tags": {"building": "yes", **({"building:levels": "4"} if x == 0 else {})}} for x in range(-250, 250, 50) for y in range(-250, 250, 50)]
    town += [{"type": "way", "geometry": box(-280, -280, 40)[:2], "tags": {"highway": "primary"}}, {"type": "way", "geometry": box(255, 0, 900)[:2], "tags": {"highway": "residential"}}, {"type": "way", "geometry": box(20, 20, 25), "tags": {"leisure": "park"}}]
    asked = []
    monkeypatch.setattr(city_data, "ask", lambda *a: asked.append(a) or town)
    monkeypatch.setattr(api, "city_spot", lambda q: (lat, lon, "ER") if "Asmara" in q or "ኣስመራ" in q else None)
    ask = lambda c: call(api, "POST", "/studio/places", {"city": c, "lang": "ti"})
    assert ask({"q": "ኣስመራ"})[1] == {"found": True, "name": "ኣስመራ", "lat": lat, "lon": lon, "cc": "ER"} and ask({"q": "zzz"})[1] == {"found": False}
    code, d = ask({"lat": lat, "lon": lon, "size": "s"})
    assert code == 200 and d["n"]["b"] == 100 and d["n"]["known"] == 10 and max(b[0] for b in d["b"]) == 13.4 and len(d["r"]) == 2 and ask({"lat": lat, "lon": lon, "size": "s"})[1] == d and len(asked) == 1
    assert all(abs(v) <= d["half"] for _, _, l in d["r"] for p in l for v in p)  # (cut at the edge)
    f = api.shot_make({"id": "model", "name": "ኣስመራ", "lat": lat, "lon": lon, "size": "s", "cam": "rocket", "light": "night", "lang": "ti", "cc": "ER"})
    assert f["shot"]["cam"] == "turn" and f["shot"]["light"] == "morning" and "OpenStreetMap" in f["credit"] and api.shot_min(f["shot"]) == 12
    job = {"lang": "ti", "scenes": [{"text": "x", "footage": f}]}
    api.maps_in_language(job)
    assert job["scenes"][0]["footage"]["shot"] == f["shot"] and len(asked) == 1
    town.clear()
    code, r = ask({"lat": 1.5, "lon": 30.25, "size": "m"})
    assert code == 400 and "only 0 houses" in r["error"]
    assert api.shot_other_side(f["shot"], 1)["cam"] == "down" and len(api.shots_everywhere({1: f["shot"]}, [{"text": "a"}])) == 1
    with pytest.raises(ValueError):
        api.shot_make({"id": "model", "name": "", "lat": 1, "lon": 1})


def test_examples_in_every_language(api, monkeypatch):
    """🌍 Jan 1 (Fik: "so that I can do everything in Swahili, Somali, Amharic, English"): film, ad and voice; the words are read before the film is made."""
    import copy
    user = {"sub": "admin", "email": "f@x.org", "name": "F", "admin": True, "role": "owner"}
    put = lambda k, v: api._put(api.P + k, v)
    sent = []

    def words(system, msgs, models, deadline=None, ok=None, **k):
        sent.append(system)
        out = [("sw " + (x["line"] if isinstance(x, dict) else x))[:x["most"] if isinstance(x, dict) else 999] if x else "" for x in json.loads(msgs[0]["content"])]
        out = [__import__("re").sub("[\u1200-\u139f]+", "neno", x) for x in out]
        raw = json.dumps(out)
        assert ok(raw)
        return raw
    monkeypatch.setattr(api, "_gpt_text", words)
    monkeypatch.setattr(api, "ad_sounds", lambda l, lang, translate=True: (l, [None] * len(l)))
    monkeypatch.setattr(api, "ad_faces", lambda: [{"id": "f2", "key": "studio/faces/2.jpg", "who": "man", "prompt": "p"}])
    ran = []
    monkeypatch.setattr(api, "_lam", lambda: type("L", (), {"invoke": lambda self, **k: ran.append(json.loads(k["Payload"]))})())
    FILM, AD, VOICE = "1217-182953-e7e8a7", "1228-045740-c36db8", "1229-111242-c8d979"
    sc = [{"text": "ሰላም ኩልኹም።", "image": f"{api.P}uploads/a{i}.jpg", "motion": False, "seconds": 5, "sub": "", "date": "ኣስመራ 1995" if i == 0 else "", "points": ["ሓደ"] if i == 1 else [],
           "gfx": {"type": "count", "from": 0, "to": 250, "label": "ሰባት", "unit": "", "say": "250"} if i == 2 else None} for i in range(3)]
    put(f"jobs/{FILM}/job.json", {"id": FILM, "kind": "video", "style": "docu", "lang": "ti", "title": "ዑፍ", "owner": "x", "voice": "studio_same", "scenes": sc, "opening": {"big": "ዑፍ", "small": "", "seconds": 5, "image": None}, "thumb_text": "ዑፍ!",
                                  "music": {"volume": "low", "ai": None, "intro": None, "outro": None, "moments": [], "sections": [{"from": 0, "to": 2, "mood": "", "id": "a", "key": "studio/music/a.mp3", "title": "a"}]}})
    parts = [{"type": "hook", "say": "Meksova ንነጋዶ።", "title": "ጸብጻብ", "big": "", "face": True}, {"type": "price", "say": "$25 ንወርሒ።", "big": "$25", "rows": [{"name": "ግብሪ", "value": "$25"}]}]
    put(f"jobs/{AD}/job.json", {"id": AD, "kind": "video", "style": "ad", "lang": "ti", "title": "Meksova", "owner": "x", "voice": "studio_same", "scenes": [], "pro_ad": {"name": "Meksova", "parts": parts, "avatar": {"id": "f2", "key": "k"}, "form": {"script": "ሰ"}}})
    put(f"jobs/{VOICE}/job.json", {"id": VOICE, "kind": "voice", "lang": "ti", "title": "", "voice": "studio_same", "owner": "x", "text": "ሰላም።\nከመይ"})
    for j in (FILM, AD, VOICE):
        put(f"jobs/{j}/status.json", {"status": "done", "outputs": []})
    put(f"jobs/{FILM}/segs/index.json", {"v": 2, "pieces": []})
    for kind, j in (("docu", FILM), ("ad", AD), ("voice", VOICE), ("anim", None)):
        api.s3.put_object(Bucket=api.BUCKET, Key=api.sample_key(kind, "ti"), Body=b"x")
        put(f"samples/{kind}.ti.json", {"job": j, "title": "t", "lang": "ti"})
    post = lambda d: json.loads(api.sample_translate_start(d, user)["body"])["making"]
    with pytest.raises(ValueError, match="uploaded file"):  # (the reason is said before anything is written)
        post({"kind": "anim", "lang": "sw"})
    lst = json.loads(api.samples_list(admin=True)["body"])
    assert "uploaded file" in lst["why_not"]["anim"] and "docu" not in lst["why_not"] and lst["have"]["anim"]["ti"]["upload"] and not lst["have"]["ad"]["ti"]["upload"]
    with pytest.raises(ValueError, match="Write the words first"):
        post({"kind": "docu", "lang": "sw", "go": True})
    assert post({"all": "words"})["docu"]["sw"]["status"] == "working"
    todo = [x["hehu_sample"] for x in ran]
    assert {(x["kind"], x["lang"]) for x in todo} == {(k, l) for k in ("docu", "ad", "voice") for l in ("en", "so", "sw", "am")}
    ran.clear()
    post({"all": "words"})
    assert not ran  # (already being written)
    for x in todo:
        if x["lang"] in ("sw", "en"):
            api.sample_task(x)
    now = json.loads(api.samples_making()["body"])["making"]
    film, ad, voice = (now[k]["sw"] for k in ("docu", "ad", "voice"))
    assert film["status"] == ad["status"] == voice["status"] == "words", (film.get("error"), ad.get("error"), voice.get("error"))
    assert film["cost"] > 0 and ad["cost"] > 0 and voice["cost"] > 0
    assert {r["at"] for r in film["rows"]} >= {"title", "opening.big", "scenes.0.text", "scenes.0.date", "scenes.1.points.0", "scenes.2.gfx.label", "thumb_text"}
    assert "pro_ad.parts.1.big" not in {r["at"] for r in ad["rows"]} and "pro_ad.parts.1.rows.0.name" in {r["at"] for r in ad["rows"]}  # (a price is never translated)
    with pytest.raises(ValueError, match="empty"):
        post({"kind": "docu", "lang": "sw", "go": True, "rows": [{"at": "scenes.1.text", "text": " "}]})
    ran.clear()
    post({"kind": "docu", "lang": "sw", "go": True, "rows": [{"at": "scenes.1.text", "text": "Habari zenu."}, {"at": "music", "text": "bad"}]})
    for k in ("ad", "voice"):
        post({"kind": k, "lang": "sw", "go": True})
    for x in ran:
        api.sample_task(x["hehu_sample"])
    now = json.loads(api.samples_making()["body"])["making"]
    got = {k: api._get(f"{api.P}jobs/{now[k]['sw']['job']}/job.json") if now[k]["sw"].get("job") else pytest.fail(str(now[k]["sw"])) for k in ("docu", "ad", "voice")}
    d, a, v = got["docu"], got["ad"], got["voice"]
    assert d["lang"] == "sw" and d["base"] == FILM and d["sample_of"] == "docu" and d["scenes"][1]["text"] == "Habari zenu." and d["scenes"][0]["image"] == sc[0]["image"] and d["scenes"][0]["sub"] and d["music"]["film"]
    assert d["scenes"][2]["gfx"]["to"] == 250 and d["scenes"][2]["gfx"]["say"] == "" and "neno" in d["scenes"][2]["gfx"]["label"] and not [c for c in json.dumps(d["scenes"], ensure_ascii=False) if "\u1200" <= c <= "\u139f"]
    assert a["lang"] == "sw" and a["sample_of"] == "ad" and a["pro_ad"]["parts"][1]["big"] == "$25" and "Meksova" in a["pro_ad"]["parts"][0]["say"] and a["pro_ad"]["avatar"]["id"] == "f2" and a["pro_ad"]["parts"][0]["face"]
    assert v["lang"] == "sw" and v["kind"] == "voice" and "\n" in v["text"]
    monkeypatch.setattr(api, "MAX_JOBS_PER_DAY", 4)
    with pytest.raises(ValueError, match="1 are left today"):
        post({"all": "go"})
    assert "ad" in post({"kind": "ad", "lang": "en", "drop": True}) and "en" not in post({"kind": "ad", "lang": "en", "drop": True}).get("ad", {})
    # the Swahili film is ready: it goes into its place, and the next language still comes from the original
    put(f"jobs/{d['id']}/status.json", {"status": "done", "outputs": [f"{api.P}jobs/{d['id']}/out/video.mp4"]})
    api.s3.put_object(Bucket=api.BUCKET, Key=f"{api.P}jobs/{d['id']}/out/video.mp4", Body=b"v")
    api.auto_sample(d["id"], d, {})
    assert api.samples_have()["docu"]["sw"][2] == d["id"] and api.sample_source("docu")[0] == FILM and "sw" not in json.loads(api.samples_making()["body"])["making"].get("docu", {})
