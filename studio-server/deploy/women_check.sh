#!/bin/bash
# 🔎 HehuLab — was the test of the new women fair? Only looks at finished reports (no GPU, no cost, no voice changes).
# The "total stranger" limit came from ENGLISH recordings, the new women read TIGRINYA through our own machine: that alone can raise the score.
# So: compare them with our 3 men (strangers too, same machine, same line), and make a page with the women who pass Fik's rule (under 75), if any.
#   bash ~/women_check.sh [women order]
export AWS_DEFAULT_REGION=us-east-1 W=${1:-1227-030504-14ec4f} M=1223-163623-eef48a SITE=${SITE:-hehulab-kids-staging-807954077262}
python3 - <<'PY'
import boto3, json, os
B, P, W, M, SITE = "hehulab-voices-data", "studio/", os.environ["W"], os.environ["M"], os.environ["SITE"]
s3 = boto3.client("s3")
rep = lambda j: json.loads(s3.get_object(Bucket=B, Key=f"{P}jobs/{j}/status.json")["Body"].read())
try:
    st = rep(W)
except Exception as e:
    raise SystemExit(f"   ❌ I can't read the women's report: {str(e)[:120]}")
r = st.get("report") or {}
short = lambda x: x["name"].replace("story1_", "") + " " + ",".join(f"{n[:2]}{v}" for n, v in (x.get("like") or {}).items())
print("━━━ Lines for Claude (only copy them) ━━━")
print("limit", r.get("stranger"))
for x in (r.get("calib") or []) + (r.get("tries") or []):
    print(short(x))
try:
    for x in (rep(M).get("report") or {}).get("tries") or []:
        print("man", short(x))
except Exception as e:
    print("men: no report", str(e)[:80])
good = {x["name"]: x for x in r.get("tries") or [] if x.get("like") and max(x["like"].values()) < 75}
rows = ""
for k in sorted(st.get("outputs") or []):
    f = k.rsplit("/", 1)[-1]
    if f.startswith("blend_") and f[len("blend_"):-4] in good:
        s3.copy_object(CopySource={"Bucket": B, "Key": k}, Bucket=SITE, Key=f"listen/{W}/{f}", ContentType="audio/mpeg", MetadataDirective="REPLACE")
        rows += f'<div class="r"><b>👩 {f[:-4].replace("blend_story1_", "").replace("woman", "Woman ")}</b><audio controls preload="none" src="{f}"></audio></div>'
print("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━")
if not rows:
    print("\n❌ No woman passes your rule. There is nothing to listen to. Send Claude the lines above.")
    raise SystemExit
page = f"""<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>HehuLab new women</title>
<style>body{{font:18px sans-serif;background:#0b1a33;color:#fff;max-width:760px;margin:24px auto;padding:0 16px}}.r{{background:#13284d;border-radius:14px;padding:16px;margin:14px 0}}audio{{width:100%;margin-top:8px}}b{{font-size:21px}}</style>
<h1>👩 {len(good)} women made from strangers</h1><p>They pass the same rule as Liban, Dawit and Omari, but not the stricter test of tonight. Your ear decides: do you hear Aki, Adiam, Ruth or the journalist?</p>{rows}"""
s3.put_object(Bucket=SITE, Key=f"listen/{W}/index.html", Body=page.encode(), ContentType="text/html; charset=utf-8", CacheControl="no-cache")
print(f"\n👂 {len(good)} women pass the rule the men passed. Listen:\n   https://staging.hehulab.org/listen/{W}/index.html")
PY
