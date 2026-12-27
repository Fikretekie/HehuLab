#!/bin/bash
# 🌙 HehuLab — one night, two jobs (Fik, Dec 26: "three different girls like what we did for the men, and after that the training").
#   A 👩 nine new women made only from STRANGERS, the ones too close are thrown out (VoicePrivacy method, LibriTTS-R, CC BY 4.0): far away from Ruth, Adiam, Aki AND the journalist. ~20 min
#   B 🏋️ the Tigrinya training: hard words said by real people count 3x, the journalist 5x with her pauses between sentences, quiet ends kept. ~3 hours
# Nothing in your films changes: the new women and the new brain are only used after you listened and said yes. GPU about $9 to $10.
#   bash ~/voice_night.sh             -> starts both
#   bash ~/voice_night.sh women <order>   -> the women's page again
set -o pipefail
export B=hehulab-voices-data P=studio/ SITE=${SITE:-hehulab-kids-staging-807954077262} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1 LESSON=${LESSON:-1227-002808-0735d3}
W=${2:-}
if [ "${1:-start}" = "start" ]; then
  echo "👂 1. Your answers from the listening page"
  echo "   Paste the yellow command from the page here and press Enter (or only press Enter to go on without it):"
  read -r SAID || SAID=""
  id() { echo "$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')"; }
  W=$(id); sleep 1; T=$(id)
  SAID="$SAID" W=$W T=$T python3 - <<'PY' || exit 1
import boto3, json, os, random, re
from boto3.dynamodb.conditions import Attr
from datetime import datetime, timezone
B, P, W, T, LESSON, SAID = (os.environ[k] for k in ("B", "P", "W", "T", "LESSON", "SAID"))
s3 = boto3.client("s3")
random.seed(T)
def get(k, d=None):
    try:
        return json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read())
    except Exception:
        return d
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
# --- his answers decide which brain learns
rep = (get(f"{P}jobs/{LESSON}/status.json", {}) or {}).get("report") or {}
said = SAID if re.search(r"hana\d", SAID) else (get(f"training/v4/answers/{LESSON}.json", {}) or {}).get("said", "")
NAMES = {"film": "how the films are read today", "test": "how our test was read", "her": "the test + the journalist's pauses", "brain": "the test with the FIRST brain"}
picked = {}
for v, b in (rep.get("blind") or {}).items():
    l, m = sorted((f, k) for k, f in b.items() if k in NAMES), re.search(rf"{v}(\d)", said)
    if m and 1 <= int(m[1]) <= len(l):
        picked[v] = l[int(m[1]) - 1][1]
        print(f"   {v.title()}: you chose {NAMES[picked[v]]}")
mine = {int(a): b for a, b in re.findall(r"(?<![a-z\d-])(\d{1,2})([AB=])", said)}
pairs = [p for p in rep.get("pairs") or [] if mine.get(p["n"]) in ("A", "B")]
if pairs:
    print(f"   you and the listening AI: the same answer in {sum(mine[p['n']] == p['ai'] for p in pairs)} of {len(pairs)} (no difference heard: {sum(x == '=' for x in mine.values())})")
if said:
    put(f"training/v4/answers/{LESSON}.json", {"said": said, "picked": picked})
else:
    print("   (no answers: the brain of your films learns)")
base = "training/v2/full/model" if picked and all(x == "brain" for x in picked.values()) else rep.get("base") or (get(f"{P}config/base.json", {}) or {}).get("base") or "training/v2/full/model"
print(f"   the brain that learns: {base}")
# --- the recordings
print("🎙️ 2. Collecting the recordings...")
NAMED = re.compile(r"ደቂስ|ደቂሱ|ደቀሰ|ደቀስ|ደቂሳ|ድቃስ|ድቅስ|ድቅሱ|ቃል|ቓል|ድዓም|ደዓም|ሰሪዕ|ሳሪዕ")
HARD = re.compile("[ቀ-ቍቐ-ቝጸ-ጿጨ-ጯጠ-ጧዐ-ዖሐ-ሗ]")
ENDS = re.compile("[ትቅቕጽጥጭክኽብድግ]$")
def is_hard(text):
    ws = re.findall(r"[\u1200-\u1357]+", text)
    return any(NAMED.search(w) for w in ws) or sum(1 for w in ws if len(HARD.findall(w)) >= 2 or (HARD.search(w) and ENDS.search(w))) >= 2
