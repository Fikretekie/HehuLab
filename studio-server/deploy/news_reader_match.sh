#!/bin/bash
# 🔗 Which text goes with which audio? Reads s3://hehulab-voices-data/news_reader/ (the MP3s) and news_reader/text/
# (Word .docx, .txt or .pdf; one article per file, or many in one file split by a line "====="), then pairs each
# article with an audio by: its title (Ge'ez or Latin words in the MP3 name), its number, and its length
# (words per minute must be normal). Prints a table for you to confirm and saves it as news_reader/match.json.
# Only match.json is written; the MP3s and texts are not changed. Run: bash ~/news_reader_match.sh
set -e
echo "🔗 Matching texts to audio"
echo "1. Getting the readers (mutagen, python-docx, pypdf)..."
for m in mutagen:mutagen docx:python-docx pypdf:pypdf; do
  python3 -c "import ${m%%:*}" 2>/dev/null || pip3 install --quiet "${m##*:}" 2>/dev/null || true
done
python3 -c "import mutagen, docx, pypdf" 2>/dev/null || { echo "   STOP: could not install the readers. Send Claude a screenshot."; exit 1; }
echo "   ✓ ready"
python3 - <<'PY'
import boto3, io, json, os, re, tempfile, difflib
from mutagen import File
import docx, pypdf
s3 = boto3.client("s3")
B, PRE = "hehulab-voices-data", "news_reader/"
objs = [o for p in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=PRE) for o in p.get("Contents", [])
        if not o["Key"].endswith("/")]

# --- audio: length of every MP3 (copies named "... (1).mp3" are skipped) ---
print("2. Measuring the audio...")
audio, sizes = [], set()
AUDIO = (".mp3", ".mp4", ".m4a", ".wav", ".mpeg", ".ogg", ".opus", ".aac", ".webm")
for o in sorted(objs, key=lambda x: (x["Key"].count("("), x["Key"])):
    k = o["Key"]
    if k.startswith(PRE + "text/") or not k.lower().endswith(AUDIO):
        continue
    name = k[len(PRE):]
    if o["Size"] in sizes:  # the same file uploaded twice (same size) — e.g. "... (1).mp3"
        continue
    sizes.add(o["Size"])
    fd, tmp = tempfile.mkstemp(suffix=os.path.splitext(name)[1]); os.close(fd)
    try:
        s3.download_file(B, k, tmp)
        f = File(tmp)
        sec = float(f.info.length) if f and f.info else 0
    except Exception:
        sec = 0
    finally:
        os.remove(tmp)
    if sec >= 30:
        audio.append({"key": k, "name": name, "sec": sec})
print(f"   ✓ {len(audio)} audio files (copies and very short files skipped)")

# --- texts: every article ---
print("3. Reading the texts...")
def read_text(key):
    body = s3.get_object(Bucket=B, Key=key)["Body"].read()
    low = key.lower()
    if low.endswith(".docx"):
        # Word turns "=====" + Enter into a border line (and deletes the "="): a paragraph with a border line,
        # or a page break, counts as "=====" too
        out = []
        for p in docx.Document(io.BytesIO(body)).paragraphs:
            xml = p._p.xml
            if "w:pBdr" in xml or 'w:type="page"' in xml:
                out.append("=====")
            out.append(p.text)
        return "\n".join(out)
    if low.endswith(".pdf"):
        return "\n".join((pg.extract_text() or "") for pg in pypdf.PdfReader(io.BytesIO(body)).pages)
    return body.decode("utf-8", errors="replace")
articles = []
# texts can be anywhere inside news_reader/ or in text/ at the top; the same file name twice -> the newest one
tobjs = objs + [o for p in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix="text/") for o in p.get("Contents", [])]
newest = {}
for o in tobjs:
    if o["Key"].lower().endswith((".docx", ".txt", ".pdf")) and not o["Key"].lower().endswith(AUDIO):
        n = os.path.basename(o["Key"])
        if n not in newest or o["LastModified"] > newest[n]["LastModified"]:
            newest[n] = o
