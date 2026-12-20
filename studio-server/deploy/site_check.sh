#!/bin/bash
# 🔍 Dec 19 (Fik): every website + API in this AWS account — where it gets its files, whether it has a firewall
# (WAF), and whether the APIs have speed limits. READ ONLY: changes nothing.
#   bash ~/site_check.sh
python3 - <<'PY'
import boto3
cf = boto3.client("cloudfront")
items = []
for page in cf.get_paginator("list_distributions").paginate():
    items += page.get("DistributionList", {}).get("Items", [])
def kind(o):
    d = o["DomainName"]
    if ".s3" in d and "amazonaws.com" in d: return "S3 files"
    if "execute-api" in d: return "API Gateway (API!)"
    if "lambda-url" in d: return "Lambda URL (API!)"
    if "amplifyapp" in d: return "Amplify app"
    if "elb.amazonaws" in d: return "Load balancer (server!)"
    return "other: " + d
print("━━━ WEBSITES (CloudFront) ━━━")
for d in items:
    name = ((d.get("Aliases") or {}).get("Items") or [d["DomainName"]])[0]
    kinds = sorted({kind(o) for o in d["Origins"]["Items"]})
    paths = [b["PathPattern"] for b in ((d.get("CacheBehaviors") or {}).get("Items") or [])]
    api = any("API" in k or "server" in k for k in kinds)
    fw = "🛡️ firewall" if d.get("WebACLId") else "— no firewall"
    advice = ("keep the firewall (an API/server sits behind it)" if api and d.get("WebACLId")
              else "think about a firewall (API behind it)" if api
              else "firewall NOT needed (only files)" if d.get("WebACLId") else "fine (only files)")
    print(f"• {name:32s} {fw:15s} from: {', '.join(kinds)}{'  paths: ' + ' '.join(paths) if paths else ''}")
    print(f"    👉 {advice}")
print()
print("━━━ APIs (API Gateway) and their speed limits ━━━")
gw2 = boto3.client("apigatewayv2")
for a in gw2.get_apis().get("Items", []):
    stages = gw2.get_stages(ApiId=a["ApiId"]).get("Items", [])
    lim = [f"{s['StageName']}: {s.get('DefaultRouteSettings', {}).get('ThrottlingRateLimit', 'none')}/s" for s in stages]
    print(f"• {a['Name']:32s} {a['ProtocolType']:5s} limits → {', '.join(lim) or 'no stage'}")
gw1 = boto3.client("apigateway")
for a in gw1.get_rest_apis().get("items", []):
    print(f"• {a['name']:32s} REST  (older API type)")
print()
print("👉 'none' = no speed limit: a robot could call it very fast (and raise your bill). Tell Claude which to limit.")
PY