rows, girls, kw = [], {n: [] for n in ("Ruth", "Adiam", "Aki")}, {"FilterExpression": Attr("audioKey").exists() & Attr("lang").eq("ti")}
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
while True:
    r = t.scan(**kw)
    for it in r["Items"]:
        if it.get("status") not in ("approved", "auto_approved"):
            continue
        who = str(it.get("displayName", "")).lower()
        for n in girls:
            if who.startswith(n.lower()):
                girls[n].append(it["audioKey"])
        text, sec = str(it.get("tigrinyaText") or "").strip(), float(it.get("durationSec") or 0)
        if text and 1.5 <= sec <= 15 and float((it.get("quality") or {}).get("clipRatio") or 0) <= 0.001:
            rows.append({"audio": it["audioKey"], "text": text, "lang": "ti", "speaker": str(it.get("userId")), "sec": sec, "hard": is_hard(text)})
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
if any(len(k) < 3 for k in girls.values()) or len(rows) < 100:
    raise SystemExit("   STOP: not enough recordings found (" + ", ".join(f"{n} {len(k)}" for n, k in girls.items()) + f", {len(rows)} sentences). Nothing was started.")
exam = random.sample([r for r in rows if r["hard"] and len(r["text"]) <= 80 and NAMED.search(r["text"])] or rows, k=8 if len(rows) >= 500 else 2)  # hard sentences it never sees in the training
no = {r["text"] for r in exam}
rows = [r for r in rows if r["text"] not in no]
news = 0
try:
    for l in s3.get_object(Bucket=B, Key="training/v2/news_reader/manifest.jsonl")["Body"].read().decode().splitlines():
        if l.strip():
            m = json.loads(l)
            if 1.5 <= m["seconds"] <= 15 and m["text"] not in no:
                rows.append({"audio": m["audio"], "text": m["text"], "lang": "ti", "speaker": "news_reader", "sec": m["seconds"], "ai_text": bool(m.get("ai_text")), "hard": is_hard(m["text"]) and not m.get("ai_text")}); news += 1
except Exception as e:
    print("   ⚠️ the journalist's sentences were not found:", str(e)[:80])
