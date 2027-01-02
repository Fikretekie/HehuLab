#!/bin/bash
# ⭐ Jan 1 (Fik: "please fix it through the bash"): the same as "⭐ Use as sample" on Owner → Orders. A finished Studio film becomes the example, so it can be made in other languages.
#   bash ~/examples_use.sh anim 1217-182953-e7e8a7          bash ~/examples_use.sh undo anim ti   (the example that was there before comes back)
#   bash ~/examples_use.sh movie 1221-045614-0c1318 ti      (the film was saved with the wrong language: this is the right one, also written in its order)
# Starts no film and costs nothing. What was there before is kept in studio/samples_old/.
export AWS_DEFAULT_REGION=us-east-1 B=${B:-hehulab-voices-data} P=${P:-studio/}
python3 - "$@" <<'PY'
import boto3, json, os, re, sys
from datetime import datetime, timezone
B, P, a = os.environ["B"], os.environ["P"], sys.argv[1:]
KINDS, LANGS = ("news", "movie", "anim", "docu", "series"), {"en": "English", "ti": "Tigrinya", "so": "Somali", "sw": "Swahili", "am": "Amharic"}
s3 = boto3.client("s3")
def get(k):
    try: return json.loads(s3.get_object(Bucket=B, Key=P + k)["Body"].read())
    except Exception: return None
def there(k):
    try: s3.head_object(Bucket=B, Key=P + k); return True
    except Exception: return False
def copy(x, y): s3.copy({"Bucket": B, "Key": P + x}, B, P + y)
def stop(t): raise SystemExit("❌ " + t + "\n   Nothing was changed.")
if a[:1] == ["undo"]:
    if len(a) != 3 or a[1] not in KINDS or a[2] not in LANGS: stop("Write it like this:  bash ~/examples_use.sh undo anim ti")
    f = f"{a[1]}.{a[2]}"
    if not (get(f"samples/{f}.json") or {}).get("job"): stop(f"{f} is not a Studio film, so there is nothing to undo.")
    if there(f"samples_old/{f}.mp4"):
        copy(f"samples_old/{f}.mp4", f"samples/{f}.mp4"); copy(f"samples_old/{f}.json", f"samples/{f}.json")
    else:
        for x in ("mp4", "json"): s3.delete_object(Bucket=B, Key=f"{P}samples/{f}.{x}")
    fix = get(f"samples_old/{f}.lang.json")
    if fix:
        job = get(f"jobs/{fix['job']}/job.json")
        if job: s3.put_object(Bucket=B, Key=f"{P}jobs/{fix['job']}/job.json", Body=json.dumps({**job, "lang": fix["lang"]}, ensure_ascii=False).encode(), ContentType="application/json")
        s3.delete_object(Bucket=B, Key=f"{P}samples_old/{f}.lang.json")
    raise SystemExit(f"↩ {f}: the example from before is back.")
if len(a) not in (2, 3) or (len(a) == 3 and a[2] not in LANGS) or a[0] not in KINDS or not re.fullmatch(r"\d{4}-\d{6}-[0-9a-f]{6}", a[1]): stop("Write it like this:  bash ~/examples_use.sh anim 1217-182953-e7e8a7")
kind, j = a[:2]
job, st = get(f"jobs/{j}/job.json"), get(f"jobs/{j}/status.json") or {}
if not job: stop(f"There is no order {j}.")
src = next((k for k in st.get("outputs") or [] if k.rsplit("/", 1)[-1].startswith("video")), None)
if st.get("status") != "done" or not src: stop(f"Order {j} has no finished video.")
if not there(f"jobs/{j}/segs/index.json"): stop("The scenes of this film were not kept, so it cannot be made in another language.")
lang = job.get("lang") if job.get("lang") in LANGS else "ti"
was, lang = lang, a[2] if len(a) == 3 else lang
text = " ".join(str(s.get("text") or "") for s in job.get("scenes") or [])
geez, letters = sum("\u1200" <= c <= "\u139f" for c in text), sum(c.isalpha() for c in text) or 1
print(f"🎬 {job.get('title') or '(no title)'} · {LANGS[lang]} · {len(job.get('scenes') or [])} scenes\n   first words: {text[:120]}")
if (geez / letters > .5) != (lang in ("ti", "am")): stop(f"This film is saved as {LANGS[lang]}, but its words are in other letters. Send this to Claude.")
print("   voice:", job.get("voice"))
f = f"{kind}.{lang}"
if was != lang:  # (without this our AI would think the words are English already)
    s3.put_object(Bucket=B, Key=f"{P}samples_old/{f}.lang.json", Body=json.dumps({"job": j, "lang": was}).encode(), ContentType="application/json")
    s3.put_object(Bucket=B, Key=f"{P}jobs/{j}/job.json", Body=json.dumps({**job, "lang": lang}, ensure_ascii=False).encode(), ContentType="application/json")
    print(f"   🔤 the order said {LANGS[was]}, now it says {LANGS[lang]}")
old = get(f"samples/{f}.json") or {}
if there(f"samples/{f}.mp4") and not old.get("job"):  # (only an uploaded file is kept: a Studio film is never lost)
    copy(f"samples/{f}.mp4", f"samples_old/{f}.mp4")
    s3.put_object(Bucket=B, Key=f"{P}samples_old/{f}.json", Body=json.dumps(old or {"job": None, "title": "", "lang": lang}).encode(), ContentType="application/json")
    print("   💾 the example from before is kept")
copy(src[len(P):] if src.startswith(P) else src, f"samples/{f}.mp4")
s3.put_object(Bucket=B, Key=f"{P}samples/{f}.json", Body=json.dumps({"job": j, "title": (job.get("title") or "")[:80], "lang": lang, "set": datetime.now(timezone.utc).isoformat()}, ensure_ascii=False).encode(), ContentType="application/json")
for l in LANGS:  # the red lines of the tries that could not work
    x = get(f"samples_making/{kind}.{l}.json") or {}
    if x.get("status") == "failed" and not x.get("rows"): s3.delete_object(Bucket=B, Key=f"{P}samples_making/{kind}.{l}.json")
ok = (get(f"samples/{f}.json") or {}).get("job") == j and there(f"samples/{f}.mp4")
print(f"🎉 DONE. This film is the {LANGS[lang]} example now.\n   Next: refresh the Owner page (Ctrl + Shift + R) → Examples → tap an empty box → 🌍 Write it" if ok else "❌ It was not saved. Send this to Claude.")
PY
