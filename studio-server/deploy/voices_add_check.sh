#!/bin/bash
# 🔍 Why are sentences not being added to a person's folder in HehuLab Voices?
#    Read-only check: nothing is changed. Prints everything on screen.
# Usage:  bash ~/voices_add_check.sh sewit
NAME="${1:-sewit}"
python3 - "$NAME" <<'PY'
import sys, json, time, datetime, boto3
from boto3.dynamodb.conditions import Attr
name = sys.argv[1].lower()
POOL, TABLE = "us-east-1_J6CaJG15k", "hehulab-voices"
idp, ddb, logs, lam = boto3.client("cognito-idp"), boto3.resource("dynamodb").Table(TABLE), boto3.client("logs"), boto3.client("lambda")

print(f"━━━ 1) People named like '{name}' ━━━")
subs = {}
tok = None
while True:
    r = idp.list_users(UserPoolId=POOL, **({"PaginationToken": tok} if tok else {}))
    for u in r["Users"]:
        a = {x["Name"]: x["Value"] for x in u["Attributes"]}
        label = " ".join(a.get(k, "") for k in ("name", "given_name", "family_name", "preferred_username", "email"))
        if name in label.lower() or name in u["Username"].lower():
            subs[a.get("sub", u["Username"])] = a.get("name") or a.get("given_name") or a.get("email", "?").split("@")[0]
            print(f"  {subs[a.get('sub', u['Username'])]} · id {a.get('sub', u['Username'])} · status {u['UserStatus']}")
    tok = r.get("PaginationToken")
    if not tok: break
if not subs: print("  ⚠️ nobody found with that name")

print(f"\n━━━ 2) What the database holds for them ━━━")
items, kw = [], {}
while True:
    r = ddb.scan(**kw)
    items += r["Items"]
    if "LastEvaluatedKey" not in r: break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
print(f"  (whole table: {len(items)} rows)")
def owner(it):
    return any(str(v) in subs for v in it.values() if isinstance(v, str)) or \
           name in str(it.get("displayName", "") + it.get("assignedName", "") + it.get("owner", "")).lower()
mine = [it for it in items if owner(it)]
kinds = {}
for it in mine:
    k = f"{it.get('kind', it.get('type', 'recording' if 'audioKey' in it else '?'))} / {it.get('status', '-')}"
    kinds[k] = kinds.get(k, 0) + 1
for k, n in sorted(kinds.items(), key=lambda x: -x[1]):
    print(f"  {n:5d} × {k}")
print("  Field names used on their rows:", sorted({f for it in mine for f in it})[:40])

print(f"\n━━━ 3) Rows added in the last 24 hours (anyone) ━━━")
since = time.time() - 86400
def when(it):
    for f in ("createdAt", "created", "updatedAt", "ts", "time", "addedAt"):
        v = it.get(f)
        if v is None: continue
        try:
            v = float(v); return v / 1000 if v > 1e12 else v
        except Exception:
            try: return datetime.datetime.fromisoformat(str(v).replace("Z", "+00:00")).timestamp()
            except Exception: pass
    return None
new = sorted([it for it in items if (when(it) or 0) > since], key=when, reverse=True)
print(f"  {len(new)} new rows")
for it in new[:15]:
    t = datetime.datetime.fromtimestamp(when(it)).strftime("%H:%M")
    txt = str(it.get("tigrinyaText", it.get("text", "")))[:30]
    who = it.get("displayName") or it.get("assignedName") or str(it.get("userId", it.get("assignedTo", "")))[:8]
    print(f"  {t} · {it.get('kind', it.get('type', '?'))} · {it.get('status', '-')} · {who} · {txt}")

print(f"\n━━━ 4) Errors from the Voices server in the last 2 hours ━━━")
fns = [f["FunctionName"] for p in lam.get_paginator("list_functions").paginate() for f in p["Functions"]
       if "voice" in f["FunctionName"].lower()]
print("  servers:", fns)
for fn in fns:
    try:
        ev = logs.filter_log_events(logGroupName=f"/aws/lambda/{fn}", startTime=int((time.time() - 7200) * 1000),
                                    filterPattern="?ERROR ?Error ?error ?Traceback ?Exception ?limit ?too", limit=25)["events"]
    except Exception as e:
        print(f"  {fn}: (no logs: {e.__class__.__name__})"); continue
    print(f"  {fn}: {len(ev)} error lines")
    for e in ev[-12:]:
        print("   ", datetime.datetime.fromtimestamp(e["timestamp"] / 1000).strftime("%H:%M"), e["message"].strip()[:220])
print("\n✅ Check done — nothing was changed. Copy everything above and send it to Claude.")
PY
