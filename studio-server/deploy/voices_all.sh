#!/bin/bash
# 🎙️ HehuLab — all 10 new voices in every style (story, news, ad) and every language (Dec 27, Fik: "much better, add those girls"): 5 women with the rhythm he liked,
# the 2 new men (12 and 10) and Liban, Dawit, Omari without the journalist. These readings become the ▶ samples in the Studio. New voice ids: nothing in today's films changes.
#   bash ~/voices_all.sh                -> starts it
#   bash ~/voices_all.sh page <order>   -> the page again (starts nothing)
#   REDO="en_w1 am_w4" bash ~/voices_all.sh goon <order>   -> the same, and these readings are made new
#   bash ~/voices_all.sh hello          -> only new ▶ samples: "Welcome to HehuLab AI…" + what HehuLab is (the voices themselves stay as they are)
#   bash ~/voices_all.sh goon <order>   -> goes on after a stop: the finished readings of that order are kept, only the missing ones are made
set -o pipefail
export B=hehulab-voices-data P=studio/ SITE=${SITE:-hehulab-kids-staging-807954077262} AWS_REGION=us-east-1 AWS_DEFAULT_REGION=us-east-1
CODE=${CODE:-studio-v1}; W=${2:-}; export HAVE="" REDO="${REDO:-}"
if [ "${1:-}" = "goon" ]; then
  [ -n "$W" ] || { echo "Which order? For example: bash ~/voices_all.sh goon 1227-..."; exit 1; }
  HAVE="${P}jobs/$W/out/"
  echo "0. The finished readings of $W are kept: $(aws s3 ls s3://$B/$HAVE | wc -l)"
  [ -z "$REDO" ] || echo "   Made new: $REDO"
  echo "   Why it stopped (for Claude; empty = it did not stop):"
  aws s3 cp s3://$B/${P}jobs/$W/status.json - 2>/dev/null | python3 -c "
import json,re,sys
t=str(json.load(sys.stdin).get('owner_error') or '')
print('   '+re.sub(r'(sk-|hf_|AKIA)\S+','(key hidden)',t)[-700:].replace(chr(10),chr(10)+'   '))"
fi
export HELLO=""; [ "${1:-}" = "hello" ] && HELLO=1
if [ "${1:-start}" = "start" ] || [ "${1:-}" = "goon" ] || [ -n "$HELLO" ]; then
  echo "1. Putting the new voice maker on our server (only these two files)..."
  curl -fsSL "https://raw.githubusercontent.com/Fikretekie/HehuLab/$CODE/studio-server/worker/voice_job.py" -o /tmp/voice_job.py && grep -q 'def lost_words' /tmp/voice_job.py || { echo "   STOP: GitHub gave the old file. Wait 5 minutes and run it again. Nothing was started."; exit 1; }
  curl -fsSL "https://raw.githubusercontent.com/Fikretekie/HehuLab/$CODE/studio-server/worker/style_cards.py" -o /tmp/style_cards.py && grep -q 'samples_only' /tmp/style_cards.py || { echo "   STOP: GitHub gave the old file. Wait 5 minutes and run it again. Nothing was started."; exit 1; }
  aws s3 cp /tmp/voice_job.py s3://$B/${P}worker/voice_job.py --only-show-errors && aws s3 cp /tmp/style_cards.py s3://$B/${P}worker/style_cards.py --only-show-errors && echo "   ✓ done" || { echo "   STOP: the file could not be saved. Nothing was started."; exit 1; }
  W=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
  echo "2. The order for 5 women and 5 men ($W)..."
  W=$W python3 - <<'PY' || exit 1
import boto3, json, os
from datetime import datetime, timezone
B, P, W = (os.environ[k] for k in ("B", "P", "W"))
s3 = boto3.client("s3")
TI, ALL = "training/v4/1227-030505-021544/model", "training/v3/multi/model"
people = [{"id": i, "card": f"jb_story1_{c}"} for i, c in (("w1", "woman18_br"), ("w2", "woman17_br"), ("w3", "woman14_br"), ("w4", "woman20_ar"), ("w5", "woman11_br"),
          ("m1", "manp_own"), ("m2", "manq_own"), ("m3", "manr_own"), ("m4", "woman12_own"), ("m5", "woman10_own"))]
for k in [f"{b}/{f}" for b in (TI, ALL) for f in ("t3_hehu.pt", "tokenizer_hehu.json")] + [f"training/v2/cards2/cards/{o['card']}.pt" for o in people]:
    s3.head_object(Bucket=B, Key=k)
job = {"id": W, "kind": "stylecards", "owner": "admin", "email": "", "style": "voice", "title": "🎙️ All new voices, every style and language",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}, "people": people, "have": os.environ.get("HAVE") or "", "redo": os.environ.get("REDO", "").split(), "brain_path": TI, "brain_other": ALL,
       "lines": {"story": "ቅድሚ ብዙሕ ዓመታት፡ ኣብ ሓንቲ ንእሽቶ ዓዲ ኣብ ከበሳ ኤርትራ፡ ሓደ ለባም ሰብኣይ ይነብር ነበረ። ንሱ ንኹሉ ሰብ ብፍቕሪ ይሰምዖ ነበረ።",
                 "news": "ሎሚ ኣብ ኣስመራ ሓድሽ ቤት ትምህርቲ ተኸፊቱ። ብዙሓት ስድራቤታት ኣብቲ ስነ-ስርዓት ተሳቲፎም።",
                 "lively": "ሓድሽ ነገር መጺኡ! ሀሁላብ ስቱድዮ፡ ቪድዮኹም ብቋንቋኹም ብቐሊሉ ስርሑ!"},
       "langs": {"am": "እንኳን ወደ ሀሁላብ በደህና መጡ። ዛሬ አንድ ቆንጆ ታሪክ እንነግራችኋለን።", "sw": "Karibu HehuLab. Leo tunawaletea hadithi nzuri.",
                 "so": "Ku soo dhowow HehuLab. Maanta waxaan idiin sheegaynaa sheeko qurux badan.", "en": "Welcome to HehuLab. Today we tell you a beautiful story."}}
