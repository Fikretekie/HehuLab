#!/bin/bash
# 📖 HehuLab Education library: copies the stories from HehuLab Voices into the kids' website (Reading + Writing).
# Run:  bash ~/education_library.sh            (only lines you checked ✓ — safe for kids)
#       bash ~/education_library.sh all        (also AI lines nobody checked yet — your choice)
# What it does, step by step (all printed on screen):
#   1. reads the AI-text stories from the hehulab-voices table
#   2. leaves out every story with political words (martyrs, revolution, Sawa, national service, war, front …)
#   3. puts "kids" stories on a grade shelf by how hard they are (Grade 1–5); everything else on the Grown-ups shelf
#   4. writes index.json + one file per story, keeps a copy in s3://hehulab-voices-data/education/library/
#      and puts them on staging.hehulab.org/data/library/ (nothing else on the site is touched)
set -e
MODE=${1:-checked}
BUCKET=hehulab-kids-staging-807954077262
CF=E3JRTINVL61F2X
OUT=/tmp/hehulab-library
rm -rf "$OUT" && mkdir -p "$OUT"
echo "📖 HehuLab Education library (mode: $MODE)"
echo "1. Reading the stories from Voices (about 1 minute)..."
MODE=$MODE OUT=$OUT python3 - <<'PY'
import boto3, collections, json, os, re
from boto3.dynamodb.conditions import Attr
MODE, OUT = os.environ["MODE"], os.environ["OUT"]
t = boto3.resource("dynamodb", region_name="us-east-1").Table("hehulab-voices")
rows, kw = [], {"FilterExpression": Attr("kind").eq("aitext")}
while True:
    r = t.scan(**kw)
    rows += r["Items"]
    if "LastEvaluatedKey" not in r:
        break
    kw["ExclusiveStartKey"] = r["LastEvaluatedKey"]
print(f"   ✓ {len(rows)} sentences")

# Political / war words (ሰውራ alone also means "she hid it", so only revolution phrases are listed) (Tigrinya, Amharic, Tigre spellings + English). A story with any of them is left out.
POLITICAL = ["ሰማእታት", "ስዉእ", "ስዉኣት", "ሰማዕታት", "ናይ ሰውራ", "ሰውራዊ", "ታሪኽ ሰውራ", "ስእልታት ሰውራ", "ሰውራ ኤርትራ", "ብረታዊ ቃልሲ", "ሳዋ", "ሃገራዊ ኣገልግሎት", "ብሄራዊ ኣገልግሎት", "ደርግ",
             "ግንባር", "ህግደፍ", "ህ.ግ.ደ.ፍ", "ህዝባዊ ግንባር", "ተጋዳላይ", "ተጋደልቲ", "ሓርነት", "ናጽነት", "ወራር", "ጸላኢ", "ውግእ",
             "ኲናት", "ኩናት", "ሰራዊት", "ሓይሊ ምክልኻል", "ፖለቲካ", "ፖለቲካዊ", "መንግስቲ", "መንግሥት", "ፕረዚደንት", "ሚኒስትሪ",
             "ሚኒስተር", "ጦርነት", "ሠራዊት", "ፓርቲ", "ሕገ መንግስቲ", "ጀብሃ", "ሻዕቢያ", "ግፍዒ", "ማእሰርቲ", "ቤት ማእሰርቲ",
             "martyr", "revolution", "national service", "sawa", "derg", "liberation", "independence day", "army", "war ",
             "soldier", "military", "president", "minister", "government", "political", "election", "popular front"]
# whole words only (ተሰውራ "she hid" is not ሰውራ "revolution"), with the usual prefixes/suffixes around them
_SEP = r"[\s፡።፣፤፥፦\"“”'(),.:;!?/-]"
_PRE = r"(?:ብ|ን|ካብ|ኣብ|ናብ|ከም|ምስ|ናይ|እቲ|ዝ|የ|በ|ለ|ከ|the |a )?"
_SUF = r"(?:ዊ|ዊት|ዊያን|ውያን|ና|ኡ|ታት|ን|ስ|ዶ|s)?"
_PATTERNS = [(w, re.compile(r"(?:^|" + _SEP + ")" + _PRE + re.escape(w.lower().strip()) + _SUF + r"(?=$|" + _SEP + ")"))
             for w in POLITICAL]


def political(text):
    return next((w for w, rx in _PATTERNS if rx.search(text)), None)


NAMES = {"ti": "Tigrinya", "am": "Amharic", "tig": "Tigre", "byn": "Bilen", "so": "Somali", "kun": "Kunama"}

