#!/bin/bash
# 🔎 HehuLab — which of the 10 voices is clear in Tigrinya, and do they all use the same trained brain? Only looks: no cost, no change.
#   bash ~/voice_check.sh
export AWS_DEFAULT_REGION=us-east-1
python3 - <<'PY'
import boto3, json, re
B, P = "hehulab-voices-data", "studio/"
s3 = boto3.client("s3")
NAMES = {"w1": "Luwam", "w2": "Rahwa", "w3": "Winta", "w4": "Semhar", "w5": "Senait", "m1": "Liban", "m2": "Dawit", "m3": "Omari", "m4": "Yonas", "m5": "Robel"}


def get(k):
    try:
        return json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read())
    except Exception:
        return {}


def keys(prefix):
    for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=prefix):
        yield from pg.get("Contents", [])


base = get(f"{P}config/base.json")
print("━━━ Lines for Claude (copy all) ━━━")
print("🧠 Tigrinya brain, one for all 10 voices:", (base.get("by_lang") or {}).get("ti") or base.get("base") or "the first one")
got = {i: [] for i in NAMES}
jobs = {o["Key"].split("/")[2]: o["LastModified"] for o in keys(f"{P}jobs/12") if o["Key"].endswith("/job.json")}
for w in sorted(jobs, key=jobs.get)[-250:]:
    if not "1227-" <= w:
        continue
    job = get(f"{P}jobs/{w}/job.json")
    if job.get("kind") == "stylecards" and job.get("people"):
        for t in (get(f"{P}jobs/{w}/status.json").get("report") or {}).get("tries") or []:
            m = re.fullmatch(r"(story|news|lively)_([wm][1-5])", str(t.get("name")))
            if m and t.get("clear_pct") is not None:
                got[m[2]].append((m[1], round(t["clear_pct"])))
print("\n🎧 What our listening AI understood when each voice was made (100 = every word):")
rows = sorted(((sum(p for _, p in v) / len(v), i, v) for i, v in got.items() if v), reverse=True)
for a, i, v in rows:
    print(f"   {'👩' if i[0] == 'w' else '👨'} {NAMES[i]:7} {a:5.1f}   from {len(v)} readings: " + " ".join(str(p) for _, p in v))
if not rows:
    print("   no saved scores found")
print("\n🎙️ Your last Voice only orders:")
logs = {}
last = [w for w in sorted(jobs, key=jobs.get, reverse=True)[:40]]
n = 0
for w in last:
    job = get(f"{P}jobs/{w}/job.json")
    if job.get("kind") != "voice" or n >= 6:
        continue
    n += 1
    if not logs:
        for o in sorted(keys(f"{P}worker/logs/"), key=lambda o: o["LastModified"], reverse=True)[:8]:
            try:
                logs[o["Key"]] = s3.get_object(Bucket=B, Key=o["Key"])["Body"].read().decode("utf8", "replace")
            except Exception:
                pass
    pct = ""
    for t in logs.values():
        m = re.search(re.escape(w) + r"[\s\S]{0,20000}?ITEM_DONE \S+ ([\d.]+) (\d+)", t)
        if m:
            pct = f"{m[1]} s of voice · {m[2]} of 100"
            break
    text = str(job.get("text") or " ".join(job.get("texts") or []))
    print(f"   {w} · {NAMES.get(job.get('voice'), job.get('voice'))} · {job.get('lang', 'ti')} · {pct or 'score not in the logs'} · {text[:30]}")
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
PY
