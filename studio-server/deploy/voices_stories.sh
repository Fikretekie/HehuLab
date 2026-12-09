#!/bin/bash
# 📚 Which stories are in HehuLab Voices? Reads the hehulab-voices table and prints every story title with how many
# sentences it has and how many are recorded (nothing is changed). Run: bash ~/voices_stories.sh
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
print(f"Read {len(items)} rows from hehulab-voices.")
fields = collections.Counter(k for it in items for k in it)
STORY_KEYS = [k for k in fields if any(w in k.lower() for w in ("story", "title", "book", "collection"))]
print("Story-like fields found:", ", ".join(f"{k} ({fields[k]})" for k in STORY_KEYS) or "none")
groups = collections.defaultdict(lambda: [0, 0, set()])
for it in items:
    name = next((str(it[k]) for k in STORY_KEYS if it.get(k)), None)
    if not name:
        continue
    g = groups[name]
    g[0] += 1
    if any(it.get(k) for k in ("audio_key", "audio", "recording", "audioKey", "recorded_by", "recordedBy")):
        g[1] += 1
    g[2].add(str(it.get("lang") or it.get("language") or "ti"))
print(f"\n📚 {len(groups)} stories:")
for name, (n, rec, langs) in sorted(groups.items(), key=lambda x: -x[1][0]):
    print(f"  • {name[:60]:<60} {n:>4} sentences · {rec:>4} recorded · {'/'.join(sorted(langs))}")
print("\n✅ Check done — nothing was changed.")
PY