stories = collections.defaultdict(list)
for it in rows:
    stories[str(it.get("storyId"))].append(it)

def checked(it):
    return bool(it.get("ready")) or it.get("englishBy") == "admin" or it.get("status") == "approved"

def source_of(src):
    m = re.match(r"haddas_eritra_(\d{2})(\d{2})(\d{4})", src or "")
    if m:
        return f"Haddas Ertra · {m.group(1)}.{m.group(2)}.{m.group(3)}"
    return "" if (src or "") in ("", "admin", "ai", "pool") else src

def shelf(cat, n, w):
    if cat != "kids":
        return "adult"
    if w <= 5.5 and n <= 15:
        return "k2"  # Grade 1
    if w <= 7:
        return "k3"  # Grade 2
    if w <= 9:
        return "k4"  # Grade 3
    if w <= 11:
        return "k5"  # Grade 4
    return "k6"      # Grade 5+

index, left_out, skipped, total_lines, unchecked = [], [], 0, 0, 0
for sid, items in stories.items():
    items.sort(key=lambda x: (int(x.get("storyPart") or 0), str(x.get("createdAt") or "")))
    title = str(items[0].get("storyTitle") or "").strip()
    cat = str(items[0].get("category") or "other")
    lang = str(items[0].get("lang") or "ti")
    if cat == "bible":
        continue
    blob = (title + " " + " ".join(str(i.get("text") or "") + " " + str(i.get("english") or "") for i in items)).lower()
    hit = political(blob)
    if hit:
        left_out.append((title, hit))
        continue
    lines = []
    for i in items:
        txt = str(i.get("text") or "").strip()
        if not txt:
            continue
        ok = checked(i)
        if not ok:
            unchecked += 1
            if MODE != "all":
                continue
        lines.append([txt, str(i.get("english") or "").strip(), 1 if ok else 0])
    if len(lines) < 4:
        skipped += 1
        continue
    total_lines += len(lines)
    words = sum(len(l[0].split()) for l in lines) / len(lines)
    src = source_of(str(items[0].get("source") or ""))
    sh = shelf(cat, len(lines), words)
    meta = {"id": sid, "title": title or "Story", "lang": lang, "langName": NAMES.get(lang, lang), "shelf": sh, "cat": cat,
            "lines": len(lines), "words": round(words, 1), "minutes": max(1, round(len(lines) * 8 / 60)),
            "english": sum(1 for l in lines if l[1]), "source": src}
    index.append(meta)
    json.dump({**meta, "text": lines}, open(f"{OUT}/{sid}.json", "w"), ensure_ascii=False)

index.sort(key=lambda m: (m["shelf"], m["words"]))
json.dump({"stories": index, "mode": MODE}, open(f"{OUT}/index.json", "w"), ensure_ascii=False)
print(f"2. Left out {len(left_out)} stories with political words, e.g.:")
for title, w in left_out[:12]:
    print(f"   🚫 {title[:55]}  ({w})")
print(f"   ({skipped} more had fewer than 4 {'checked ' if MODE != 'all' else ''}lines; {unchecked} AI lines are not checked yet"
      f"{' — left out' if MODE != 'all' else ' — included'})")
print(f"3. Shelves ({len(index)} stories, {total_lines} lines):")
SH = {"k2": "Grade 1", "k3": "Grade 2", "k4": "Grade 3", "k5": "Grade 4", "k6": "Grade 5+", "adult": "Grown-ups"}
cnt = collections.Counter((m["shelf"], m["langName"]) for m in index)
for (s, l), n in sorted(cnt.items()):
    print(f"   📚 {SH[s]:<10} {l:<9} {n:>4} stories")
PY
N=$(ls "$OUT" | wc -l)
[ "$N" -gt 1 ] || { echo "   STOP: no stories were written. Send Claude a screenshot."; exit 1; }
echo "4. Saving a copy and putting the library on staging ($N files)..."
aws s3 sync "$OUT/" s3://hehulab-voices-data/education/library/ --delete --only-show-errors
aws s3 sync "$OUT/" "s3://$BUCKET/data/library/" --delete --content-type "application/json; charset=utf-8" \
  --cache-control "max-age=300" --only-show-errors
aws cloudfront create-invalidation --distribution-id "$CF" --paths "/data/library/*" --query 'Invalidation.Id' --output text >/dev/null
rm -rf "$OUT"
echo
echo "✅ Done! Open https://staging.hehulab.org/app/read/ (press Ctrl + Shift + R once)."
