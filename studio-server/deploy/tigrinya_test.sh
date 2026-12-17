#!/bin/bash
# 🧪 Tigrinya test (Dec 17): which AI understands Tigrinya better — OpenAI or Claude?
# Sends 10 hard Tigrinya sentences to OpenAI (key from SSM /hehulab/openai_key) and prints, for each one:
#   the Tigrinya · OpenAI's English · Claude's English (written by Claude BEFORE seeing OpenAI's answers).
# Fik (native speaker) judges which English is right. Costs about 1 cent. Reads only; changes nothing.
python3 - <<'PY'
import json, subprocess, urllib.request

KEY = subprocess.run(["aws", "ssm", "get-parameter", "--name", "/hehulab/openai_key", "--with-decryption",
                      "--query", "Parameter.Value", "--output", "text"], capture_output=True, text=True).stdout.strip()
if not KEY:
    raise SystemExit("⚠️ No OpenAI key in SSM /hehulab/openai_key — run openai_key.sh first.")

TESTS = [  # (Tigrinya, Claude's English)
    ("ሓርማዝ ብነዊሕ ኣፍንጫኡ ነታ ንእሽቶ ዑፍ ብጥንቃቐ ኣልዒሉ ናብ ጋብያኣ መለሳ።",
     "The elephant carefully lifted the little bird with his long trunk and put her back in her nest."),
    ("ሓረስቶት ዝናብ ስለ ዘይዘነመ ተሻቒሎም ኣለው።",
     "The farmers are worried because it has not rained."),
    ("ኣደይ ቡን ኣፍሊሓ ንጎረባብትና ዓደመቶም።",
     "My mother made coffee and invited our neighbours."),
    ("ማንቲለ ምስ ጎብየ ተቐዳዲማ ተሳዒራ።",
     "The hare raced the tortoise and lost."),
    ("ዝሓለፈ ኣይምለስን እዩ፡ ዝመጽእ ግን ኣብ ኢድካ እዩ።",
     "What is past does not come back, but what is coming is in your hands."),
    ("ሕጉስቲ እየ ምኽንያቱ ሓፍተይ ካብ ኣስመራ መጺኣ።",
     "I am happy (a woman speaking) because my sister has come from Asmara."),
    ("ቆልዑ ኣብ ቤት ትምህርቲ ፊደል ይመሃሩ ኣለው።",
     "The children are learning the alphabet (fidel) at school."),
    ("ሓንቲ ኢድ ኣየጣቕዕን።",
     "One hand cannot clap (proverb: we need each other)."),
    ("ጽባሕ ጸሓይ ቅድሚ ምዕራባ ናብ ገዛ ክንምለስ ኢና።",
     "Tomorrow we will come back home before the sun sets."),
    ("እታ ንእሽቶ ጓል ብጓሂ በኸየት፡ ኣቦኣ ግን ሓቚፉ ኣጸናንዓ።",
     "The little girl cried with sadness, but her father hugged and comforted her."),
]

def ask(path, body=None):
    req = urllib.request.Request("https://api.openai.com" + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())

have = {m["id"] for m in ask("/v1/models")["data"]}
model = next((m for m in ["gpt-5.6", "gpt-5.5", "gpt-5", "gpt-4.1", "gpt-4o"] if m in have), None)
if not model:
    model = sorted(m for m in have if m.startswith("gpt-") and "image" not in m and "audio" not in m)[-1]
print(f"🤖 OpenAI model used: {model}\n")

prompt = ("Translate each numbered Tigrinya (Eritrea) sentence into simple, natural English. "
          "Answer only with the numbered English lines, nothing else.\n\n"
          + "\n".join(f"{i + 1}. {t}" for i, (t, _) in enumerate(TESTS)))
out = ask("/v1/chat/completions", {"model": model, "messages": [{"role": "user", "content": prompt}]})
lines = [l.strip() for l in out["choices"][0]["message"]["content"].splitlines() if l.strip()]
oa = {}
for l in lines:
    n, _, rest = l.partition(".")
    if n.strip().isdigit():
        oa[int(n)] = rest.strip()

for i, (t, c) in enumerate(TESTS, 1):
    print(f"━━━ {i} ━━━")
    print(f"  ትግርኛ : {t}")
    print(f"  OpenAI: {oa.get(i, '(no answer)')}")
    print(f"  Claude: {c}\n")
print("✅ Done. For each number, which English is right: OpenAI, Claude, both, or neither?")
PY