print(f"   ✓ {len(rows):,} sentences ({sum(r['sec'] for r in rows) / 3600:.1f} hours) · {sum(r['hard'] for r in rows):,} with hard words · {news} from the journalist · 8 kept secret for the exam")
s3.put_object(Bucket=B, Key=f"training/v4/{T}/data.jsonl", Body="\n".join(json.dumps(r, ensure_ascii=False) for r in rows).encode())
now, zero = datetime.now(timezone.utc).isoformat(), {"price_usd": 0, "cost_usd": 0, "seconds": 0}
def start(job):
    put(f"{P}jobs/{job['id']}/job.json", {"owner": "admin", "email": "", "style": "voice", "created": now, "quote": zero, **job})
    put(f"{P}jobs/{job['id']}/status.json", {"id": job["id"], "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
    s3.put_object(Bucket=B, Key=f"{P}queue/{job['id']}", Body=b"")
for k in girls.values():
    random.shuffle(k)
SRC = "1222-002350-315d3b"
far = lambda tag, lo, hi, seed: {"tag": tag, "pseudo": {"avoid": ["Ruth", "Adiam", "Aki", "Journalist"], "far": 6, "take": 4, "seed": seed, "f0": [lo, hi]}}
start({"id": W, "kind": "blendtry", "title": "👩 New women from strangers", "style_keys": {"story1": f"{P}jobs/{SRC}/out/her_story_1.mp3"}, "only_styles": ["story1"],
       "girls": [{"name": n, "keys": k[:40]} for n, k in girls.items()], "avoid_her": True, "own_prompt": True, "her_share": 0.0, "card_prefix": "jb_",
       "pool": {"repo": "mythicinfinity/libritts_r", "splits": ["dev.clean", "test.clean"], "sex": "women"},
       "calibrate": {"Hana (today)": "studio/jobs/1222-005151-b1bc6b/out/blend_story1_mix.mp3", "Zuri (today)": "studio/jobs/1222-021805-e3b61c/out/blend_story1_girl2deep.mp3",
                     "Ayana (today)": "studio/jobs/1222-021805-e3b61c/out/blend_story1_girl3thin.mp3"},
       "variants": [far("woman1", 160, 190, 1), far("woman2", 160, 190, 2), far("woman3", 190, 210, 3), far("woman4", 190, 210, 4), far("woman5", 210, 270, 5), far("woman6", 210, 270, 6),
                    far("woman7", 160, 190, 7), far("woman8", 190, 210, 8), far("woman9", 210, 270, 9)],
       "line": "ቅድሚ ብዙሕ ዓመታት፡ ኣብ ሓንቲ ንእሽቶ ዓዲ ኣብ ከበሳ ኤርትራ፡ ሓደ ለባም ሰብኣይ ይነብር ነበረ። ንሱ ንኹሉ ሰብ ብፍቕሪ ይሰምዖ ነበረ።"})
start({"id": T, "kind": "train", "title": "🏋️ Tigrinya training", "data_key": f"training/v4/{T}/data.jsonl", "base": base, "out": f"training/v4/{T}/model", "budget_min": 150,
       "card": "jb_story_hana", "repeat": {"news_reader": 5}, "repeat_hard": 3, "join_pause": (rep.get("her") or {}).get("sentence") or 0.59, "voices": ["hana", "liban"],
       "tests": [r["text"] for r in exam] + ["ሎሚ ኣብ ኣስመራ ጽቡቕ ኣየር ክህሉ እዩ።", "ቆልዑ ኣብ ቀጽሪ ቤት ትምህርቲ ይጻወቱ ኣለዉ።", "ማይ ምስታይ ንጥዕና ጠቓሚ እዩ።", "ሓደ ግዜ ኣብ ርሑቕ ዓዲ ሓደ ለባም ሓረስታይ ይነብር ነበረ።"],
       "lines": ["እቲ ሳልሳይ እቲ ዝኸፍአ እዩ። ዓን ማስር ዝተባህለ ናይ ግብጺ መርበብ ከም ዝገለጾ፡ መጥቃዕትታት እንተ ተደጋጊሙ፡ ሱዳንን ኢትዮጵያን ብቐጥታ ክዋግኣ ይኽእላ።",
                 "ክሳብ ሕጂ ግና፡ ክልቲኡ ሰራዊት ብቐጥታ ከም ዝተዋግአ ዘርኢ ጸብጻብ ኣይረኸብናን። እዚ ኣገዳሲ ነጥቢ እዩ።", exam[0]["text"], exam[1]["text"]]})
PY
  echo "🚀 3. Starting the GPU machines (two, so the women don't wait for the training)..."
  aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out --payload '{"hehu_wake": {"why": "script"}}' /tmp/watch.json >/dev/null && echo "   ✓ asked (5 to 10 minutes to start)"
  echo
  echo "🏋️ The training runs alone (about 3 hours). TOMORROW run:"
  echo "   bash ~/voice_learn.sh page $T"
  echo
  echo "👩 Live progress of the new women (about 20 minutes). If this window closes:  bash ~/voice_night.sh women $W"
fi
[ -n "$W" ] || { echo "Which order? For example: bash ~/voice_night.sh women 1227-..."; exit 1; }
LAST=""
for i in $(seq 1 180); do
  LINE=$(aws s3 cp s3://$B/${P}jobs/$W/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('message',''))" 2>/dev/null)
  [ -n "$LINE" ] && [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  sleep 20
done
[[ "$LINE" == done* ]] || { echo "   Not ready. Send Claude the lines above."; exit 1; }
W=$W python3 - <<'PY'
import boto3, json, os
B, P, SITE, W = (os.environ[k] for k in ("B", "P", "SITE", "W"))
s3 = boto3.client("s3")
st = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{W}/status.json")["Body"].read())
r = st.get("report") or {}
top = lambda x: max((x.get("like") or {"?": 0}).items(), key=lambda y: y[1])
limit = min(75, (r.get("stranger") or 74) + 1)  # closer than 9 of 10 total strangers = thrown out
good = {x["name"] for x in r.get("tries") or [] if x.get("like") and top(x)[1] < limit}
print("\n━━━ 🚫 Is anybody we know still inside? ━━━")
for x in (r.get("calib") or []) + (r.get("tries") or []):
    n, v = top(x)
    if x["name"].startswith("story1_"):
        print(f"  {x['name'].replace('story1_', ''):15} {'✅ like a total stranger' if x['name'] in good else f'🗑️ thrown out (a little like {n})'}" + f" · {x['clear_pct']}% clear")
    else:
        print(f"  {x['name']:15} {'❌ like ' + n if v >= limit else 'like a stranger'}")
rows = ""
for k in sorted(st.get("outputs") or []):
    f = k.rsplit("/", 1)[-1]
    if f[len("blend_"):-4] not in good:
        continue
    s3.copy_object(CopySource={"Bucket": B, "Key": k}, Bucket=SITE, Key=f"listen/{W}/{f}", ContentType="audio/mpeg", MetadataDirective="REPLACE")
    rows += f'<div class="r"><b>👩 {f[:-4].replace("blend_story1_", "").replace("woman", "Woman ")}</b><audio controls preload="none" src="{f}"></audio></div>'
page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>HehuLab new women</title>
<style>body{{font:18px sans-serif;background:#0b1a33;color:#fff;max-width:760px;margin:24px auto;padding:0 16px}}.r{{background:#13284d;border-radius:14px;padding:16px;margin:14px 0}}audio{{width:100%;margin-top:8px}}b{{font-size:21px}}</style>
<h1>👩 {len(good)} women who don't exist</h1><p>Made only from strangers. 1, 2 and 7 are deep, 3, 4 and 8 in the middle, 5, 6 and 9 light. Keep all you like, and tell Claude if one still sounds like somebody you know.</p>{rows}"""
s3.put_object(Bucket=SITE, Key=f"listen/{W}/index.html", Body=page.encode(), ContentType="text/html; charset=utf-8", CacheControl="no-cache")
print(f"\n✅ {len(good)} new women passed. Open this page and listen:\n   https://staging.hehulab.org/listen/{W}/index.html")
PY
