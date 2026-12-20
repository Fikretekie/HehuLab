#!/bin/bash
# 🚦 Dec 19 (Fik): free speed limits on every API, so a robot can't call it thousands of times a second (and raise
# the AWS bill). Normal people never notice. Asks "yes" first; safe to run again.
#   bash ~/api_limits.sh            (50 calls a second per API, bursts up to 100)
RATE=${RATE:-50}; BURST=${BURST:-100}
python3 - "$RATE" "$BURST" <<'PY'
import boto3, sys
rate, burst = float(sys.argv[1]), int(sys.argv[2])
gw2, gw1 = boto3.client("apigatewayv2"), boto3.client("apigateway")
http = [(a["ApiId"], a["Name"], s["StageName"]) for a in gw2.get_apis().get("Items", [])
        for s in gw2.get_stages(ApiId=a["ApiId"]).get("Items", [])]
rest = [(a["id"], a["name"], s["stageName"]) for a in gw1.get_rest_apis().get("items", [])
        for s in gw1.get_stages(restApiId=a["id"]).get("item", [])]
print(f"Every API below gets: at most {rate:.0f} calls a second (bursts up to {burst}).")
for _, n, st in http + rest:
    print(f"   • {n}  ({st})")
no_stage = [a["name"] for a in gw1.get_rest_apis().get("items", []) if not gw1.get_stages(restApiId=a["id"]).get("item")]
if no_stage:
    print("   (not live — no stage, nothing to limit: " + ", ".join(no_stage) + ")")
print("Type yes and press Enter to go on: ", end="", flush=True)
if open("/dev/tty").readline().strip().lower() != "yes":
    print("Stopped — nothing changed."); sys.exit()
for i, n, st in http:
    gw2.update_stage(ApiId=i, StageName=st, DefaultRouteSettings={"ThrottlingRateLimit": rate, "ThrottlingBurstLimit": burst})
    print(f"✓ {n} ({st})")
for i, n, st in rest:
    gw1.update_stage(restApiId=i, stageName=st, patchOperations=[
        {"op": "replace", "path": "/*/*/throttling/rateLimit", "value": str(rate)},
        {"op": "replace", "path": "/*/*/throttling/burstLimit", "value": str(burst)}])
    print(f"✓ {n} ({st})")
print("✅ Done. If an app ever shows 'Too Many Requests', tell Claude — we raise that one API's limit.")
PY
