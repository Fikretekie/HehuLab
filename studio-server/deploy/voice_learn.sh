#!/bin/bash
# 🎧 HehuLab — the listening lesson, step 1 (Fik, Dec 26). Nothing in your films changes; the voices are only TESTED.
#   bash ~/voice_learn.sh                    -> starts it: her pauses, 3 ways of reading, hard words (about 45 minutes, about $2 to $3 of GPU)
#   bash ~/voice_learn.sh page <order>       -> makes the listening page again
#   bash ~/voice_learn.sh check <order> ...  -> compares your answers with the listening AI (the page writes this command for you)
export B=hehulab-voices-data P=studio/ SITE=${SITE:-hehulab-kids-staging-807954077262} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
MODE=${1:-start}; JID=${2:-}
if [ "$MODE" = "start" ]; then
  JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
  echo "🎧 The listening lesson (order $JID)"
  echo "1. Looking for your hard words in the recordings people already made..."
  JID=$JID python3 - <<'PY' || exit 1
import boto3, json, os, random, re
from boto3.dynamodb.conditions import Attr
from datetime import datetime, timezone
B, P, JID = os.environ["B"], os.environ["P"], os.environ["JID"]
s3 = boto3.client("s3")
random.seed(JID)
NAMED = re.compile(r"ደቂስ|ደቂሱ|ደቀሰ|ደቀስ|ደቂሳ|ድቃስ|ድቅስ|ድቅሱ|ቃል|ቓል|ድዓም|ደዓም|ሰሪዕ|ሳሪዕ")          # Fik's own words
HARD = re.compile("[ቀ-ቍቐ-ቝጸ-ጿጨ-ጯጠ-ጧዐ-ዖሐ-ሗ]")                                    # ቀ ቐ ጸ ጨ ጠ ዐ ሐ
ENDS = re.compile("[ትቅቕጽጥጭክኽብድግ]$")                                              # words that END hard
rows, kw = [], {"FilterExpression": Attr("audioKey").exists() & Attr("lang").eq("ti")}
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
while True:
    r = t.scan(**kw)
    for it in r["Items"]:
        text = re.sub(r"\s+", " ", str(it.get("tigrinyaText") or "")).strip()
        if it.get("status") in ("approved", "auto_approved") and 15 <= len(text) <= 95 and 1.5 <= float(it.get("durationSec") or 0) <= 14:
            words = [w for w in re.findall(r"[\u1200-\u1357]+", text) if len(w) >= 2]
            named = [w for w in words if NAMED.search(w)]
            hard = sorted({w for w in words if len(HARD.findall(w)) >= 2 or (HARD.search(w) and ENDS.search(w))} - set(named), key=lambda w: -len(HARD.findall(w)))
            if named or hard:
                rows.append({"text": text, "audio": it["audioKey"], "words": (named + hard)[:3], "named": len(named), "hard": len(hard)})
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
random.shuffle(rows)
take, seen, texts = [], {}, set()
def add(r, most):
    if r["text"] in texts or all(seen.get(w, 0) >= most for w in r["words"]):
        return
    take.append({k: r[k] for k in ("text", "audio", "words")}); texts.add(r["text"])
    for w in r["words"]:
        seen[w] = seen.get(w, 0) + 1
for r in [x for x in rows if x["named"]]:
    if len(take) < 16: add(r, 3)
for r in sorted([x for x in rows if not x["named"]], key=lambda x: -x["hard"]):
    if len(take) < 40: add(r, 1)
if len(take) < 8:
    raise SystemExit("   STOP: too few recordings with hard words. Send Claude this line.")