for o in newest.values():
    print(f"   📄 {o['Key']} (uploaded {o['LastModified']:%H:%M} UTC)")
for o in newest.values():
    k = o["Key"]
    parts = re.split(r"^\s*(?:={3,}|-{5,}|\*{3,}|_{5,})\s*$", read_text(k), flags=re.M)
    for i, part in enumerate(p for p in parts if p.strip()):
        lines = [l.strip() for l in part.strip().splitlines() if l.strip()]
        words = len(" ".join(lines).split())
        if words < 40:
            continue
        articles.append({"file": os.path.basename(k), "part": i + 1, "title": lines[0][:80], "words": words,
                         "start": " ".join(lines)[:300]})
print(f"   ✓ {len(articles)} articles")

# --- matching ---
def geez(s):
    return re.sub(r"[^ሀ-፿ ]", " ", s)
def latin(s):
    return re.sub(r"[^a-z ]", " ", s.lower())
def nums(s):
    return set(re.findall(r"\d+", s))
def score(a, t):
    name = os.path.splitext(a["name"])[0]
    g1, g2 = geez(name).split(), geez(t["title"] + " " + t["start"]).split()
    title = sum(1 for w in g1 if len(w) > 2 and w in g2) / max(1, len([w for w in g1 if len(w) > 2])) if g1 else 0
    l1 = [w for w in latin(name).split() if len(w) > 3]
    lat = sum(1 for w in l1 if w in latin(t["file"] + " " + t["title"])) / max(1, len(l1)) if l1 else 0
    num = 1 if nums(name) & nums(t["file"]) else 0
    wpm = t["words"] / (a["sec"] / 60)
    pace = max(0.0, 1 - abs(wpm - 95) / 60)  # Tigrinya news reading ≈ 80–110 words a minute
    return 3 * title + 2 * lat + 1.5 * num + pace, wpm
pairs = sorted(((score(a, t)[0], ai, ti) for ai, a in enumerate(audio) for ti, t in enumerate(articles)), reverse=True)
used_a, used_t, match = set(), set(), []
for s, ai, ti in pairs:
    if ai in used_a or ti in used_t or s < 0.6:
        continue
    used_a.add(ai); used_t.add(ti)
    a, t = audio[ai], articles[ti]
    wpm = score(a, t)[1]
    sure = "✅ sure" if s >= 2.5 else "🟡 likely" if s >= 1.2 else "❓ check"
    match.append({"audio": a["key"], "text_file": t["file"], "part": t["part"], "title": t["title"], "words": t["words"],
                  "minutes": round(a["sec"] / 60, 1), "wpm": round(wpm), "sure": sure})
print("\n━━━ 4. Suggested pairs (audio → text) ━━━")
for i, m in enumerate(sorted(match, key=lambda x: x["audio"]), 1):
    print(f"  {i:>2}. {os.path.basename(m['audio'])[:42]:<42} {m['minutes']:>5} min  →  {m['title'][:38]:<38}"
          f" ({m['text_file'][:22]} #{m['part']}) {m['words']} w · {m['wpm']} w/min · {m['sure']}")
left_a = [a["name"] for i, a in enumerate(audio) if i not in used_a]
left_t = [f"{t['title'][:40]} ({t['file']} #{t['part']})" for i, t in enumerate(articles) if i not in used_t]
if left_a:
    print("\n  🎧 Audio without a text: " + " · ".join(left_a))
if left_t:
    print("  📄 Texts without an audio: " + " · ".join(left_t))
s3.put_object(Bucket=B, Key=PRE + "match.json", Body=json.dumps(match, ensure_ascii=False, indent=1).encode(),
              ContentType="application/json")
print("\n✅ Saved as news_reader/match.json. Tell Claude which numbers are wrong (if any).")
PY
