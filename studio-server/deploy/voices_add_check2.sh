#!/bin/bash
# 🔍 Step 2: where did today's new sentences go (which person / folder)?  Read-only.
# Usage:  bash ~/voices_add_check2.sh sewit
NAME="${1:-sewit}"
python3 - "$NAME" <<'PY'
import sys, time, datetime, boto3
name = sys.argv[1].lower()
t = boto3.resource("dynamodb").Table("hehulab-voices")
items, kw = [], {}
while True:
    r = t.scan(**kw); items += r["Items"]
    if "LastEvaluatedKey" not in r: break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
def when(it):
    v = it.get("createdAt")
    try:
        v = float(v); return v / 1000 if v > 1e12 else v
    except Exception:
        try: return datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
        except Exception: return 0
since = time.time() - 86400
print("━━━ Sentences added in the last 24 hours, by person · folder · status ━━━")
g = {}
for it in items:
    if when(it) > since and it.get("kind") in ("read", "translate"):
        k = (str(it.get("displayName", "?")), str(it.get("folder", "-")), str(it.get("status", "-")))
        g[k] = g.get(k, 0) + 1
for (who, folder, st), n in sorted(g.items(), key=lambda x: -x[1]):
    print(f"  {n:4d} · {who} · folder: {folder} · {st}")
print(f"\n━━━ Everything for '{name}' (name or folder) ━━━")
mine = [it for it in items if name in (str(it.get("displayName", "")) + " " + str(it.get("folder", ""))).lower()]
g = {}
for it in mine:
    k = (str(it.get("displayName", "?")), str(it.get("folder", "-")), str(it.get("kind", "?")), str(it.get("status", "-")))
    g[k] = g.get(k, 0) + 1
for (who, folder, kind, st), n in sorted(g.items(), key=lambda x: -x[1]):
    print(f"  {n:4d} · {who} · folder: {folder} · {kind} · {st}")
last = sorted(mine, key=when, reverse=True)[:5]
print("  newest:", [datetime.datetime.fromtimestamp(when(i)).strftime("%b %d %H:%M UTC") for i in last])
print("\n━━━ All folder names in use ━━━")
f = {}
for it in items:
    if it.get("folder"): f[str(it["folder"])] = f.get(str(it["folder"]), 0) + 1
for k, n in sorted(f.items(), key=lambda x: -x[1])[:30]:
    print(f"  {n:5d} · {k}")
print("\n✅ Check done — nothing was changed. Copy everything above and send it to Claude.")
PY
