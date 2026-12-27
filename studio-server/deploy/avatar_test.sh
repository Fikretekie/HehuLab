#!/bin/bash
# 🧑‍💼 HehuLab — talking avatars for ads (Dec 27, Fik: "let's go ahead and test both of them"). Nothing in the Studio changes for customers.
#   bash ~/avatar_test.sh faces          -> draws 6 invented people (10 to 20 cents) and prints a page: pick a number
#   bash ~/avatar_test.sh start 1        -> face 1 reads the Meksova words in both programs, side by side (about 45 minutes, about $2 of GPU)
#   bash ~/avatar_test.sh page <order>   -> the result again (starts nothing)
#   bash ~/avatar_test.sh again <order>  -> only the program that failed is made again, with the same face and the same voice
set -o pipefail
export B=hehulab-voices-data BUCKET=hehulab-voices-data P=studio/ SITE=${SITE:-hehulab-kids-staging-807954077262} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
CODE=${CODE:-studio-next}; RAW=https://raw.githubusercontent.com/Fikretekie/HehuLab/$CODE/studio-server; W=""
D=$(mktemp -d); trap 'rm -rf $D' EXIT

if [ "${1:-}" = "faces" ]; then
  echo "1. Drawing 6 people who do not exist (about 1 minute)..."
  curl -fsSL $RAW/api/studio_api.py -o $D/studio_api.py || { echo "   STOP: GitHub did not answer. Run it again."; exit 1; }
  cd $D && python3 -u - <<'PY'
import base64, concurrent.futures, html, json, os, sys, time, urllib.error, urllib.request
sys.path.insert(0, ".")
import studio_api as api
B, P, SITE = os.environ["B"], os.environ["P"], os.environ["SITE"]
KEY = api.secret("openrouter_key")
LOOK = ("Photorealistic vertical photo for a phone ad, shot on a real camera with an 85 mm lens: one person, an ordinary, invented person who does not look like any famous or real person. "
        "Framed from the head to the waist, standing, looking straight into the camera, warm friendly face, mouth closed in a light smile, both hands relaxed and visible in front of the body with five fingers each, "
        "clear space above the head. Natural skin with pores and small imperfections, soft daylight from a window, background softly out of focus. No text, no letters, no logo, no jewelry in front of the mouth, no microphone. ")
FACES = [
 {"who": "Habesha woman", "sex": "w", "look": "a 28-year-old Eritrean Tigrinya woman, medium brown skin, fine features, large dark eyes, long dark curly hair worn loose, simple cream blouse, in a small bright office"},
 {"who": "Habesha man", "sex": "m", "look": "a 36-year-old Eritrean Tigrinya man, brown skin, short black curly hair, short neat beard, dark blue work jacket over a gray t-shirt, beside a big truck parked in a yard"},
 {"who": "Somali woman", "sex": "w", "look": "a 27-year-old Somali woman, dark brown skin, soft oval face, plain teal hijab, matching long-sleeved modest dress, in a bright small shop"},
 {"who": "East African man", "sex": "m", "look": "a 32-year-old Kenyan man, dark brown skin, very short hair, clean shaven, light blue shirt with rolled sleeves, in a modern cafe"},
 {"who": "European woman", "sex": "w", "look": "a 34-year-old German woman, fair skin with light freckles, shoulder-length light brown hair, green knitted sweater, in a home office"},
 {"who": "American man", "sex": "m", "look": "a 40-year-old American man from Ohio, light tanned skin, short brown hair, light stubble, red and black plaid work shirt, beside a delivery van"}]
def draw(i):
    f, last = FACES[i], ""
    for model in (api.SEEDREAM_FLASH, "bytedance-seed/seedream-5-0-lite"):
        for shape in ("9:16", "2:3"):
            body = {"model": model, "prompt": LOOK + "The person: " + f["look"] + ".", "aspect_ratio": shape, "n": 1, **({"resolution": "2K"} if model.endswith("-flash") else {})}
            req = urllib.request.Request("https://openrouter.ai/api/v1/images", data=json.dumps(body).encode(), headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json",
                                         "HTTP-Referer": "https://hehulab.org", "X-Title": "HehuLab Studio"})
            try:
                with urllib.request.urlopen(req, timeout=170) as r: out = json.loads(r.read())
                d = (out.get("data") or [{}])[0]
                raw = base64.b64decode(d["b64_json"]) if d.get("b64_json") else urllib.request.urlopen(d["url"], timeout=60).read()
                return i, raw, float((out.get("usage") or {}).get("cost") or 0) or (0.018 if model.endswith("-flash") else 0.035)
            except urllib.error.HTTPError as e:
                last = f"HTTP {e.code} {e.read().decode('utf-8', 'ignore')[:200]}"
                if e.code in (401, 402): return i, None, last
            except Exception as e: last = str(e)[:200]
    return i, None, last
