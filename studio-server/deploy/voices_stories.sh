#!/bin/bash
# 📚 Which stories are in HehuLab Voices? Part 1 shows how rows are saved (field names + examples),
# part 2 lists the stories (rows with a story title). Nothing is changed. Run: bash ~/voices_stories.sh
python3 - <<'PY'
import boto3, collections
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
items, kw = [], {}
while True:
    r = t.scan(**kw)
    items += r["Items"]
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
print(f"Read {len(items)} rows from hehulab-voices.\n")
SKIP = {"history"}
fields = collections.Counter(k for it in items for k in it if k not in SKIP)
print("━━━ 1. Fields (how many rows have it · up to 6 example values) ━━━")
for k, n in fields.most_common():
    vals = collections.Counter(str(it[k])[:40].replace("\n", " ") for it in items if k in it)
    ex = " | ".join(f"{v} ({c})" for v, c in vals.most_common(6))
    print(f"  {k:<22} {n:>6}   {ex}")
print("\n━━━ 2. Stories ━━━")
KEYS = [k for k in ("story", "story_title", "storyTitle", "story_id", "storyId", "title", "book", "collection") if k in fields]
print("grouped by:", KEYS or "nothing found — send me part 1")
groups = collections.defaultdict(lambda: [0, 0, set()])
for it in items:
    name = next((str(it[k]) for k in KEYS if it.get(k)), None)
    if not name:
        continue
    g = groups[name]
    g[0] += 1
    g[1] += 1 if any(it.get(k) for k in ("audio_key", "audioKey", "audio", "s3_key", "recording")) else 0
    g[2].add(str(it.get("lang") or it.get("language") or "?"))
for name, (n, rec, langs) in sorted(groups.items(), key=lambda x: -x[1][0])[:200]:
    print(f"  • {name[:55]:<55} {n:>4} sentences · {rec:>4} recorded · {'/'.join(sorted(langs))}")
print(f"\n{len(groups)} stories. ✅ Check done — nothing was changed.")
PY