if os.environ.get("HELLO"):  # 👋 Dec 27 (Fik: "welcome to HehuLab AI… add what HehuLab is"). AI is written the way it is spoken (guessed for sw / so)
    hi = "እንቋዕ ናብ ሀሁላብ ኤይ ኣይ ብደሓን መጻእኩም። ሀሁላብ፡ ዜና፡ ዶክመንታሪ፡ ዛንታን ምልክታን ብቋንቋኹም ዝሰርሕ ናይ ቪድዮ ስቱድዮ እዩ።"
    job.update(samples_only=True, title="👋 New words for the voice samples", lines={"story": hi, "news": hi, "lively": hi}, langs={
        "am": "እንኳን ወደ ሀሁላብ ኤ አይ በደህና መጡ። ሀሁላብ ዜና፣ ዘጋቢ ፊልም፣ ታሪክ እና ማስታወቂያ በቋንቋዎ የሚሠራ የቪዲዮ ስቱዲዮ ነው።",
        "sw": "Karibu HehuLab Ei Ai. HehuLab ni studio ya video inayotengeneza habari, makala, hadithi na matangazo kwa lugha yako.",
        "so": "Ku soo dhowow HehuLab Ey Ay. HehuLab waa istuudiyo muuqaal oo luqaddaada ku sameeya warar, dokumenteri, sheekooyin iyo xayeysiisyo.",
        "en": "Welcome to HehuLab A I. HehuLab is a video studio that makes news, documentaries, stories and ads in your own language."})
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{W}/job.json", job)
put(f"{P}jobs/{W}/status.json", {"id": W, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{W}", Body=b"")
print("   ✓ saved")
PY
  aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out --payload '{"hehu_wake": {"why": "script"}}' /tmp/wake.json >/dev/null && echo "   ✓ the GPU machine: $(cat /tmp/wake.json)"
  echo "3. Live progress. If this window closes:  bash ~/voices_all.sh page $W"
fi
[ -n "$W" ] || { echo "Which order? For example: bash ~/voices_all.sh page 1227-..."; exit 1; }
LAST=""; LINE=""
for i in $(seq 1 240); do
  LINE=$(aws s3 cp s3://$B/${P}jobs/$W/status.json - 2>/dev/null | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('message',''))" 2>/dev/null)
  [ -n "$LINE" ] && [ "$LINE" != "$LAST" ] && echo "   $(TZ=America/New_York date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  sleep ${NAP:-20}
done
[[ "$LINE" == done* ]] || { echo "   Not ready. Send Claude the lines above."; exit 1; }
W=$W python3 - <<'PY'
import boto3, json, os
B, P, SITE, W = (os.environ[k] for k in ("B", "P", "SITE", "W"))
s3 = boto3.client("s3")
st = json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{W}/status.json")["Body"].read())
tries = (st.get("report") or {}).get("tries") or []
print("\n━━━ Lines for Claude (only copy them) ━━━")
WHO = {"w1": "👩 Luwam", "w2": "👩 Rahwa", "w3": "👩 Winta", "w4": "👩 Semhar", "w5": "👩 Senait", "m1": "👨 Liban", "m2": "👨 Dawit", "m3": "👨 Omari", "m4": "👨 Yonas", "m5": "👨 Robel"}
KINDS = {"story": "Tigrinya · story", "news": "Tigrinya · news", "lively": "Tigrinya · ad", "am": "Amharic", "sw": "Swahili", "so": "Somali", "en": "English"}
have, by = {k.rsplit("/", 1)[-1]: k for k in st.get("outputs") or []}, {x["name"]: x for x in tries}
rows, n = "", 0
for i, who in WHO.items():
    print(i + " " + " ".join(f"{k}{by[f'{k}_{i}']['clear_pct'] or ''}/{by[f'{k}_{i}']['sec'] or ' kept '}s" if f"{k}_{i}" in by else f"{k}-MISSING" for k in KINDS))
    inner = ""
    for k, label in KINDS.items():
        f = f"{k}_{i}.mp3"
        if f in have:
            s3.copy_object(CopySource={"Bucket": B, "Key": have[f]}, Bucket=SITE, Key=f"listen/{W}/{f}", ContentType="audio/mpeg", MetadataDirective="REPLACE")
            inner, n = inner + f'<p>{label}<audio controls preload="none" src="{f}"></audio></p>', n + 1
    rows += f'<div class="r"><b>{who}</b>{inner or "<p>Not made.</p>"}</div>'
if (st.get("report") or {}).get("langs_error"):
    print("STOPPED: " + st["report"]["langs_error"])
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>HehuLab: all new voices</title>
<style>body{{font:18px sans-serif;background:#0b1a33;color:#fff;max-width:760px;margin:24px auto;padding:0 16px}}.r{{background:#13284d;border-radius:14px;padding:16px;margin:14px 0}}audio{{width:100%;margin-top:6px}}b{{font-size:22px}}</style>
<h1>🎙️ All new voices</h1><p>Every voice in every style and language. These become the play buttons in the Studio.</p>{rows}"""
s3.put_object(Bucket=SITE, Key=f"listen/{W}/index.html", Body=page.encode(), ContentType="text/html; charset=utf-8", CacheControl="no-cache")
print(f"\n👂 {n} readings. Listen:\n   https://staging.hehulab.org/listen/{W}/index.html")
PY
