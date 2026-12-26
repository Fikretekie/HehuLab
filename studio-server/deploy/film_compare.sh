#!/bin/bash
# 💰 Dec 26 (Fik): the real cost of your last long films side by side + a check of the newest one (big graphics, voice).
# Read-only: starts nothing, changes nothing, costs nothing.      bash ~/film_compare.sh [order] [order]
export BUCKET=${BUCKET:-hehulab-voices-data} AWS_REGION=us-east-1
python3 - "$@" <<'PY'
import json, os, sys
from collections import Counter
import boto3
B, P = os.environ["BUCKET"], "studio/"
s3 = boto3.client("s3", region_name="us-east-1")
def keys(prefix):
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=prefix):
        yield from page.get("Contents", [])
def text(key):
    try:
        return s3.get_object(Bucket=B, Key=key)["Body"].read().decode("utf-8", "replace")
    except Exception:
        return ""
def get(key):
    try:
        return json.loads(text(key))
    except Exception:
        return {}
films = sys.argv[1:]
if not films:
    ids = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=f"{P}jobs/", Delimiter="/"):
        ids += [x["Prefix"].rstrip("/").rsplit("/", 1)[-1] for x in page.get("CommonPrefixes", [])]
    for jid in sorted(ids, reverse=True)[:80]:
        j = get(f"{P}jobs/{jid}/job.json")
        if j.get("kind") == "video" and len(j.get("scenes") or []) >= 40 and not j.get("base") and get(f"{P}jobs/{jid}/status.json").get("status") == "done":
            films.append(jid)
        if len(films) == 3:
            break
if not films:
    sys.exit("No long finished film found.")
def money(v):
    return "not noted" if v is None else f"${v:.2f}"
for n, jid in enumerate(films):
    j, st = get(f"{P}jobs/{jid}/job.json"), get(f"{P}jobs/{jid}/status.json")
    pieces = get(f"{P}jobs/{jid}/segs/index.json").get("pieces") or []
    mins = sum(float(x.get("dur") or 0) for x in pieces) / 60
    rate, took = float(st.get("gpu_rate") or 2.24), float(st.get("took_seconds") or 0)
    hours = (took + 180) / 3600
    help_ = float(st.get("helper_seconds") or 0) / 3600
    gpu, virginia = hours * rate + help_ * 2.24 + float(st.get("oregon_usd") or 0), (hours + help_) * 2.24
    bills = [int(o["Key"].rsplit("/", 1)[-1].split("-")[0]) / 1e6 for pid in (j.get("pv_ids") or []) for o in keys(f"{P}previews/{pid}/spent/")]
    pic = [v for v in bills if abs(v - .018) < 1e-6 or abs(v - .035) < 1e-6]
    ai = [v for v in bills if v not in pic]
    print(f"\n━━━ 🎞️ {jid} · {str(j.get('title') or '')[:45]} ━━━")
    print(f"  length {mins:.1f} min · {len(j.get('scenes') or [])} scenes · {sum(1 for x in j.get('scenes') or [] if x.get('motion'))} moving · voice {j.get('voice')} · {j.get('delivery') or 'standard'} · {j.get('quality') or 'hd'}")
    print(f"  made in {st.get('made_in') or 'virginia'} in {took / 60:.0f} min · ${rate:.2f} an hour · helpers {help_ * 60:.0f} min")
    print(f"  GPU            {money(gpu)}   (the same minutes in Virginia: {money(virginia)})")
    print(f"  pictures       {money(sum(pic)) if bills else 'not noted'}   ({len(pic)} drawn: " + ", ".join(f"{c} x ${v:.3f}" for v, c in Counter(pic).items()) + ")")
    print(f"  AI text, rest  {money(sum(ai)) if bills else 'not noted'}   ({len(ai)} calls)")
    if bills:
        t = gpu + sum(bills)
        print(f"  TOTAL          {money(t)}" + (f"   = {money(t / mins)} for each minute of film" if mins else ""))
    if n:
        continue
    print("  ── big graphics ──")
    at, k, big = 0.0, 0, 0
    cards = len(pieces) - len(j.get("scenes") or [])
    for i, s in enumerate(j.get("scenes") or []):
        g = s.get("gfx") or {}
        if g.get("type") in ("line", "ring", "count", "bar"):
            big += 1
            before = sum(float(x.get("dur") or 0) for x in pieces[:i + 1])
            print(f"  scene {i + 1} (about {int(before // 60)}:{int(before % 60):02d}): {json.dumps({a: b for a, b in g.items() if a != 'points'}, ensure_ascii=False)[:230]}")
    print("  all graphics in the order:", dict(Counter((s.get("gfx") or {}).get("type") for s in j.get("scenes") or [] if s.get("gfx"))))
    if not big:
        print("  ❌ no big graphic was in the order: it was lost before the machine got it")
    logs = [f"{P}worker/log_oregon.txt", f"{P}worker/log.txt"] + [o["Key"] for o in sorted(keys(f"{P}worker/logs/"), key=lambda o: o["LastModified"], reverse=True)[:12]]
    log = next((t for t in map(text, logs) if jid in t), "")
    print("  ── the machine's notes ──" if log else "  ⚠️ the machine's log is not there any more")
    for ln in log[log.find(jid):].splitlines() if log else []:
        if any(w in ln for w in ("screen graphic", "voice check", "two halves", "again, one after", "voice card", "clip made", "can't be opened", "face side")):
            print("  " + ln.strip()[:200])
PY
