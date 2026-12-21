#!/bin/bash
# 🧪 Dec 21: Seedream 5 Lite, the same 3 Sun & Moon scenes drawn two ways (about 21 cents):
#   A = today's long descriptions from the expensive writer (gpt-5.5)
#   B = NO writer: the whole story in English + this scene's line + the scenes before/after + the same cards
# Makes ONE web page with both rows side by side (link valid 2 hours). Changes nothing in the Studio.
JID="${1:-1221-013528-fad5fe}"; SCENES="${2:-2,8,11}"
python3 - "$JID" "$SCENES" <<'PY'
import sys, json, base64, urllib.request, boto3, concurrent.futures
jid, picks = sys.argv[1], [int(x) - 1 for x in sys.argv[2].split(",")]
B, P = "hehulab-voices-data", "studio/"
s3 = boto3.client("s3", region_name="us-east-1")
get = lambda k: json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read())
key = boto3.client("ssm", region_name="us-east-1").get_parameter(Name="/hehulab/openrouter_key", WithDecryption=True)["Parameter"]["Value"]
job = get(f"{P}jobs/{jid}/job.json")
pid = (job.get("pv_ids") or [None])[0]
if not pid:
    print("❌ this video has no picture plan (pv_ids)"); sys.exit()
st = get(f"{P}previews/{pid}/state.json"); plan = st["plan"]
style = {"cartoon": "A bright, clean 2D cartoon illustration in the style of a modern children's animated film, friendly round shapes, original characters only. ",
         "photo": "A photorealistic cinematic film still, natural light, sharp focus, rich detail. ",
         "bible": "A classic painted Bible illustration in natural, true-to-life daylight colors, soft oil-painting texture, ancient Middle Eastern clothing and places. ",
         "book": "A soft watercolor children's picture-book illustration, gentle colors, warm and friendly, original characters only. "}.get(st.get("style"), "")
subs = [str(s.get("sub") or s.get("text") or "") for s in job["scenes"] if not s.get("card")]
print(f"🎬 {job.get('title')} · {len(subs)} scenes · style {st.get('style')} · cards {len(plan['characters'])}")
cards = {}
for i, c in enumerate(plan["characters"]):
    try:
        it = get(f"{P}previews/{pid}/items/char_{i}.json")
        cards[c["id"]] = (c, s3.get_object(Bucket=B, Key=it["key"])["Body"].read())
    except Exception:
        pass
def mime(r): return "image/jpeg" if r[:3] == b"\xff\xd8\xff" else "image/png"
def seedream(prompt, refs):
    body = {"model": "bytedance-seed/seedream-5-0-lite", "prompt": prompt, "aspect_ratio": "3:2", "n": 1,
            "input_references": [{"type": "image_url", "image_url": {"url": f"data:{mime(r)};base64," + base64.b64encode(r).decode()}} for r in refs]}
    req = urllib.request.Request("https://openrouter.ai/api/v1/images", data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {key}", "Content-Type": "application/json", "HTTP-Referer": "https://hehulab.org", "X-Title": "HehuLab Studio"})
    d = json.loads(urllib.request.urlopen(req, timeout=180).read())
    x = d["data"][0]
    raw = base64.b64decode(x["b64_json"]) if x.get("b64_json") else urllib.request.urlopen(x["url"]).read()
    return raw, (d.get("usage") or {}).get("cost")
story = " ".join(f"({k + 1}) {t}" for k, t in enumerate(subs))
jobs_out = []
for n in picks:
    sc = plan["scenes"][n]
    who = [cards[w] for w in sc.get("who", []) if w in cards][:6]
    refs = [r for _, r in who]
    names = " ".join(f"Image {k + 1} = {c['name']} (keep exactly).". format() for k, (c, _) in enumerate(who))
    tail = (" Reference pictures: " + names if who else "") + " Wide 16:9 scene, space above heads. No text, no letters, no logo."
    a = style + sc["draw"] + tail
    b = (style + f"This is one picture from an illustrated story. The whole story: {story} "
         f"Draw ONLY scene {n + 1}: \"{subs[n]}\". "
         + (f"The scene before was: \"{subs[n - 1]}\". " if n > 0 else "")
         + (f"The scene after is: \"{subs[n + 1]}\". " if n + 1 < len(subs) else "")
         + "Show the characters doing exactly what this scene says, in the right place and time of day." + tail)
    jobs_out += [(n, "A", a, refs), (n, "B", b, refs)]
res = {}
def run(j):
    n, v, prompt, refs = j
    raw, cost = seedream(prompt, refs)
    k = f"{P}tests/compare/{jid}-s{n + 1}-{v}.jpg"
    s3.put_object(Bucket=B, Key=k, Body=raw, ContentType=mime(raw))
    return j, k, cost
total = 0
with concurrent.futures.ThreadPoolExecutor(6) as pool:
    for f in concurrent.futures.as_completed([pool.submit(run, j) for j in jobs_out]):
        try:
            (n, v, prompt, _), k, cost = f.result()
            res[(n, v)] = (k, prompt); total += float(cost or 0)
            print(f"   ✅ scene {n + 1} {v} · ${cost}")
        except Exception as e:
            print("   ❌", str(e)[:300])
url = lambda k: s3.generate_presigned_url("get_object", Params={"Bucket": B, "Key": k}, ExpiresIn=7200)
rows = ""
for n in picks:
    rows += f"<h2>Scene {n + 1}: {subs[n]}</h2><div class=r>"
    for v, label in (("A", "A · long writer description (today)"), ("B", "B · story + scene line, no writer")):
        if (n, v) in res:
            rows += f"<figure><img src='{url(res[(n, v)][0])}'><figcaption><b>{label}</b><br><small>{res[(n, v)][1][:600]}</small></figcaption></figure>"
    rows += "</div>"
html = f"""<!doctype html><meta charset=utf-8><title>A vs B</title><style>body{{font-family:sans-serif;background:#111;color:#eee;margin:20px}}
.r{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}img{{width:100%;border-radius:10px}}small{{color:#aaa}}</style>
<h1>Seedream 5 Lite · A vs B · {job.get('title')}</h1>{rows}"""
hk = f"{P}tests/compare/{jid}.html"
s3.put_object(Bucket=B, Key=hk, Body=html.encode(), ContentType="text/html; charset=utf-8")
print(f"\n💰 total ${round(total, 3)}")
print("👀 Open this page (2 hours):", url(hk))
PY
echo; echo "✅ Done. Open the 👀 page, compare A and B, and tell Claude which looks better."
