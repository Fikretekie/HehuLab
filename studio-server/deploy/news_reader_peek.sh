#!/bin/bash
# 👀 What is inside the news reader's Word file(s)? Prints when each file was uploaded and, for every short line
# (a possible title or separator), its number, style, bold and text — so Claude can see how articles are separated.
# Nothing is changed. Run: bash ~/news_reader_peek.sh
python3 -c "import docx" 2>/dev/null || pip3 install --quiet python-docx 2>/dev/null || true
python3 - <<'PY'
import boto3, io, docx
s3 = boto3.client("s3")
B = "hehulab-voices-data"
for pre in ("news_reader/", "text/"):
    for o in s3.list_objects_v2(Bucket=B, Prefix=pre).get("Contents", []):
        if not o["Key"].lower().endswith(".docx"):
            continue
        print(f"\n📄 {o['Key']} · uploaded {o['LastModified']:%Y-%m-%d %H:%M} UTC · {o['Size']} bytes")
        d = docx.Document(io.BytesIO(s3.get_object(Bucket=B, Key=o["Key"])["Body"].read()))
        ps = d.paragraphs
        print(f"   {len(ps)} paragraphs · {len(d.tables)} tables")
        for i, p in enumerate(ps):
            t = p.text.strip()
            xml = p._p.xml
            marks = ("BORDER " if "w:pBdr" in xml else "") + ("PAGEBREAK " if 'w:type="page"' in xml else "")
            if len(t.split()) <= 12 or "=" in t or marks:
                bold = "B" if any(r.bold for r in p.runs) else " "
                print(f"   {i:>4} [{p.style.name[:12]:<12}] {bold} {marks}{t[:70]!r}")
PY
echo "✅ Check done — nothing was changed."