print(f"   ✓ {len(rows):,} recorded sentences have hard words · {len(take)} chosen for practice")
print("   words: " + " · ".join(sorted(seen, key=lambda w: (not NAMED.search(w), w))[:60]))
keys = [o["Key"] for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix="news_reader/") for o in pg.get("Contents", []) if o["Key"].lower().endswith((".mp3", ".m4a", ".wav"))]
print(f"   ✓ {len(keys)} recordings of the journalist")
job = {"id": JID, "kind": "voicelearn", "owner": "admin", "email": "", "style": "voice", "title": "🎧 Listening lesson, step 1", "voices": ["hana", "liban"],
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}, "keys": keys[:8], "practice": take, "reads": 6, "pairs": 20,
       "lines": ["ከም ዓረቢ ትዌንቲ ዋን፡ ጋዜጣ ፋይናንሻል ታይምስ፡ ኣብዚ ዓመት ኣማኢት ናይ ጽዕነት በረራታት ካብ ኢማራት ናብ ኢትዮጵያ ከም ዝተመዝገበ ጽሒፋ።",
                 "እቲ ሳልሳይ እቲ ዝኸፍአ እዩ። ዓን ማስር ዝተባህለ ናይ ግብጺ መርበብ ከም ዝገለጾ፡ መጥቃዕትታት እንተ ተደጋጊሙ፡ ሱዳንን ኢትዮጵያን ብቐጥታ ክዋግኣ ይኽእላ።",
                 "ክሳብ ሕጂ ግና፡ ክልቲኡ ሰራዊት ብቐጥታ ከም ዝተዋግአ ዘርኢ ጸብጻብ ኣይረኸብናን። እዚ ኣገዳሲ ነጥቢ እዩ።"]}
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{JID}/job.json", job)
put(f"{P}jobs/{JID}/status.json", {"id": JID, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{JID}", Body=b"")
PY
  echo "2. Starting the GPU machine..."
  aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out --payload '{"hehu_wake": {"why": "script"}}' /tmp/watch.json >/dev/null && echo "   ✓ asked (it takes 5 to 10 minutes to start)"
  echo "3. Live progress (about 45 minutes). If this window closes, the work goes on; later run:  bash ~/voice_learn.sh page $JID"
fi
[ -n "$JID" ] || { echo "Which order? For example: bash ~/voice_learn.sh $MODE 1226-..."; exit 1; }
if [ "$MODE" != "check" ]; then
  LAST=""
  for i in $(seq 1 360); do
    LINE=$(aws s3 cp s3://$B/${P}jobs/$JID/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('progress',0), '% ·', s.get('message',''))" 2>/dev/null)
    [ -n "$LINE" ] && [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST=$LINE
    case "$LINE" in done*|failed*) break;; esac
    sleep 20
  done
  [[ "$LINE" == done* ]] || { echo "   Not ready. Send Claude the lines above."; exit 1; }
fi
MODE=$MODE JID=$JID python3 - "${@:3}" <<'PY'
import boto3, html, json, os, re, sys
B, P, SITE, JID, MODE = (os.environ[k] for k in ("B", "P", "SITE", "JID", "MODE"))
s3 = boto3.client("s3")
st = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{JID}/status.json")["Body"].read())
r = st.get("report") or {}
NAMES = {"film": "🎞️ how the FILMS are read today", "test": "🧪 how our voice TEST was read", "her": "👩‍💼 test + the JOURNALIST'S pauses", "brain": "🧠 test with the FIRST brain (used in our tests)",
         "old": "⬅️ the OLD brain", "new": "🆕 the NEW brain (after the training)"}
ways = {v: sorted((f, k) for k, f in b.items() if k in NAMES) for v, b in (r.get("blind") or {}).items()}
if MODE == "check":
    said = " ".join(sys.argv[1:])
    s3.put_object(Bucket=B, Key=f"training/v4/answers/{JID}.json", Body=json.dumps({"said": said}).encode())
    print("━━━ 🎚️ Which reading did you like most? ━━━")
    for v, l in ways.items():
        m = re.search(rf"{v}(\d)", said)
        if m and 1 <= int(m[1]) <= len(l):
            print(f"  {v}: number {m[1]} = {NAMES[l[int(m[1]) - 1][1]]}")
        print("     all: " + " · ".join(f"{i + 1} = {k} ({r['blind'][v].get('clear_' + k)}% clear)" for i, (_, k) in enumerate(l)))
    mine = {int(a): b for a, b in re.findall(r"(?<![a-z\d])(\d+)([AB=])", said)}
    pairs = [p for p in r.get("pairs") or [] if mine.get(p["n"]) in ("A", "B")]
    same = [p for p in pairs if mine[p["n"]] == p["ai"]]
    print("━━━ 👂 You and the listening AI ━━━")
    if pairs:
        part = len(same) / len(pairs)
        print(f"  same answer: {len(same)} of {len(pairs)} ({100 * part:.0f}%) · no difference heard: {sum(1 for x in mine.values() if x == '=')}")
        print("  " + ("✅ it hears what you hear: it can be a teacher" if part >= .8 and len(pairs) >= 10 else "⚠️ not sure enough: it must not teach alone"))
        for p in pairs:
            if p not in same:
                print(f"  different: {p['n']} · AI {p['ai']} ({p['scores'][0]} against {p['scores'][1]}) · {p['text']}")
    else:
        print("  no answers found")
    sys.exit()
h = r.get("her") or {}
if h:
  print("\n━━━ ⏱️ The journalist ━━━")
  print(f"  short breath {h.get('breath')} s · end of a sentence {h.get('sentence')} s · {h.get('letters')} letters a second · from {h.get('pauses')} pauses")
print(f"  brain of the films: {r.get('base')}")
print("━━━ 🗣️ Hard letters: how well they are understood ━━━")
for c, x in sorted((r.get("letters") or {}).items(), key=lambda y: y[1]["voice"]):
    print(f"  {c}: our voice {x['voice']}% · a person {x['person']}% · {x['n']} words")
print("━━━ 🗣️ The hardest words ━━━")
for w in (r.get("words") or [])[:20]:
    print(f"  {w['word']}: our voice {w['voice']}% · the person {w['person']}%")
q = html.escape
play = lambda f: f'<audio controls preload="none" src="{q(f)}"></audio>'
one = "".join(f'<div class="r"><b>{q(v.title())}</b>: which one sounds like a professional narrator?' + "".join(
    f'<label><input type="radio" name="w_{v}" value="{v}{i + 1}"> Number {i + 1}</label>{play(f)}' for i, (f, _) in enumerate(l)) + "</div>" for v, l in ways.items())
two = "".join(f'<div class="r"><p class="t">{p["n"]}. {q(p["text"])}</p>' + "".join(
    '<label><input type="radio" name="p%d" value="%d%s"> %s is better</label>%s' % (p["n"], p["n"], x, x, play("p%02d_%s.mp3" % (p["n"], x))) for x in "AB")
    + '<label><input type="radio" name="p%d" value="%d="> I hear no difference</label></div>' % (p["n"], p["n"]) for p in r.get("pairs") or [])
page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>HehuLab listening</title>
<style>body{{font:18px sans-serif;background:#0b1a33;color:#fff;max-width:760px;margin:24px auto;padding:0 16px 190px}}.r{{background:#13284d;border-radius:14px;padding:16px;margin:14px 0}}
.t{{font-size:20px;margin:0 0 6px}}audio{{width:100%;margin:6px 0 12px}}label{{display:block;margin-top:8px;font-weight:bold;cursor:pointer}}input{{width:20px;height:20px;vertical-align:middle}}
#bar{{position:fixed;left:0;right:0;bottom:0;background:#ffc93c;color:#102542;padding:12px 16px}}#cmd{{width:100%;box-sizing:border-box;font:14px monospace;height:52px}}button{{font-size:17px;font-weight:bold;padding:8px 16px;border-radius:10px}}</style>
<h1>🎧 Listen and choose</h1><p>Don't guess what is what. Choose only with your ears. The answers are hidden.</p>
<h2>1 · The narration</h2>{one}{("<h2>2 · The hard words</h2><p>Which one says the words better and ends well?</p>" + two) if two else ""}
<div id="bar"><b id="n"></b> When you finish, copy this and run it in CloudShell:<textarea id="cmd" readonly></textarea><button onclick="c.select();navigator.clipboard?navigator.clipboard.writeText(c.value):document.execCommand('copy');this.textContent='✓ Copied'">📋 Copy</button></div>
<script>const c=document.getElementById("cmd"),K="learn-{JID}";let S={{}};try{{S=JSON.parse(localStorage.getItem(K)||"{{}}")}}catch(e){{}}
const all=[...new Set([...document.querySelectorAll("input")].map(x=>x.name))];
function show(){{const v=all.map(n=>S[n]).filter(Boolean);document.getElementById("n").textContent=v.length+" of "+all.length+" answered.";c.value="bash ~/voice_learn.sh check {JID} "+v.join(" ")}}
document.querySelectorAll("input").forEach(x=>{{if(S[x.name]===x.value)x.checked=true;x.onchange=()=>{{S[x.name]=x.value;try{{localStorage.setItem(K,JSON.stringify(S))}}catch(e){{}}show()}}}});
document.querySelectorAll("audio").forEach(a=>a.onplay=()=>document.querySelectorAll("audio").forEach(b=>b!==a&&b.pause()));show()</script>"""
n = 0
for k in st.get("outputs") or []:
    s3.copy_object(CopySource={"Bucket": B, "Key": k}, Bucket=SITE, Key=f"listen/{JID}/{k.rsplit('/', 1)[-1]}", ContentType="audio/mpeg", MetadataDirective="REPLACE")
    n += 1
s3.put_object(Bucket=SITE, Key=f"listen/{JID}/index.html", Body=page.encode(), ContentType="text/html; charset=utf-8", CacheControl="no-cache")
print(f"\n✅ {n} readings ready. Open this page, listen and tap:\n   https://staging.hehulab.org/listen/{JID}/index.html")
PY
