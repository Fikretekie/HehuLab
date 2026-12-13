"""📥 Bring a free speech dataset from Hugging Face into our training folder, and check it (Dec 13, 2026).

First use: Somali, skydheere/soomali-asr-dataset (CC BY 4.0: commercial use allowed WITH credit).
Run by the GPU worker (job kind "dataset"):  python dataset_job.py job.json
job.json: {"repo": "skydheere/soomali-asr-dataset", "lang": "so", "out": "training/v3/somali/",
           "credit": "Somali speech from skydheere/soomali-asr-dataset (CC BY 4.0)", "samples_to": "studio/jobs/<id>/out/"}

What it does:
1. downloads the dataset (needs HF_TOKEN in the environment for gated sets),
2. keeps clips of 1.5-15 seconds with text, no clipping, not silent (same rules as our Tigrinya training data),
3. saves them as 24 kHz mono WAV + manifest.jsonl in s3://BUCKET/<out>clips/ (every line keeps the credit + license),
4. prints a report: clips, hours, kept/left out and why, voices (speakers) if the set names them,
5. copies 3 sample clips into the job's out/ folder so the owner can listen.
Printed lines the worker reads: REPORT <json>, SAMPLE <s3 key>, MANIFEST <s3 key> <clips> <minutes>.
"""
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import boto3
import numpy as np
import soundfile as sf

job = json.loads(Path(sys.argv[1]).read_text())
BUCKET = os.environ.get("BUCKET", "hehulab-voices-data")
REPO, LANG, OUT = job["repo"], job.get("lang", "so"), job["out"].rstrip("/") + "/"
CREDIT = job.get("credit", f"{REPO} (CC BY 4.0)")
WORK = Path(job.get("work", "/opt/dlami/nvme/dataset")) / LANG
WORK.mkdir(parents=True, exist_ok=True)
s3 = boto3.client("s3")

from datasets import Audio, load_dataset  # installed by the worker before this runs

kw = {"token": os.environ.get("HF_TOKEN") or None}
if job.get("trust_remote_code"):
    kw["trust_remote_code"] = True  # e.g. google/fleurs (Swahili) is loaded by its own script
ds = load_dataset(REPO, job["config"], **kw) if job.get("config") else load_dataset(REPO, **kw)
splits = list(ds.keys())
print(f"splits: {splits}", flush=True)

def pick(cols, names):
    return next((c for c in names if c in cols), None)

rows, why = [], {"no text": 0, "too short": 0, "too long": 0, "clipped": 0, "silent": 0, "unreadable": 0}
speakers = set()
clips_dir = WORK / "clips"
clips_dir.mkdir(exist_ok=True)
n = 0
for split in splits:
    d = ds[split]
    cols = d.column_names
    acol = pick(cols, ["audio", "speech", "wav"])
    tcol = pick(cols, ([job["text_col"]] if job.get("text_col") else []) + ["sentence", "text", "transcription", "transcript", "normalized_text"])
    scol = pick(cols, ["speaker_id", "client_id", "speaker", "spk_id"])
    if not acol or not tcol:
        print(f"skip split {split}: columns {cols}", flush=True)
        continue
    d = d.cast_column(acol, Audio(sampling_rate=24000))
    for ex in d:
        text = str(ex.get(tcol) or "").strip()
        if not text:
            why["no text"] += 1
            continue
        try:
            a = np.asarray(ex[acol]["array"], dtype=np.float32)
        except Exception:
            why["unreadable"] += 1
            continue
        sec = len(a) / 24000
        if sec < 1.5:
            why["too short"] += 1
            continue
        if sec > 15:
            why["too long"] += 1
            continue
        peak = float(np.max(np.abs(a))) if len(a) else 0.0
        if peak < 0.02:
            why["silent"] += 1
            continue
        if float(np.mean(np.abs(a) > 0.999)) > 0.001:
            why["clipped"] += 1
            continue
        n += 1
        name = f"{LANG}_{n:06d}.wav"
        sf.write(clips_dir / name, a, 24000)
        spk = str(ex.get(scol)) if scol else ""
        if spk:
            speakers.add(spk)
        rows.append({"audio": f"{OUT}clips/{name}", "text": text, "lang": LANG, "seconds": round(sec, 2),
                     "speaker": spk, "source": REPO, "license": "CC BY 4.0", "credit": CREDIT, "split": split})

(WORK / "manifest.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
subprocess.run(["aws", "s3", "sync", str(clips_dir), f"s3://{BUCKET}/{OUT}clips/", "--only-show-errors"], check=True)
s3.upload_file(str(WORK / "manifest.jsonl"), BUCKET, f"{OUT}manifest.jsonl")
(WORK / "CREDITS.txt").write_text(CREDIT + "\nLicense: CC BY 4.0 — https://creativecommons.org/licenses/by/4.0/\n")
s3.upload_file(str(WORK / "CREDITS.txt"), BUCKET, f"{OUT}CREDITS.txt")

minutes = round(sum(r["seconds"] for r in rows) / 60, 1)
report = {"repo": REPO, "kept": len(rows), "minutes": minutes, "hours": round(minutes / 60, 1),
          "left_out": why, "speakers": len(speakers) or "not named in this set",
          "avg_seconds": round(minutes * 60 / max(1, len(rows)), 1)}
print("REPORT " + json.dumps(report, ensure_ascii=False), flush=True)

to = job.get("samples_to")
if to and rows:
    for i, r in enumerate([rows[0], rows[len(rows) // 2], rows[-1]], 1):
        key = f"{to}sample_{i}.wav"
        s3.copy_object(Bucket=BUCKET, CopySource={"Bucket": BUCKET, "Key": r["audio"]}, Key=key)
        print(f"SAMPLE {key} {r['text'][:80]}", flush=True)
print(f"MANIFEST {OUT}manifest.jsonl {len(rows)} {minutes}", flush=True)
