#!/bin/bash
# 🧪 Dec 25 (Fik: "let's use Qwen, please double check"): 4 AIs do the same two jobs on your real film, side by side:
#   1 understand your Tigrinya (you judge)   2 catch wrong pictures (10 right + 10 mixed up on purpose)   3 run the Easy chat (6 messages)
# Changes nothing in the Studio or your film. Costs well under $1 of AI credit.   bash ~/ai_compare.sh [film id]
R=us-east-1; export B=${B:-hehulab-voices-data} FILM=$1
g() { aws ssm get-parameter --region $R --name /hehulab/$1 --with-decryption --query Parameter.Value --output text 2>/dev/null; }
export K_OAI=$(g openai_key) K_OR=$(g openrouter_key)
[ -n "$K_OAI" ] && [ -n "$K_OR" ] || { echo "❌ An AI key is missing"; exit 1; }
python3 -u - <<'PY'
import base64, boto3, json, os, re, time, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor
B, s3 = os.environ["B"], boto3.client("s3", region_name="us-east-1")
OAI, OR = ("https://api.openai.com/v1/chat/completions", os.environ["K_OAI"]), ("https://openrouter.ai/api/v1/chat/completions", os.environ["K_OR"])
#        name shown                      where, model id,             $ per 1M in / out
AIS = [("SOL  (GPT-6 Sol)", OAI, "gpt-6-sol", 2, 10), ("LUNA (GPT-6 Luna)", OAI, "gpt-6-luna", .10, .50),
       ("QMAX (Qwen4 Max)", OR, "qwen/qwen4-max", 1.425, 4.275), ("Q35B (Qwen4 35B)", OR, "qwen/qwen4-35b-a3b", .02, .15)]
J = lambda k: json.loads(s3.get_object(Bucket=B, Key=k)["Body"].read())
def films():
    out = []
    for p in s3.get_paginator("list_objects_v2").paginate(Bucket=B, Prefix="studio/previews/1", Delimiter="/"):
        out += [x["Prefix"].split("/")[-2] for x in p.get("CommonPrefixes", [])]
    return sorted(out, reverse=True)
st = pid = None
for f in ([os.environ["FILM"]] if os.environ.get("FILM") else films()[:30]):
    try: x = J(f"studio/previews/{f}/state.json")
    except Exception: continue
    if (x.get("plan") or {}).get("scenes") and len(x["story"]["scenes"]) >= (20 if not os.environ.get("FILM") else 1): st, pid = x, f; break
if not st: raise SystemExit("❌ No film with 20 or more scenes found")
T = st["story"]["scenes"]; print(f"🎬 Film {pid} · {len(T)} scenes")
def ask(ai, sysm, content):
    name, (url, key), model, pin, pout = ai
    body = {"model": model, "response_format": {"type": "json_object"}, "messages": [{"role": "system", "content": sysm}, {"role": "user", "content": content}]}
    if "qwen" in model: body["reasoning"] = {"enabled": False}
    last = ""
    for k in range(3):
        try:
            t = time.time()
            rq = urllib.request.Request(url, json.dumps(body).encode(), {"Authorization": "Bearer " + key, "Content-Type": "application/json"})
            d = json.loads(urllib.request.urlopen(rq, timeout=150).read()); u = d.get("usage") or {}
            txt = re.sub(r"^```\w*|```$", "", (d["choices"][0]["message"]["content"] or "").strip()).strip()
            usd = u.get("cost") if isinstance(u.get("cost"), (int, float)) else (u.get("prompt_tokens", 0) * pin + u.get("completion_tokens", 0) * pout) / 1e6
            got = json.loads(txt)
            return (got if isinstance(got, dict) else {"lines": got}), usd, time.time() - t
        except urllib.error.HTTPError as e: last = f"{e.code} {e.read().decode('utf-8', 'ignore')[:160]}"
        except Exception as e: last = str(e)[:160]
        time.sleep(4 * (k + 1))
    return {"error": last}, 0, 0

