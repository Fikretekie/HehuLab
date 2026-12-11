#!/bin/bash
# 📐 HehuLab — line up the news reader's texts with her audio, sentence by sentence (Studio only, never for kids).
# Run: bash ~/news_reader_align.sh
# 1. reads the texts (news_reader/text/ and text/: Word .docx split by "=====" / Word lines, or .txt per audio)
# 2. pairs them with the audio we agreed on (below), 3. the GPU lines up every sentence with our listening AI and
# keeps only clips it hears clearly, 4. prints the result and 20 random clips (text + link) for you to check by ear.
set -e
B=hehulab-voices-data
P=studio/
JID=$(date -u +%m%d-%H%M%S)-$(head -c3 /dev/urandom | od -An -tx1 | tr -d ' \n')
echo "📐 Lining up the news reader's texts with her audio (order $JID)"
for m in docx:python-docx pypdf:pypdf; do
  python3 -c "import ${m%%:*}" 2>/dev/null || pip3 install --quiet "${m##*:}" 2>/dev/null || true
done
echo "1. Reading the texts and the agreed pairs..."
JID=$JID python3 - <<'PY'
import boto3, io, json, os, re
import docx
from datetime import datetime, timezone
B, P, JID = "hehulab-voices-data", "studio/", os.environ["JID"]
s3 = boto3.client("s3")

def read_text(key):
    body = s3.get_object(Bucket=B, Key=key)["Body"].read()
    if key.lower().endswith(".docx"):
        out = []
        for p in docx.Document(io.BytesIO(body)).paragraphs:
            if "w:pBdr" in p._p.xml or 'w:type="page"' in p._p.xml:
                out.append("=====")
            out.append(p.text)
        return "\n".join(out)
    return body.decode("utf-8", errors="replace")

# all texts: newest copy of each file name
newest = {}
for pre in ("news_reader/", "text/"):
    for o in s3.list_objects_v2(Bucket=B, Prefix=pre).get("Contents", []):
        if o["Key"].lower().endswith((".docx", ".txt")):
            n = os.path.basename(o["Key"])
            if n not in newest or o["LastModified"] > newest[n]["LastModified"]:
                newest[n] = o
articles, files = [], {}
for n, o in newest.items():
    t = read_text(o["Key"])
    files[n] = t
    for part in re.split(r"^\s*(?:={3,}|-{5,}|\*{3,}|_{5,})\s*$", t, flags=re.M):
        if len(part.split()) >= 40:
            articles.append(part.strip())

def article(start):
    hit = [a for a in articles if start in a[:400]]
    return hit[0] if hit else None

audio = {o["Key"]: o for o in s3.list_objects_v2(Bucket=B, Prefix="news_reader/").get("Contents", [])}
def a(name):
    k = "news_reader/" + name
    return k if k in audio else None

# the pairs we agreed on (Dec 10): ✅ confirmed + 🟡 most likely (the listening AI drops clips that do not match)
PAIRS = [
    ("strategy_front", ["WhatsApp Audio 2026-12-10 at 10.36.52 AM (1).mpeg"], "እቲ ብዉሕድ ዓቕሚ"),
    ("war_us_iran", ["25 ውግእ ስዑዲ ዓረብ ኢራንን.mp3"], "ውግእ ሕቡራት መንግስትታት ኣመሪካን ኢራን"),
    ("power_projection", ["24 ኤርትራ ቃልሲ ናይ ስትራተጂካዊ ሓይሊ abrham 9.mp3"], "ብ' ኢንጂነር ጀናይ"),
    ("people_front", ["9.1  hzbi eritrea hzbawi gnbarn metkelatun.mp3", "9.2  hzbi eritrea hzbawi gnbarn metkelatun.mp3"],
     "ህዝቢ ኤርትራ፡ ህዝባዊ ግንባርን መትከላቱን"),
    ("bahri_negash", ["13 bahri negash.mp3"], "FILE:13 bahri negash.txt"),
    ("honor_free_eritrea", ["WhatsApp Audio 2026-12-10 at 10.36.52 AM.mpeg"], "ክብርታት ናጻ ኤርትራ"),
    ("innovation_culture", ["WhatsApp Audio 2026-12-10 at 10.36.52 AM (2).mpeg"], "ባህሊ መሃዝነት"),
]
pairs = []
for name, auds, start in PAIRS:
    keys = [a(x) for x in auds]
    text = files.get(start[5:]) if start.startswith("FILE:") else article(start)
    if not all(keys) or not text:
        print(f"   ⏭️  {name}: {'audio' if not all(keys) else 'text'} not found yet — skipped")
        continue
    pairs.append({"name": name, "audio": keys, "text": text})
    print(f"   ✓ {name}: {len(text.split())} words · {len(keys)} audio file(s)")
