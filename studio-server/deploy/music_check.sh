#!/bin/bash
# 🎵 Music check (Dec 17): what is in each owner music folder, and which songs a video really used.
# Run:  bash ~/music_check.sh            (folders only)
#       bash ~/music_check.sh <order-id> (folders + that video's music)
# Reads only; changes nothing. Prints on screen.
B=hehulab-voices-data
P=studio
JOB="$1"
aws s3 cp "s3://$B/$P/music/index.json" /tmp/music_index.json --quiet 2>/dev/null || echo '{"tracks": []}' > /tmp/music_index.json
[ -n "$JOB" ] && aws s3 cp "s3://$B/$P/jobs/$JOB/job.json" /tmp/music_job.json --quiet 2>/dev/null
python3 - "$JOB" <<'PY'
import json, sys
idx = json.load(open("/tmp/music_index.json"))
tracks = idx.get("tracks", [])
folders = ["intro", "outro", "news_intro", "news_outro", "news", "ad", "docu", "kids",
           "movie_happy", "movie_calm", "movie_sad", "movie_action", "movie_suspense", "moments"]
names = {"intro": "🎬 Intro", "outro": "🏁 Outro", "news_intro": "📰 News intro", "news_outro": "📰 News outro",
         "news": "📰 News", "ad": "📣 Ads", "docu": "🎞️ Documentaries", "kids": "🧒 Kids cartoons",
         "movie_happy": "😊 Movie · happy", "movie_calm": "🌿 Movie · calm", "movie_sad": "😢 Movie · sad",
         "movie_action": "🏃 Movie · action", "movie_suspense": "🌑 Movie · suspense", "moments": "⚡ Special moments"}
print(f"━━━ 🎵 Your music folders ({len(tracks)} songs in all) ━━━")
for f in folders:
    inside = [t["title"] for t in tracks if f in (t.get("folders") or [])]
    mark = "✅" if len(inside) >= 2 else ("⚠️ only 1" if inside else "❌ EMPTY (borrows from another folder)")
    print(f"  {names[f]:<24} {len(inside):>2}  {mark}")
    for t in inside[:6]:
        print(f"      · {t}")
job = sys.argv[1] if len(sys.argv) > 1 else ""
if job:
    try:
        j = json.load(open("/tmp/music_job.json"))
    except Exception:
        print(f"\n⚠️ Could not read order {job}.")
        sys.exit()
    mu = j.get("music") or {}
    print(f"\n━━━ 🎞️ Music used by {job} ({j.get('style')}) ━━━")
    if not mu:
        print("  (no music)")
    else:
        t = lambda x: (x or {}).get("title", "—")
        print(f"  🎬 Opening : {t(mu.get('intro'))}")
        for s in mu.get("sections") or []:
            print(f"  🎵 Scenes {s['from'] + 1}–{s['to'] + 1} ({s.get('mood') or '-'}): {t(s)}")
        for m in mu.get("moments") or []:
            kind = f"🎵 {m.get('mood')} cue" if m.get("auto") else "⚡ moment"
            print(f"  {kind} · scene {m['at'] + 1}{'–' + str(m['to'] + 1) if m.get('to', m['at']) > m['at'] else ''}: {t(m)}")
        print(f"  🏁 Ending  : {t(mu.get('outro') or mu.get('intro'))}")
print("\n✅ Check done — nothing was changed.")
PY