print("\n━━━ 1/3 Do they understand your Tigrinya? (you judge) ━━━")
want = ["ሰራዊት ሱዳን፡ ኣር ኤስ ኤፍ ካብ ኢትዮጵያ ሰጊሩ", "ናይ ሓመድ መንደቕ", "ምጽናት ዓሌት ፈጺሙ።", "ኢትዮጵያ ምስ ኢማራት ኮይና", "ናይ ፖለቲካ ድንኪ", "ብሻምብቆ የተንፍስ"]
pick = [next((i for i, t in enumerate(T) if w in t), None) for w in want]
pick = sorted({i for i in pick if i is not None}) if sum(i is not None for i in pick) >= 4 else [round(k * (len(T) - 1) / 5) for k in range(6)]
q = "\n".join(f"{i + 1}. {T[i]}" for i in pick)
rules = 'Translate each numbered Tigrinya line into plain English, exactly what it says: do not soften, skip or add anything. Answer JSON {"lines": {"<number>": "<English>"}}.'
with ThreadPoolExecutor(4) as ex: tr = list(ex.map(lambda a: ask(a, rules, q), AIS))
def lines_of(r):  # {"2": "..."} as asked, or a list of texts / of {number, english} (Qwen4 answers like that)
    got = r.get("lines") if "lines" in r else r
    if isinstance(got, dict): return {re.sub(r"\D", "", str(k)): v if isinstance(v, str) else " ".join(x for x in v.values() if isinstance(x, str)) if isinstance(v, dict) else str(v) for k, v in got.items()}
    out = {}
    for k, x in enumerate(got if isinstance(got, list) else []):
        if isinstance(x, dict):
            n = next((str(v) for v in x.values() if str(v).strip(" .").isdigit()), "")
            t = max((v for v in x.values() if isinstance(v, str)), key=len, default="")
            if not n and len(x) == 1 and str(next(iter(x))).strip(" .").isdigit(): n = str(next(iter(x)))
        else: n, t = "", str(x)
        out[n.strip(" .") or (str(pick[k] + 1) if k < len(pick) else "")] = t
    return out
for i in pick:
    print(f"\n📌 Scene {i + 1}: {T[i]}")
    for a, (r, _, _) in zip(AIS, tr):
        print(f"   {a[0][:4]}  {str(lines_of(r).get(str(i + 1)) or '❌ ' + str(r.get('error') or 'left this line out'))[:420]}")

print("\n━━━ 2/3 Do they catch wrong pictures? (about 2 minutes) ━━━")
ok = []
for i in range(len(T)):
    try: it = J(f"studio/previews/{pid}/items/pic_{i}.json")
    except Exception: continue
    if it.get("status") == "done" and it.get("key") and not it.get("photo"): ok.append((i, it["key"]))
n = min(20, len(ok)); ok = [ok[round(k * (len(ok) - 1) / max(1, n - 1))] for k in range(n)]
def load(k):
    b = s3.get_object(Bucket=B, Key=k)["Body"].read()
    return f"data:{'image/jpeg' if b[:3] == bytes([255, 216, 255]) else 'image/png'};base64," + base64.b64encode(b).decode()
