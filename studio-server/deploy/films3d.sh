#!/bin/bash
# 🛠️ Jan 1 (Fik: "where are the 3D that you made, can I add them to the 3D example?"). Draws nothing new: only the 3D films that are finished already, from his own films and tests.
#   bash ~/films3d.sh                 -> a page with all of them, each with a number (changes nothing for visitors)
#   bash ~/films3d.sh card 2          -> number 2 plays on the "3D films" card      ·   card 2 5 1 -> these behind each other, in this order (at most 6)
#   bash ~/films3d.sh undo            -> the 3D example from before comes back
export AWS_DEFAULT_REGION=us-east-1 B=${B:-hehulab-voices-data} P=${P:-studio/} SITE=${SITE:-hehulab-kids-staging-807954077262} IFF=${IFF:-/tmp/hehu_iff}
if [ "$1" = "card" ]; then python3 -c "import sys; sys.path.insert(0,'$IFF'); import imageio_ffmpeg" 2>/dev/null || { echo "📦 Getting the joining program (1 minute)..."; python3 -m pip install -q --target "$IFF" imageio-ffmpeg >/dev/null 2>&1; }; fi
python3 - "$@" <<'PY'
import boto3, hashlib, html, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
B, P, SITE, a = os.environ["B"], os.environ["P"], os.environ["SITE"], sys.argv[1:]
s3, LANGS, LIST = boto3.client("s3"), ("en", "ti", "so", "sw", "am"), "samples_old/3d-list.json"
def get(k):
    try: return json.loads(s3.get_object(Bucket=B, Key=P + k)["Body"].read())
    except Exception: return None
def put(k, o): s3.put_object(Bucket=B, Key=P + k, Body=json.dumps(o, ensure_ascii=False).encode(), ContentType="application/json")
def keys(p, **k): return [x for pg in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix=P + p, **k) for x in (pg.get("CommonPrefixes" if k else "Contents") or [])]
def copy(x, y): s3.copy({"Bucket": B, "Key": P + x}, B, P + y)
def stop(t): raise SystemExit("❌ " + t + "\n   Nothing was changed.")
now = lambda: [o["Key"][len(P) + 8:] for o in keys("samples/3d.")]
if a[:1] == ["undo"]:
    old = get("samples_old/3d-before.json")
    if old is None: stop("There is nothing to undo.")
    for f in now(): s3.delete_object(Bucket=B, Key=f"{P}samples/{f}")
    for f in old: copy(f"samples_old/before/{f}", f"samples/{f}")
    s3.delete_object(Bucket=B, Key=f"{P}samples_old/3d-before.json")
    raise SystemExit("↩ The 3D example from before is back.")
