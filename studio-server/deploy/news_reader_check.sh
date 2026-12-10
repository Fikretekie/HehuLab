#!/bin/bash
# 🎙️ How many hours of the news reader's voice do we have? Reads s3://hehulab-voices-data/training/news_reader/
# (one file at a time, deleted again right away) and prints each file's length and the total. Nothing is changed.
# Run: bash ~/news_reader_check.sh                (looks in news_reader/ and training/news_reader/)
set -e
echo "🎙️ News reader recordings"
echo "1. Getting the length reader (mutagen)..."
python3 -c "import mutagen" 2>/dev/null || pip3 install --quiet mutagen 2>/dev/null || pip3 install --quiet --user mutagen 2>/dev/null || true
python3 -c "import mutagen" 2>/dev/null || { echo "   STOP: could not install mutagen. Send Claude a screenshot."; exit 1; }
echo "   ✓ ready"
echo "2. Measuring every file (it downloads each one for a moment)..."
python3 - <<'PY'
import boto3, os, tempfile
from mutagen import File
s3 = boto3.client("s3")
B = "hehulab-voices-data"
for PRE in ("news_reader/", "training/news_reader/"):
    objs = [o for p in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=PRE) for o in p.get("Contents", []) if not o["Key"].endswith("/")]
    if objs:
        break
print(f"   folder: s3://{B}/{PRE}")
audio = [o for o in objs if o["Key"].lower().endswith((".mp3", ".mp4", ".m4a", ".wav"))]
texts = {os.path.splitext(os.path.basename(o["Key"]))[0] for o in objs if o["Key"].lower().endswith((".txt", ".docx"))}
total, gb, bad, with_text = 0.0, 0, [], 0
for i, o in enumerate(sorted(audio, key=lambda x: x["Key"]), 1):
    name = o["Key"][len(PRE):]
    fd, tmp = tempfile.mkstemp(suffix=os.path.splitext(name)[1])
    os.close(fd)
    try:
        s3.download_file(B, o["Key"], tmp)
        f = File(tmp)
        sec = float(f.info.length) if f and f.info else 0
    except Exception as e:
        sec = 0
    finally:
        os.remove(tmp)
    if not sec:
        bad.append(name)
    total += sec
    gb += o["Size"]
    has = os.path.splitext(os.path.basename(name))[0] in texts
    with_text += has
    print(f"   {i:>3}. {name[:50]:<50} {int(sec // 60):>3} min {int(sec % 60):02d} s  {'📝' if has else '  '}")
print()
print(f"✅ {len(audio)} audio files · {total / 3600:.1f} hours · {gb / 1e9:.2f} GB")
print(f"   📝 {with_text} have a matching script · {len(texts)} script files in total")
if bad:
    print(f"   ⚠️ {len(bad)} file(s) could not be read: {', '.join(bad[:5])}")
PY
echo "✅ Check done — nothing was changed."