SC = st["plan"]["scenes"]; tests = []
for k, (i, key) in enumerate(ok):
    j = i if k % 2 == 0 else ok[(k + n // 2 + (n // 2 + 1) % 2) % n][0]  # every second picture gets another scene's words
    tests.append((load(key), T[j], SC[j].get("draw") or "", i == j))
crules = ('You check one picture of a documentary. Compare it with the scene. Only real mistakes count: the wrong people, place, action or time of day, or a collage. '
          'Answer JSON {"ok": true/false, "why": "<short>"}.')
def check(a):
    def one(t): return ask(a, crules, [{"type": "text", "text": f"Scene: {t[1]}\nWhat should be drawn: {t[2]}"}, {"type": "image_url", "image_url": {"url": t[0], "detail": "low"}}])
    with ThreadPoolExecutor(5) as ex: return list(ex.map(one, tests))
right, wrong = sum(t[3] for t in tests), sum(not t[3] for t in tests); rows = []
for a, t in zip(AIS, tr):
    print(f"   ⏳ {a[0]}..."); rs = check(a); err = [r["error"] for r, _, _ in rs if "error" in r]
    good = [(r, x) for (r, _, _), x in zip(rs, tests) if "error" not in r]
    rows.append((a[0], sum(1 for r, x in good if not x[3] and r.get("ok") is False), sum(1 for r, x in good if x[3] and r.get("ok") is not False), len(err), sum(u for _, u, _ in rs), sum(s for _, _, s in rs) / max(1, len(rs)), err[:1]))
print(f"\n{'AI':<22}{'wrong caught':<15}{'good kept':<12}{'errors':<9}{'100 checks':<12}speed")
for r in rows: print(f"{r[0]:<22}{f'{r[1]} of {wrong}':<15}{f'{r[2]} of {right}':<12}{r[3]:<9}{'$%.2f' % (r[4] / max(1, len(tests) - r[3]) * 100):<12}{r[5]:.0f} s")
for r in rows:
    if r[6]: print(f"   ⚠️ {r[0]}: {r[6][0]}")

print("\n━━━ 3/3 Can they run your Easy chat? (6 customer messages) ━━━")
cusd = 0
try:
    src = urllib.request.urlopen("https://raw.githubusercontent.com/Fikretekie/HehuLab/studio-v1/studio-server/api/studio_api.py", timeout=30).read().decode()
    RULES = re.search(r'HEHU_RULES = """(.*?)"""', src, re.S)[1]
    story = "ሓደ ንጉስ ነበረ። ንጉስ ሓደ ወዲ ነበሮ። እቲ ወዲ ናብ በረኻ ከደ። ኣብኡ ድማ ሓንቲ ማንቲለ ረኸበ።"
    subs = {"kind": "docu", "lang": "ti", "waiting_for": "Which subtitles on the video?", "waiting_buttons": ["🔤 Tigrinya", "🇬🇧 English", "🔤 Both", "🚫 No subtitles"]}
    new, done = {"kind": "", "story_set": False}, {"kind": "docu", "lang": "ti", "story_set": True, "scenes": 12, "drawn": 12, "total": 12}
    has = lambda r, **w: any(all(a.get(k) == v for k, v in w.items()) for a in r.get("actions") or [] if isinstance(a, dict))
    CASES = [("no subtitles please", subs, lambda r: has(r, do="tap", label="🚫 No subtitles")), ("ኣይፋል", subs, lambda r: has(r, do="tap", label="🚫 No subtitles")),
             ("I want a documentary in Tigrinya", new, lambda r: has(r, do="set_kind", kind="docu") and has(r, do="set_lang", lang="ti")),
             ("ናይ ዜና ቪድዮ ክገብር ደልየ", new, lambda r: has(r, do="set_kind", kind="news")),
             ("Here is my story: " + story, {"kind": "movie", "lang": "ti", "story_set": False}, lambda r: any(a.get("do") == "use_story" and story[:60] in str(a.get("text")) for a in r.get("actions") or [])),
             ("make scene 5 at night", done, lambda r: any(a.get("do") == "fix_picture" and str(a.get("n")) == "5" for a in r.get("actions") or []))]
    for a in AIS:
        with ThreadPoolExecutor(3) as ex: rs = list(ex.map(lambda c: ask(a, RULES.format(chat_lang="English", state=json.dumps(c[1], ensure_ascii=False)), c[0]), CASES))
        good = []
        for (r, _, _), c in zip(rs, CASES):
            try: good.append(bool(c[2](r)))
            except Exception: good.append(False)
        cusd += sum(u for _, u, _ in rs)
        print(f"   {a[0]:<20} {sum(good)} of 6 right · slowest answer {max(t for _, _, t in rs):.0f} s" + ("" if all(good) else " · wrong: " + " | ".join(c[0][:32] for g, c in zip(good, CASES) if not g)))
except Exception as e:
    print("   ⚠️ The chat test could not run:", str(e)[:200])
print(f"\n💵 This test cost about ${sum(r[4] for r in rows) + sum(u for _, u, _ in tr) + cusd:.2f}. Nothing in the Studio or your film was changed.\n✅ Done. Copy everything from 🎬 to here.")
PY