used = {k for p in pairs for k in p["audio"]}
seen_size = set()
untexted = []
for k, o in sorted(audio.items(), key=lambda x: (x[0].count("("), x[0])):  # copies ("… (1).mp3", same size) once
    if k.lower().endswith((".mp3", ".mpeg", ".m4a", ".wav")) and "intro" not in k.lower() and o["Size"] not in seen_size:
        seen_size.add(o["Size"])
        if k not in used:
            untexted.append(k)
print(f"   🎧 {len(untexted)} audio file(s) without a text: the listening AI will write them (only what it is very sure of)")
job = {"id": JID, "kind": "align", "pairs": pairs, "untexted": untexted, "min_sure": 0.90, "out": "training/v2/news_reader/", "only": "studio",
       "title": "📐 Line up the news reader", "owner": "admin", "email": "", "style": "voice",
       "created": datetime.now(timezone.utc).isoformat(), "quote": {"price_usd": 0, "cost_usd": 0, "seconds": 0}}
put = lambda k, o: s3.put_object(Bucket=B, Key=k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
put(f"{P}jobs/{JID}/job.json", job)
put(f"{P}jobs/{JID}/status.json", {"id": JID, "status": "queued", "progress": 0, "message": "Waiting for the studio machine"})
s3.put_object(Bucket=B, Key=f"{P}queue/{JID}", Body=b"")
PY
echo "2. Starting the GPU machine (if it is off)..."
aws lambda invoke --function-name hehulab-studio-api --cli-binary-format raw-in-base64-out \
  --payload '{"hehu_watch": true}' /tmp/watch.json >/dev/null && echo "   ✓ asked"
echo "3. Live progress (every 30 seconds — leave this window open):"
LAST=""
for i in $(seq 1 120); do
  ST=$(aws s3 cp s3://$B/${P}jobs/$JID/status.json - 2>/dev/null || echo '{}')
  LINE=$(echo "$ST" | python3 -c "import json,sys; s=json.load(sys.stdin); print(s.get('status',''), '·', s.get('message',''))")
  [ "$LINE" != "$LAST" ] && echo "   $(date +%H:%M) $LINE" && LAST=$LINE
  case "$LINE" in done*|failed*) break;; esac
  sleep 30
done
[[ "$LINE" == done* ]] || { echo "   The GPU log: aws s3 cp s3://$B/${P}worker/log.txt - | tail -30"; exit 0; }
echo
echo "4. Result per reading (sentences · kept · how clearly the listening AI heard them):"
echo "$ST" | python3 -c "
import json,sys
for l in json.load(sys.stdin).get('report', []):
    p = l.split(' ')
    if p[0] == 'PAIR': print(f'   ✓ {p[1]:<20} {p[2]:>4} sentences · {p[3]:>4} kept · {p[4]}% clear')
    elif p[0] == 'AITEXT': print(f'   🎧 {p[1]:<26} {p[2]:>4} pieces · {p[3]:>4} kept (AI text, very sure)')
    elif p[0] == 'MANIFEST': print(f'   📦 {p[2]} clips · {p[3]} minutes ready for training')
"
echo
echo "5. Listen to 20 random clips (AI-text pieces show 🤖) — does the voice say exactly the text? (links work about 1 hour)"
aws s3 cp s3://$B/training/v2/news_reader/manifest.jsonl /tmp/manifest.jsonl --only-show-errors
python3 - <<'PY'
import json, random, subprocess
rows = [json.loads(l) for l in open("/tmp/manifest.jsonl") if l.strip()]
random.seed()
for i, r in enumerate(random.sample(rows, min(20, len(rows))), 1):
    url = subprocess.run(["aws", "s3", "presign", f"s3://hehulab-voices-data/{r['audio']}", "--expires-in", "3600"],
                         capture_output=True, text=True).stdout.strip()
    print(f"  {i:>2}. {'🤖 ' if r.get('ai_text') else ''}({r['score']}%) {r['text'][:90]}\n      {url}")
PY
echo
echo "✅ Done. Tell Claude how many of the 20 were right."
