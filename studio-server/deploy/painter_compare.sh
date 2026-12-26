#!/bin/bash
# 🎨 Dec 26: 6 pictures of YOUR film, side by side: the painter we use now (Seedream Lite) and the half-price one (Seedream Flash).
# Flash gets exactly the same job as Lite had (same words, same character cards). Your film and the Studio do not change.
# Costs about 11 cents ($0.018 x 6).      bash ~/painter_compare.sh [picture set id]
export BUCKET=hehulab-voices-data AWS_REGION=us-east-1 SET=$1 SITE=${SITE:-hehulab-kids-staging-807954077262}
D=$(mktemp -d); cd $D
curl -fsSL https://raw.githubusercontent.com/Fikretekie/HehuLab/${BRANCH:-studio-v1}/studio-server/api/studio_api.py -o studio_api.py || { echo "❌ GitHub did not answer, try again"; exit 1; }
python3 -u - <<'PY'
import html, os, sys, time
sys.path.insert(0, ".")
import studio_api as api
S, SITE = api.s3, os.environ["SITE"]
def sets():
    out = []
    for p in S.get_paginator("list_objects_v2").paginate(Bucket=api.BUCKET, Prefix="studio/previews/1", Delimiter="/"):
        out += [x["Prefix"].split("/")[-2] for x in p.get("CommonPrefixes", [])]
    return sorted(out, reverse=True)
st = pid = None
for p in [os.environ["SET"]] if os.environ.get("SET") else sets()[:40]:
    x = api._get(f"studio/previews/{p}/state.json", {}) or {}
    if len((x.get("plan") or {}).get("scenes") or []) >= (1 if os.environ.get("SET") else 20): st, pid = x, p; break
if not st: raise SystemExit("❌ No film with 20 or more pictures found")
sc = st["plan"]["scenes"]
have = {}
for i, x in enumerate(sc):
    if x.get("photo") or not x.get("draw") or x.get("same_as") is not None: continue
    have[i] = x
# scenes with the most character cards first (faces are the hard part), spread over the film; one without people at the end
people = [i for i, x in have.items() if x.get("people") is not False and x.get("who")] or list(have)
step = max(1, len(people) // 5)
pick = people[::step][:5] + [i for i, x in have.items() if x.get("people") is False][:1]
pick = sorted(dict.fromkeys(pick))[:6]
print(f"🎬 {st['story'].get('title') or pid} · {len(sc)} scenes · testing scenes {', '.join(str(i + 1) for i in pick)}")
api.load_prices = lambda *a, **k: None              # (this test only: the Studio's own switch is not touched)
api.PAINTER_NOW["painter"], api.SEEDREAM_MODELS, api.PAINTER = "flash", [], "seedream"
job, rows, usd = f"painter-{int(time.time())}", [], 0.0
def size(b):
    try:
        import struct
        if b[:3] == b"\xff\xd8\xff":
            k = 2
            while k < len(b):
                m, n = b[k + 1], struct.unpack(">H", b[k + 2:k + 4])[0]
                if 0xC0 <= m <= 0xC3: return "%d x %d" % (struct.unpack(">H", b[k + 7:k + 9])[0], struct.unpack(">H", b[k + 5:k + 7])[0])
                k += 2 + n
        return "%d x %d" % struct.unpack(">II", b[16:24])
    except Exception: return "?"
for n, i in enumerate(pick, 1):
    old = (api._get(f"studio/previews/{pid}/items/pic_{i}.json", {}) or {}).get("key")
    if not old: print(f"   ⚠️ scene {i + 1}: no picture in the film, skipped"); continue
    lite, t = S.get_object(Bucket=api.BUCKET, Key=old)["Body"].read(), time.time()
    try:
        words, refs, jobs, _, _ = api.scene_job(pid, st, f"pic_{i}")
        before = api.PAINTED["seedream_usd"]
        api._openai = api._openai_image = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("OpenAI is off in this test"))
        flash = api.draw_one(words, st["style"], refs, jobs)
        assert "flash" in api.PAINTED["model"], api.PAINTED["last_error"]
    except Exception as e:
        print(f"   ❌ scene {i + 1}: {(api.PAINTED['last_error'] or str(e))[:200]}"); continue
    cost = api.PAINTED["seedream_usd"] - before; usd += cost
    names = []
    for who, raw in (("lite", lite), ("flash", flash)):
        names.append(f"{i + 1}-{who}.jpg")
        S.put_object(Bucket=SITE, Key=f"listen/{job}/{names[-1]}", Body=raw, ContentType=api._mime(raw))
    rows.append(f'<h2>Scene {i + 1}</h2><p>{html.escape(st["story"]["scenes"][i][:220])}</p><div class="r"><figure><img src="{names[0]}"><figcaption>A · Lite, now · $0.035</figcaption></figure>'
                f'<figure><img src="{names[1]}"><figcaption>B · Flash · ${cost or api.FLASH_PICTURE:.3f}</figcaption></figure></div>')
    print(f"   ✅ {n} of {len(pick)}: scene {i + 1} · {time.time() - t:.0f} s · Lite {size(lite)} · Flash {size(flash)}")
if not rows: raise SystemExit("❌ No picture could be drawn — send Claude a screenshot of this")
S.put_object(Bucket=SITE, Key=f"listen/{job}/index.html", ContentType="text/html; charset=utf-8", Body=("""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lite or Flash?</title><style>body{font:18px sans-serif;background:#0b1a33;color:#fff;max-width:1500px;margin:30px auto;padding:0 16px}.r{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,480px),1fr));gap:14px}
figure{margin:0}img{width:100%;border-radius:12px}figcaption{font-weight:bold;padding:6px 2px}</style><h1>🎨 A = Lite (now) · B = Flash (half the price)</h1>
<p>Look at: faces · the same person as in the other scenes · clothes · hands.</p>""" + "".join(rows)).encode())
print(f"\n💲 This test cost ${usd:.2f}\n✅ Open this page and compare:\n   https://staging.hehulab.org/listen/{job}/index.html")
PY
rm -rf $D
