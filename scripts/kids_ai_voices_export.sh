#!/bin/bash
# 🧠 Kids website: Rodas's AI voice (made overnight on the GPU) for every line that has no real recording yet.
# Copies ONE pitch you picked (lower · same · higher) into a zip for this repo's public/voices/ai/:
#   public/voices/ai/ti.json   = { "Tigrinya text": "file.mp3" }      public/voices/ai/ti/<file>.mp3
# Like kids_voices_export.sh, that folder is not uploaded to GitHub (private test).
# Run in AWS CloudShell:  bash ~/kids_ai_voices_export.sh higher        (or lower / same)
# It only reads; it changes nothing. The zip goes to s3://hehulab-voices-data/exports/kids_ai_voices_<pitch>.zip
set -e
PITCH=${1:-same}
B=hehulab-voices-data
J=training/v2/rodas2_$PITCH
aws s3 ls s3://$B/$J/library.json >/dev/null || { echo "STOP: no Rodas library for '$PITCH' yet (is the overnight run done?)"; exit 1; }
rm -rf ~/kids_ai && mkdir -p ~/kids_ai/ai/ti
echo "1. Downloading Rodas ($PITCH)…"
aws s3 sync s3://$B/$J/library/ ~/kids_ai/lib/ --only-show-errors
aws s3 cp s3://$B/$J/library.json ~/kids_ai/library.json --only-show-errors
python3 - <<'PYEOF'
import json, os, shutil
home = os.path.expanduser("~/kids_ai")
lib = json.load(open(f"{home}/library.json"))
index, n = {}, 0
for x in lib:
    src = os.path.join(home, "lib", x["group"], x["id"] + ".mp3")
    if not os.path.exists(src):
        continue
    name = f"{x['group']}-{x['id']}.mp3"
    shutil.copy(src, f"{home}/ai/ti/{name}")
    index[x["ti"].strip()] = name
    n += 1
json.dump(index, open(f"{home}/ai/ti.json", "w"), ensure_ascii=False, indent=0)
print(f"   ✅ {n} audio files · {len(index)} different lines")
PYEOF
cd ~/kids_ai && rm -f ~/kids_ai_voices_$PITCH.zip && zip -qr ~/kids_ai_voices_$PITCH.zip ai
aws s3 cp ~/kids_ai_voices_$PITCH.zip s3://$B/exports/kids_ai_voices_$PITCH.zip --only-show-errors
echo "2. ✅ Saved: s3://$B/exports/kids_ai_voices_$PITCH.zip"
echo "   Put the 'ai' folder inside the repo's public/voices/ (next to ti.json), then npm run dev → Stories / Learn."