name, made, usd = f"faces-{int(time.time())}", {}, 0.0
with concurrent.futures.ThreadPoolExecutor(3) as pool:
    for i, raw, x in pool.map(draw, range(len(FACES))):
        if raw is None: print(f"   ❌ {i + 1}. {FACES[i]['who']}: {x}"); continue
        usd += x; made[i] = raw; kind = api._mime(raw); ext = "png" if "png" in kind else "webp" if "webp" in kind else "jpg"
        key = f"{P}avatars/{name}/{i + 1}.{ext}"; FACES[i]["key"] = key
        api.s3.put_object(Bucket=B, Key=key, Body=raw, ContentType=kind)
        api.s3.put_object(Bucket=SITE, Key=f"listen/{name}/{i + 1}.{ext}", Body=raw, ContentType=kind)
        FACES[i]["file"] = f"{i + 1}.{ext}"; print(f"   ✅ {i + 1}. {FACES[i]['who']}")
if not made: raise SystemExit("❌ No face could be drawn. Send Claude the lines above.")
api.s3.put_object(Bucket=B, Key=f"{P}avatars/latest.json", Body=json.dumps({"set": name, "faces": FACES}).encode(), ContentType="application/json")
page = "".join(f'<figure><img src="{f["file"]}"><figcaption>{i + 1}. {html.escape(f["who"])}</figcaption></figure>' for i, f in enumerate(FACES) if f.get("file"))
api.s3.put_object(Bucket=SITE, Key=f"listen/{name}/index.html", ContentType="text/html; charset=utf-8", Body=f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>6 faces</title>
<style>body{{font:20px sans-serif;background:#0b1a33;color:#fff;max-width:1300px;margin:24px auto;padding:0 16px}}.g{{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}}figure{{margin:0}}img{{width:100%;border-radius:14px}}figcaption{{font-weight:bold;font-size:24px;padding:8px 2px}}</style>
<h1>6 people who do not exist</h1><p>Do they look real? Look at the eyes, the hands and the skin. Which number do you like for the Meksova test?</p><div class="g">{page}</div>""".encode())
print(f"\n💲 This cost ${usd:.2f}\n✅ Open this page and pick a number:\n   https://staging.hehulab.org/listen/{name}/index.html")
PY
  exit $?
fi

if [ "${1:-}" = "start" ] || [ "${1:-}" = "again" ]; then
  export AGAIN=""; N=${2:-}
  if [ "$1" = "again" ]; then AGAIN=${2:-}; N=0; [ -n "$AGAIN" ] || { echo "Which order? For example:  bash ~/avatar_test.sh again 1227-..."; exit 1; }; fi
  [ -n "$AGAIN" ] || [[ "$N" =~ ^[1-6]$ ]] || { echo "Which face? For example:  bash ~/avatar_test.sh start 1"; exit 1; }
  ON=$(aws ec2 describe-instances --filters "Name=instance-state-name,Values=pending,running" "Name=tag:Name,Values=hehu-studio-worker" --query 'length(Reservations[].Instances[])' --output text)
  [ "$ON" = "0" ] || { echo "🟡 STOP: the video machine is on now (it still has the program from before, or makes a film). Wait until it is off, about 5 minutes after your last film, and run this again. Nothing was started."; exit 1; }
  echo "1. Putting the avatar test on our server (3 files)..."
  for F in worker.py avatar_job.py avatar_run.py; do curl -fsSL $RAW/worker/$F -o $D/$F || { echo "   STOP: GitHub did not answer. Nothing was started."; exit 1; }; done
  grep -q 'def do_avatartest' $D/worker.py && grep -q 'def make' $D/avatar_job.py && grep -q 'def longer_than_the_film' $D/avatar_run.py || { echo "   STOP: GitHub gave an old file. Wait 5 minutes and run it again. Nothing was started."; exit 1; }
  for F in avatar_job.py avatar_run.py worker.py; do aws s3 cp $D/$F s3://$B/${P}worker/$F --only-show-errors || { echo "   STOP: a file could not be saved. Nothing was started."; exit 1; }; done; echo "   ✓ done"
  W=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
  echo "2. The order ($W)..."
  W=$W N=$N python3 - <<'PY' || exit 1
import boto3, json, os
from datetime import datetime, timezone
B, P, W, n = os.environ["B"], os.environ["P"], os.environ["W"], int(os.environ["N"])
s3 = boto3.client("s3")
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
def queue(job, note):
    put(f"{P}jobs/{W}/job.json", job)
    put(f"{P}jobs/{W}/status.json", {"id": W, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
    s3.put_object(Bucket=B, Key=f"{P}queue/{W}", Body=b"")
    print("   ✓ saved: " + note)
    raise SystemExit(0)
if os.environ.get("AGAIN"):
    old = os.environ["AGAIN"]; get = lambda n: json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{old}/{n}.json")["Body"].read())
    job, st = get("job"), get("status"); x = (st.get("report") or {}).get("programs") or {}
    bad, good = [k for k, v in x.items() if v.get("error")], {k: v for k, v in x.items() if not v.get("error")}
    if not bad or not good: raise SystemExit("   STOP: in this order there is nothing to repeat this way. Nothing was started.")
    key = next(k for k in st["outputs"] if k.rsplit("/", 1)[-1][:-4] in good)
    job.update(id=W, created=datetime.now(timezone.utc).isoformat(), programs=bad, ready=good, sound_from=key)
    queue(job, f"only {x[bad[0]]['name']} again, {job['face']}, the same voice")
f = json.loads(s3.get_object(Bucket=B, Key=f"{P}avatars/latest.json")["Body"].read())["faces"][n - 1]
if not f.get("key"): raise SystemExit(f"   STOP: face {n} was not drawn. Pick another number.")
voice, name = ("w2", "Rahwa") if f["sex"] == "w" else ("m1", "Liban")
s3.head_object(Bucket=B, Key=f"training/v2/cards2/cards/jb_lively_{voice}.pt")
job = {"id": W, "kind": "avatartest", "owner": "admin", "email": "", "style": "ad", "title": "🧑‍💼 Avatar test: two programs", "created": datetime.now(timezone.utc).isoformat(),
       "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}, "voice": voice, "voice_name": name, "lang": "ti", "photo": f["key"], "face": f["who"],
       "text": "ሰላም! ንስኹም ትዝውሩ፡ መክሶቫ ድማ ሕሳብኩም ይሕዝ። ማይልታትኩም ይቖጽር፡ ቅብሊታትኩም የንብብ፡ ግብርኹም ድማ ይግምት። ንሰላሳ መዓልቲ ብነጻ ፈትንዎ።",
       "prompt": f"Photorealistic vertical video of {f['look']}. {'She' if f['sex'] == 'w' else 'He'} is speaking directly to the camera in a friendly, confident way, like a presenter in an ad, with natural lip movements, small nods, "
                 "blinking eyes and relaxed hand gestures. The camera does not move. The face, the clothes and the background stay the same."}
queue(job, f"{f['who']}, voice {name}")
PY
  aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out --payload '{"hehu_wake": {"why": "script"}}' $D/wake.json >/dev/null && echo "   ✓ the GPU machine: $(cat $D/wake.json)"
  echo "3. Live progress, about $([ -n "$AGAIN" ] && echo 25 || echo 45) minutes. If this window closes, nothing is lost:  bash ~/avatar_test.sh page $W"
fi
[ "${1:-}" = "page" ] && W=${2:-}
[ -n "$W" ] || { echo "Use:  bash ~/avatar_test.sh faces   |   bash ~/avatar_test.sh start 1   |   bash ~/avatar_test.sh page <order>"; exit 1; }
LAST=""; LINE=""
for i in $(seq 1 330); do
  LINE=$(aws s3 cp s3://$B/${P}jobs/$W/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('message',''))" 2>/dev/null)
  [ -n "$LINE" ] && [ "$LINE" != "$LAST" ] && echo "   $(TZ=America/New_York date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  sleep ${NAP:-20}
done
W=$W python3 - <<'PY'
import boto3, html, json, os, re
B, P, SITE, W = (os.environ[k] for k in ("B", "P", "SITE", "W"))
s3 = boto3.client("s3")
get = lambda n: json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{W}/{n}.json")["Body"].read())
st, job = get("status"), get("job")
rep = st.get("report") or {}
hide = lambda t: re.sub(r"(sk-|hf_|AKIA)\S+", "(key hidden)", str(t))
print("\n━━━ Lines for Claude (only copy them) ━━━")
print(st.get("status"), rep.get("seconds"), "s", hide(st.get("owner_error") or "")[-300:])
for k, x in (rep.get("programs") or {}).items():
    print(k, json.dumps({a: b for a, b in x.items() if a not in ("name", "error")}), hide(x.get("error") or "")[-700:])
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
if st.get("status") != "done": raise SystemExit("   Not ready. Send Claude the lines above.")
box = ""
for key in st.get("outputs") or []:
    f = key.rsplit("/", 1)[-1]; x = rep["programs"][f[:-4]]
    s3.copy_object(CopySource={"Bucket": B, "Key": key}, Bucket=SITE, Key=f"listen/{W}/{f}", ContentType="video/mp4", MetadataDirective="REPLACE")
    usd = (x.get("drawing_s") or 0) / 3600 * 2.24
    box += f'<figure><h2>{"A" if f.startswith("echo") else "B"} · {html.escape(x["name"])}</h2><video controls playsinline src="{f}"></video><p>Drawing time {(x.get("drawing_s") or 0) / 60:.1f} minutes · about ${usd:.2f} for these {rep["seconds"]} seconds</p></figure>'
s3.put_object(Bucket=SITE, Key=f"listen/{W}/index.html", ContentType="text/html; charset=utf-8", CacheControl="no-cache", Body=f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>Which avatar?</title>
<style>body{{font:20px sans-serif;background:#0b1a33;color:#fff;max-width:1100px;margin:24px auto;padding:0 16px}}.g{{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:22px}}figure{{margin:0}}video{{width:100%;border-radius:14px;background:#000}}</style>
<h1>Which avatar is better, A or B?</h1><p>AI presenter: this person does not exist. Look at: the lips with the Tigrinya words · the eyes · the hands · does it feel like a real person?</p><div class="g">{box}</div><p>The words: {html.escape(job["text"])}</p>""".encode())
print(f"\n🎬 Open this page and compare:\n   https://staging.hehulab.org/listen/{W}/index.html")
PY
