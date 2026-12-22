#!/bin/bash
# 🎙️ HehuLab — step 1 of "the journalist as our lead voice" (Fik, Dec 21). READ ONLY: changes nothing, costs nothing.
# Lists the journalist's (news reader's) recordings in news_reader/: how many, how long, which have text,
# and which AI voice cards exist today. Run:  bash ~/journalist_check.sh
B=hehulab-voices-data
echo "🔎 Looking at the journalist's recordings…"
python3 -m pip install --user -q mutagen >/dev/null 2>&1 || pip3 install --user -q mutagen >/dev/null 2>&1 || true
python3 - <<'PY'
import boto3, io, os
try:
    from mutagen import File as MF  # exact length when it can be installed
except Exception:
    MF = None  # no problem: the length is guessed from the file size
B = "hehulab-voices-data"
s3 = boto3.client("s3")
AUD = (".mp3", ".mpeg", ".m4a", ".wav", ".ogg", ".aac", ".flac")
files, texts, seen = [], set(), set()
pg = s3.get_paginator("list_objects_v2")
for page in pg.paginate(Bucket=B, Prefix="news_reader/"):
    for o in page.get("Contents", []):
        k = o["Key"]; low = k.lower()
        if low.endswith((".txt", ".srt", ".json")):
            texts.add(os.path.splitext(k)[0])
        elif low.endswith(AUD):
            files.append((k, o["Size"]))
print(f"\n📁 news_reader/: {len(files)} audio files, {len(texts)} text files")
total, dup = 0.0, 0
rows = []
for k, size in sorted(files):
    if size in seen:
        dup += 1; continue
    seen.add(size)
    sec = 0.0
    low = k.lower()
    guess = size / (88200 if low.endswith(".wav") else 16000)  # wav ≈ 88 KB/s, mp3/m4a ≈ 16 KB/s
    try:
        if MF is None:
            raise RuntimeError("no mutagen")
        head = s3.get_object(Bucket=B, Key=k, Range="bytes=0-2000000")["Body"].read()
        m = MF(io.BytesIO(head))
        sec = float(m.info.length) if m and m.info else 0.0
        if size > 2000000 and sec:  # only the first 2 MB was read: scale up
            sec = sec * size / 2000000 if k.lower().endswith((".wav", ".flac")) else sec
    except Exception:
        sec = guess
    if not sec or sec < guess * 0.3:  # a part-read file can look too short: use the size guess
        sec = guess
    total += sec
    has = "✅ text" if os.path.splitext(k)[0] in texts else "— no text"
    rows.append((k.replace("news_reader/", ""), sec, has))
for name, sec, has in rows[:60]:
    print(f"   {sec/60:5.1f} min  {has:9}  {name[:70]}")
if len(rows) > 60:
    print(f"   … and {len(rows) - 60} more")
print(f"\n⏱️  Total (copies left out: {dup}): about {total/60:.0f} minutes of her voice")
print(f"   with text: {sum(1 for r in rows if r[2].startswith('✅'))} files · without text: {sum(1 for r in rows if not r[2].startswith('✅'))} files")
print("\n🎛️ AI voice cards that exist today:")
for o in s3.list_objects_v2(Bucket=B, Prefix="training/v2/cards2/cards/").get("Contents", []):
    print("   ", o["Key"].rsplit("/", 1)[-1].replace(".pt", ""))
print("\n✅ Done. Send Claude a screenshot of everything above.")
PY