if a[:1] == ["card"]:
    films = get(LIST) or []
    if not films: stop("Run it first without a number:  bash ~/films3d.sh")
    if not 1 <= len(a) - 1 <= 6 or not all(x.isdigit() and 1 <= int(x) <= len(films) for x in a[1:]): stop(f"Give 1 to 6 numbers from the page (1 to {len(films)}), for example:  bash ~/films3d.sh card 2 5 1")
    sys.path.insert(0, os.environ["IFF"])
    try: import imageio_ffmpeg; ff = imageio_ffmpeg.get_ffmpeg_exe()
    except Exception: stop("The joining program could not be installed. Send this to Claude.")
    pick = [films[int(x) - 1] for x in a[1:]]
    with tempfile.TemporaryDirectory() as d:
        ins, vf = [], []
        for i, f in enumerate(pick):
            s3.download_file(B, P + f["key"], f"{d}/{i}.mp4"); ins += ["-i", f"{d}/{i}.mp4"]
        s3.download_file(B, P + "worker/scene3d_mark.png", f"{d}/mark.png"); ins += ["-i", f"{d}/mark.png"]
        n, need = len(pick), [i for i, f in enumerate(pick) if not f["marked"]]
        if need: vf.append(f"[{n}:v]split={len(need)}" + "".join(f"[m{i}]" for i in need))
        for i in range(n):  # (every film says "Reconstruction · made with AI"; the tests have the words already)
            vf.append(f"[{i}:v]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,fps=24,setsar=1[s{i}]" + (f";[s{i}][m{i}]overlay=0:0:format=auto[v{i}]" if i in need else f";[s{i}]null[v{i}]"))
        vf.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,format=yuv420p[v]")
        print(f"🎬 Joining {n} film{'s' if n > 1 else ''} (about 1 to 3 minutes)...", flush=True)
        r = subprocess.run([ff, "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(vf), "-map", "[v]", "-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-movflags", "+faststart", f"{d}/out.mp4"], capture_output=True, text=True)
        if r.returncode or not os.path.getsize(f"{d}/out.mp4"): stop("The films could not be joined: " + r.stderr[-400:])
        have = now()
        if get("samples_old/3d-before.json") is None:  # (the very first example is the one that undo brings back)
            for f in have: copy(f"samples/{f}", f"samples_old/before/{f}")
            put("samples_old/3d-before.json", have)
        s3.upload_file(f"{d}/out.mp4", B, f"{P}samples/3d.en.mp4", ExtraArgs={"ContentType": "video/mp4"})
        put("samples/3d.en.json", {"job": None, "title": "3D films", "lang": "en"})
        for f in have:
            if f not in ("3d.en.mp4", "3d.en.json"): s3.delete_object(Bucket=B, Key=f"{P}samples/{f}")  # (one example for every language)
        raise SystemExit(f"🎉 DONE. The 3D films card plays: {' → '.join(f['name'] for f in pick)}\n   Look at it: https://staging.hehulab.org/studio/   (Ctrl + Shift + R)")
if a: stop("Use:  bash ~/films3d.sh   |   bash ~/films3d.sh card 2 5 1   |   bash ~/films3d.sh undo")
print("🔎 Looking for the 3D films in your orders (about 1 minute)...", flush=True)
kept = {o["Key"][len(P) + 8:]: o for o in keys("shots3d/") if o["Key"].endswith(".mp4") and o["Size"] > 20000}
def base(s):  # (the same names as shot_file in worker.py, without the version)
    i = s.get("id")
    if i in ("map", "model"): return f"{i}-" + hashlib.sha256(json.dumps(s, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16]
    k = ("id", "place", "kind", "act", "cam", "force", "light") if i in ("cars", "plane", "ship", "train", "village", "heli", "tank", "march") else ("id", "act", "cam", "force", "light") if i in ("battle", "bridge") else ("id", "size", "flag", "light", "force", "cam")
    return "-".join(str(s[x]) for x in k if s.get(x))
WORDS = {"convoy": "Military column", "cars": "Cars", "plane": "Plane", "ship": "Ship", "battle": "Battle", "bridge": "Bridge", "map": "3D map", "model": "City model", "border": "Border gate", "heli": "Helicopter", "march": "Soldiers"}
def name(s):
    i = s.get("id") or "convoy"
    more = [p.get("name") for p in s.get("places") or []][:3] if i == "map" else [s.get("name")] if i == "model" else [s.get(x) for x in ("size", "place", "kind", "act", "cam", "light")]
    return (WORDS.get(i) or str(i).capitalize()) + "".join(f" · {x}" for x in more if x)
ids = sorted({x["Prefix"].rstrip("/").rsplit("/", 1)[-1] for x in keys("jobs/", Delimiter="/")})
def look(j):
    job = get(f"jobs/{j}/job.json") or {}
    if not (job.get("owner") == "admin" or (job.get("quote") or {}).get("owner_video")): return []  # (never the film of a customer)
    if job.get("kind") == "scene3d":
        st = get(f"jobs/{j}/status.json") or {}
        return [{"key": k[len(P):], "name": name(job.get("shot") or {}) + " (test)", "marked": True, "from": j} for k in (st.get("outputs") or [])[:1] if st.get("status") == "done" and k.endswith(".mp4")]
    out = []
    for sc in job.get("scenes") or []:
        s = (sc.get("footage") or {}).get("shot") if isinstance(sc.get("footage"), dict) else None
        if s:
            f = sorted(k for k in kept if re.fullmatch(re.escape(base(s)) + r"-v\d+\.mp4", k))
            out += [{"key": "shots3d/" + f[-1], "name": name(s), "marked": False, "from": job.get("title") or j}] if f else []
    return out
with ThreadPoolExecutor(16) as ex: found = [x for l in ex.map(look, ids) for x in l]
films = list({x["key"]: x for x in reversed(found)}.values())[::-1]
if not films: stop("No finished 3D film was found in your orders.")
put(LIST, films)
def show(x):
    i, f = x
    s3.copy({"Bucket": B, "Key": P + f["key"]}, SITE, f"listen/3d-films/{i}.mp4", ExtraArgs={"ContentType": "video/mp4", "MetadataDirective": "REPLACE", "CacheControl": "no-cache"})
with ThreadPoolExecutor(8) as ex: list(ex.map(show, enumerate(films, 1)))
cards = "".join(f'<div><h2>{i}. {html.escape(f["name"])}</h2><video controls muted loop playsinline preload="metadata" src="{i}.mp4"></video><p>{html.escape(str(f["from"]))}</p></div>' for i, f in enumerate(films, 1))
s3.put_object(Bucket=SITE, Key="listen/3d-films/index.html", ContentType="text/html; charset=utf-8", CacheControl="no-cache", Body=f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>My 3D films</title>
<style>body{{font:18px sans-serif;background:#0b1322;color:#fff;max-width:1500px;margin:24px auto;padding:0 16px}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,420px),1fr));gap:20px}}video{{width:100%;border-radius:12px;background:#000}}h2{{font-size:20px;margin:0 0 8px}}p{{color:#9fb3cc;margin:6px 0}}</style>
<h1>My {len(films)} 3D films</h1><p>Choose the numbers for the "3D films" card.</p><main>{cards}</main>""".encode())
print("━━━ Your 3D films ━━━")
for i, f in enumerate(films, 1): print(f"   {i}. {f['name']}   ({f['from']})")
other = len(kept) - sum(f["key"].startswith("shots3d/") for f in films)
if other > 0: print(f"   + {other} more that do not belong to an order of yours that is still there: not shown")
print("\n🎬 Watch them here:\n   https://staging.hehulab.org/listen/3d-films/index.html\n   Then:  bash ~/films3d.sh card 2 5 1   (your own numbers, in your order)")
PY
