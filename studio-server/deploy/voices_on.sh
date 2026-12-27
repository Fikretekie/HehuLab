#!/bin/bash
# 🎙️ HehuLab — opens the 10 new voices for customers (Dec 27, Fik: "let's put the new voices"). Run it AFTER go.sh and after voices_all.sh is done.
# It copies the ▶ samples to their own place, opens each voice in the languages that were made, and lets Tigrinya be read by the brain Fik heard them with.
#   bash ~/voices_on.sh <order>                      -> all 10 voices, all 5 languages
#   bash ~/voices_on.sh <order> no-w3-so no-m4       -> without Winta in Somali, and without Yonas at all
#   bash ~/voices_on.sh off                          -> back to the six old voices (nothing is deleted)
set -o pipefail
export B=hehulab-voices-data P=studio/ AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1 ORDER="${1:-}"
[ -n "$ORDER" ] || { echo "Which order? For example: bash ~/voices_on.sh 1227-..."; exit 1; }
shift
NOT="$*" python3 - <<'PY'
import boto3, json, os, re, sys
from datetime import datetime, timezone
B, P, ORDER, NOT = (os.environ[k] for k in ("B", "P", "ORDER", "NOT"))
s3 = boto3.client("s3")
NAMES = {"w1": "Luwam", "w2": "Rahwa", "w3": "Winta", "w4": "Semhar", "w5": "Senait", "m1": "Liban", "m2": "Dawit", "m3": "Omari", "m4": "Yonas", "m5": "Robel"}
LANGS, BRAIN, CFG, BASE = ("ti", "am", "sw", "so", "en"), "training/v4/1227-030505-021544/model", f"{P}config/new_voices.json", f"{P}config/base.json"


def get(k):
    try:
        return json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read())
    except Exception as e:
        if "NoSuchKey" in str(e) or "404" in str(e):
            return {}
        sys.exit(f"   STOP: {k} could not be read ({e}). Nothing was changed.")


def put(k, o):
    s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")


def there(k):
    try:
        s3.head_object(Bucket=B, Key=k)
        return True
    except Exception:
        return False


base, now = get(BASE), get(CFG)
if ORDER == "off":
    put(CFG, {**now, "on": False})
    by = {k: v for k, v in (base.get("by_lang") or {}).items() if k != "ti"}
    if now.get("ti_before"):
        by["ti"] = now["ti_before"]
    put(BASE, {**base, "by_lang": by})
    sys.exit("✅ Back to the six old voices. Reload the Studio page.")
no = set()
for w in NOT.split():
    m = re.fullmatch(r"no-([wm][1-5])(?:-(ti|am|sw|so|en))?", w)
    if not m:
        sys.exit(f"   STOP: I don't understand '{w}'. Write for example no-w3-so (Winta, not in Somali) or no-m4 (no Yonas). Nothing was changed.")
    no |= {(m[1], x) for x in ([m[2]] if m[2] else LANGS)}
if not there(f"{BRAIN}/t3_hehu.pt"):
    sys.exit("   STOP: the trained brain is missing. Nothing was changed.")
samples, missing = {}, []
for i, name in NAMES.items():
    want = {"ti": "story", "ti_news": "news", "ti_lively": "lively", "am": "am", "sw": "sw", "so": "so", "en": "en"}
    want = {k: v for k, v in want.items() if (i, k[:2]) not in no}
    if not want:
        continue
    bad = [c for c in ("story", "news", "lively") if not there(f"training/v2/cards2/cards/jb_{c}_{i}.pt")]
    if bad:
        missing.append(f"{name}: no voice card ({', '.join(bad)})"); continue
    for k, f in want.items():
        src = f"{P}jobs/{ORDER}/out/{f}_{i}.mp3"
        if not there(src):
            missing.append(f"{name}: no {k} sample"); continue
        s3.copy_object(CopySource={"Bucket": B, "Key": src}, Bucket=B, Key=f"{P}voices/{ORDER}/{k}_{i}.mp3", ContentType="audio/mpeg", MetadataDirective="REPLACE")
        samples.setdefault(i, {})[k] = f"{P}voices/{ORDER}/{k}_{i}.mp3"
if not any(k == "ti" for v in samples.values() for k in v):
    sys.exit("   STOP: no finished voices in this order. Is voices_all.sh done? Nothing was changed.")
by = base.get("by_lang") or {}
before = now.get("ti_before") if now.get("on") else by.get("ti")
put(BASE, {**base, "by_lang": {**by, "ti": BRAIN}})
put(CFG, {"on": True, "samples": samples, "order": ORDER, "ti_before": before, "at": datetime.now(timezone.utc).isoformat()})
for i, name in NAMES.items():
    print(f"   {'👩' if i[0] == 'w' else '👨'} {name:7} {' '.join(x for x in LANGS if x in samples.get(i, {})) or 'not open'}")
for m in missing:
    print("   ⚠️", m)
print(f"\n✅ {len(samples)} voices are open. Reload the Studio page.\n   To go back: bash ~/voices_on.sh off")
PY
