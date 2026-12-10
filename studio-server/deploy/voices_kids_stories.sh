#!/bin/bash
# 🧒 Kids' stories in HehuLab Voices: how many stories per category, then every "kids" (and "culture") story with
# its sentences, English, checked lines and length — so we can pick them for Education by grade. Nothing is changed.
# Run: bash ~/voices_kids_stories.sh
python3 - <<'PY'
import boto3, collections
from boto3.dynamodb.conditions import Attr
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
items, kw = [], {"FilterExpression": Attr("kind").eq("aitext")}
while True:
    r = t.scan(**kw)
    items += r["Items"]
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
st = collections.defaultdict(lambda: {"n": 0, "en": 0, "ready": 0, "words": 0, "cat": "", "lang": "", "by": ""})
for it in items:
    s = st[(str(it.get("storyId")), str(it.get("storyTitle", "")))]
    s["n"] += 1
    s["en"] += 1 if str(it.get("english") or "").strip() else 0
    s["ready"] += 1 if it.get("ready") else 0
    s["words"] += int(it.get("words") or 0)
    s["cat"], s["lang"], s["by"] = str(it.get("category") or "?"), str(it.get("lang") or "?"), str(it.get("topicBy") or "")
cats = collections.Counter((s["cat"], s["lang"]) for s in st.values())
print(f"{len(items)} AI-text sentences in {len(st)} stories.\n\n━━━ Stories per category · language ━━━")
for (c, l), n in sorted(cats.items(), key=lambda x: -x[1]):
    print(f"  {c:<10} {l:<4} {n:>4} stories")
for want in ("kids", "culture"):
    rows = sorted(((k, s) for k, s in st.items() if s["cat"] == want), key=lambda x: x[1]["words"] / max(1, x[1]["n"]))
    print(f"\n━━━ '{want}' stories ({len(rows)}), easiest first: sentences · with English · checked · words per sentence ━━━")
    for (sid, title), s in rows:
        print(f"  {sid}  {title[:48]:<48} {s['lang']:<4} {s['n']:>3} · en {s['en']:>3} · ✓ {s['ready']:>3} · {s['words'] / max(1, s['n']):4.1f} w")
print("\n✅ Check done — nothing was changed.")
PY
