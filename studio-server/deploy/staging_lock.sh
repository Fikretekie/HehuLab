#!/bin/bash
# 🔒 Dec 26: how is the password on staging.hehulab.org made? READ-ONLY: it changes nothing. Passwords are shown as ••••.
#   bash ~/staging_lock.sh
CF=E3JRTINVL61F2X
echo "🔒 The password on staging.hehulab.org"
aws cloudfront get-distribution-config --id $CF --query DistributionConfig --output json > /tmp/cf.json || { echo "❌ CloudFront did not answer"; exit 1; }
python3 - <<'PY'
import json, re, subprocess
c = json.load(open("/tmp/cf.json"))
print("   addresses:", ", ".join((c.get("Aliases") or {}).get("Items") or []), "· firewall:", "yes" if c.get("WebACLId") else "no", "· start page:", c.get("DefaultRootObject") or "-")
for e in (c.get("CustomErrorResponses") or {}).get("Items") or []: print("   error page:", e.get("ErrorCode"), "→", e.get("ResponsePagePath"))
def hide(code):
    out = []
    for ln in code.splitlines():
        if re.search(r"auth|basic|pass|user|cred|secret|expected|token", ln, re.I):
            ln = re.sub(r"""(["'`])(?!Basic \1|authorization\1|www-authenticate\1|Unauthorized\1)([^"'`]*)\1""", lambda m: m[1] + ("Basic realm…" if "realm" in m[2] else "••••") + m[1], ln)
        ln = re.sub(r"\b[A-Za-z0-9+/]{12,}={1,2}", "••••", ln)
        out.append("      " + ln)
    return "\n".join(out)
seen = set()
for b in [c["DefaultCacheBehavior"]] + ((c.get("CacheBehaviors") or {}).get("Items") or []):
    where = b.get("PathPattern", "every page")
    fs = (b.get("FunctionAssociations") or {}).get("Items") or []
    ls = (b.get("LambdaFunctionAssociations") or {}).get("Items") or []
    print(f"\n📍 {where}: " + (", ".join(f"{f['EventType']} = {f['FunctionARN'].rsplit('/', 1)[-1]}" for f in fs) or "no function") + "".join(f" · Lambda@Edge {x['LambdaFunctionARN'].split(':function:')[-1]}" for x in ls))
    for f in fs:
        n = f["FunctionARN"].rsplit("/", 1)[-1]
        if n in seen: continue
        seen.add(n)
        r = subprocess.run(["aws", "cloudfront", "get-function", "--name", n, "--stage", "LIVE", "/tmp/fn.js"], capture_output=True, text=True)
        print(f"   ━━━ {n} ━━━\n" + (hide(open("/tmp/fn.js").read()) if not r.returncode else "      ❌ " + r.stderr.strip()[-200:]))
PY
rm -f /tmp/cf.json /tmp/fn.js
echo; echo "✅ Nothing was changed. Send Claude everything above."
