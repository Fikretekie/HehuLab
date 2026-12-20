#!/bin/bash
# 🧹 Dec 19 (Fik): remove the CloudFront firewalls (WAF) from the TEST sites; mesobstore.com keeps its firewall.
#   bash ~/waf_cleanup.sh
# The websites keep working — only the extra firewall layer is taken off, then the unused firewall is deleted.
python3 - <<'PY'
import boto3, time, sys
cf = boto3.client("cloudfront")
waf = boto3.client("wafv2", region_name="us-east-1")
KEEP = {"mesobstore.com"}
TARGETS = ["staging.meksova.com", "stage.meksova.com", "staging2.meksova.com", "d4ty2wk5g8ufs.cloudfront.net"]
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
print("These websites lose their firewall (mesobstore.com keeps its own):")
for i, name, acl, origin in picked:
    print(f"   • {name}   (site files from: {origin})")
if input("Type yes and press Enter to go on: ").strip().lower() != "yes":
    print("Stopped — nothing changed."); sys.exit()
for i, name, acl, origin in picked:
    r = cf.get_distribution_config(Id=i)
    cfg = r["DistributionConfig"]; cfg["WebACLId"] = ""
    cf.update_distribution(Id=i, IfMatch=r["ETag"], DistributionConfig=cfg)
    print(f"1/2 ✓ firewall taken off {name} — CloudFront is updating (about 5–15 minutes)...")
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
print("✅ Done. mesobstore.com still has its firewall. The saving shows on next month's bill.")
PY
