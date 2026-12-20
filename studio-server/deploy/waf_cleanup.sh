#!/bin/bash
# 🧹 Dec 19 (Fik): remove the CloudFront firewalls (WAF) — site_check.sh showed every website is only S3 files,
# so none needs one (CloudFront's free AWS Shield Standard stays on). The real protection = API speed limits (api_limits.sh).
#   bash ~/waf_cleanup.sh
# The websites keep working — only the extra firewall layer is taken off, then the unused firewall is deleted.
python3 - <<'PY'
import boto3, time, sys
cf = boto3.client("cloudfront")
waf = boto3.client("wafv2", region_name="us-east-1")
KEEP = set()
TARGETS = ["mesobstore.com", "staging.meksova.com", "stage.meksova.com", "staging2.meksova.com", "d4ty2wk5g8ufs.cloudfront.net"]
items = []
for page in cf.get_paginator("list_distributions").paginate():
    items += page.get("DistributionList", {}).get("Items", [])
picked = []
for d in items:
    names = set((d.get("Aliases", {}) or {}).get("Items", []) or []) | {d["DomainName"]}
    if names & KEEP:
        continue
    if names & set(TARGETS) and d.get("WebACLId"):
        origin = d["Origins"]["Items"][0]["DomainName"]
        picked.append((d["Id"], sorted(names)[0], d["WebACLId"], origin))
if not picked:
    print("✅ Nothing to remove (the test sites have no firewall any more)."); sys.exit()
print("These websites lose their (unneeded) firewall — they only serve files from S3:")
for i, name, acl, origin in picked:
    print(f"   • {name}   (site files from: {origin})")
print("Type yes and press Enter to go on: ", end="", flush=True)
if open("/dev/tty").readline().strip().lower() != "yes":
    print("Stopped — nothing changed."); sys.exit()
done = []
for i, name, acl, origin in picked:
    r = cf.get_distribution_config(Id=i)
    cfg = r["DistributionConfig"]
    if not cfg.get("WebACLId"):
        print(f"1/2 ✓ {name} already has no firewall"); done.append((i, name, acl, origin)); continue
    cfg["WebACLId"] = ""
    try:
        cf.update_distribution(Id=i, IfMatch=r["ETag"], DistributionConfig=cfg)
        print(f"1/2 ✓ firewall taken off {name} — CloudFront is updating (about 5–15 minutes)...")
        done.append((i, name, acl, origin))
    except Exception as e:
        if "pricing plan" in str(e):  # 💡 a CloudFront flat-rate plan: its firewall is part of the plan's price
            print(f"   ⏭️ {name} is on a CloudFront pricing plan — its firewall is included in that plan (kept)")
        else:
            print(f"   ⚠️ {name}: {str(e)[:150]}")
picked = done
for i, name, acl, origin in picked:
    t = time.time()
    while cf.get_distribution(Id=i)["Distribution"]["Status"] != "Deployed":
        print(f"      … {name} still updating ({int(time.time() - t) // 60} min)"); time.sleep(60)
    print(f"      ✓ {name} updated")
for i, name, acl, origin in picked:
    parts = acl.split("/")  # arn:...:global/webacl/<name>/<id>
    acl_name, acl_id = parts[-2], parts[-1]
    for k in range(20):
        try:
            tok = waf.get_web_acl(Name=acl_name, Scope="CLOUDFRONT", Id=acl_id)["LockToken"]
            waf.delete_web_acl(Name=acl_name, Scope="CLOUDFRONT", Id=acl_id, LockToken=tok)
            print(f"2/2 ✓ deleted the unused firewall {acl_name} (was on {name})"); break
        except waf.exceptions.WAFNonexistentItemException:
            print(f"2/2 ✓ {acl_name} was already gone"); break
        except Exception as e:
            print(f"      … waiting for AWS to let go of {acl_name} ({str(e)[:80]})"); time.sleep(30)
print("✅ Done. The websites work as before; the saving (~$20–25/month) shows on next month's bill.")
PY
