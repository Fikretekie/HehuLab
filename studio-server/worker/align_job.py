"""HehuLab — line up a reading with its text, sentence by sentence (runs in /opt/tts on the GPU).
  python align_job.py align_job.json
align_job = {"pairs": [{"name": "bahri_negash", "audio": ["news_reader/13 bahri negash.mp3"], "text": "…"}, …],
             "out": "training/v2/news_reader/", "only": "studio"}
How (Fik, Dec 10): our own Tigrinya listening AI (the CTC model in training/v1/asr_w2v) hears the whole reading;
"forced alignment" then finds where every letter of the known text is spoken, so each sentence gets its exact start
and end. Each sentence becomes a clip (24 kHz WAV); the listening AI checks every clip against its sentence and
gives it a score (100 = every letter heard). Writes clips/ + manifest.jsonl (audio, text, seconds, score, only).
Prints "PAIR <name> <sentences> <kept> <avg score>" per reading and "MANIFEST <key>" at the end.
"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

import boto3
import numpy as np
import soundfile as sf
import librosa
import torch
import torchaudio.functional as AF
from transformers import Wav2Vec2BertForCTC, Wav2Vec2BertProcessor

job = json.load(open(sys.argv[1]))
BUCKET = job.get("bucket", "hehulab-voices-data")
OUT = job.get("out", "training/v2/news_reader/")
MIN_SCORE = int(job.get("min_score", 60))
s3 = boto3.client("s3")
dev = "cuda" if torch.cuda.is_available() else "cpu"
TMP = Path(tempfile.mkdtemp())
SR, SR_OUT = 16000, 24000

asr_dir = TMP / "asr"
asr_dir.mkdir()
for o in s3.list_objects_v2(Bucket=BUCKET, Prefix="training/v1/asr_w2v/").get("Contents", []):
    s3.download_file(BUCKET, o["Key"], str(asr_dir / Path(o["Key"]).name))
proc = Wav2Vec2BertProcessor.from_pretrained(str(asr_dir))
asr = Wav2Vec2BertForCTC.from_pretrained(str(asr_dir)).to(dev).eval()
vocab = proc.tokenizer.get_vocab()
BLANK = proc.tokenizer.pad_token_id
SPACE = vocab.get("|", vocab.get(" "))
print(f"listening AI ready · {len(vocab)} letters", flush=True)


def load(keys):
    """One or more audio files (one reading in parts) -> one 16 kHz and one 24 kHz track."""
    parts = []
    for k in keys:
        src = TMP / ("a" + Path(k).suffix)
        s3.download_file(BUCKET, k, str(src))
        dst = TMP / "a.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(SR_OUT), str(dst)],
                       check=True)
        parts.append(sf.read(dst)[0].astype(np.float32))
    w24 = np.concatenate(parts)
    return librosa.resample(w24, orig_sr=SR_OUT, target_sr=SR), w24


def emissions(w16, chunk=20.0):
    """The listening AI's letter probabilities for the whole reading, 20 seconds at a time."""
    outs = []
    n = int(chunk * SR)
    for a in range(0, len(w16), n):
        piece = w16[a:a + n]
        if len(piece) < SR // 2:
            piece = np.pad(piece, (0, SR // 2 - len(piece)))
        inp = proc(audio=piece, sampling_rate=SR, return_tensors="pt").to(dev)
        with torch.no_grad():
            outs.append(torch.log_softmax(asr(**inp).logits[0].float(), dim=-1))
    return torch.cat(outs)


PUNCT = "።፡፣፤፥፦፧?!.,:;\"“”'()[]«»—–-…•√*#|/"


def sentences(text):
    text = re.sub(r"[ \t]+", " ", text)
    lines = [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("N.B.")]
    out = []
    for l in lines:
        out += [p.strip() for p in re.split(r"(?<=[።?!፧])\s*", l) if len(p.strip()) > 1]
    return out


def letters(s):
    """A sentence -> the listening AI's letter ids (unknown signs and punctuation are skipped)."""
    ids = []
    for ch in s:
        if ch in PUNCT:
            continue
        if ch.isspace():
            if SPACE is not None and ids and ids[-1] != SPACE:
                ids.append(SPACE)
        elif ch in vocab:
            ids.append(vocab[ch])
    while ids and ids[-1] == SPACE:
        ids.pop()
    return ids


def right_pct(a, b):
    a, b = "".join(a.split()), "".join(b.split())
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (ca != cb))
    return round(100 * (1 - min(1, d[len(b)] / max(1, len(a)))))


def heard(w16):
    inp = proc(audio=w16, sampling_rate=SR, return_tensors="pt").to(dev)
    with torch.no_grad():
        return proc.batch_decode(asr(**inp).logits.argmax(-1))[0]


manifest = []
for pair in job["pairs"]:
    name = pair["name"]
    try:
        w16, w24 = load(pair["audio"])
        sents = [s for s in sentences(pair["text"]) if letters(s)]
        ids, owner = [], []
        for i, s in enumerate(sents):
            li = letters(s)
            if ids and SPACE is not None:
                ids.append(SPACE); owner.append(-1)
            ids += li; owner += [i] * len(li)
        em = emissions(w16)
        if len(ids) >= em.shape[0]:
            raise RuntimeError("the text is longer than the audio (wrong pair?)")
        ali, _ = AF.forced_align(em.unsqueeze(0), torch.tensor([ids], dtype=torch.int32, device=em.device), blank=BLANK)
        spans = AF.merge_tokens(ali[0].cpu(), torch.zeros(ali.shape[1]), blank=BLANK)
        if len(spans) != len(ids):
            raise RuntimeError(f"alignment lost letters ({len(spans)} of {len(ids)})")
        sec_per_frame = len(w16) / SR / em.shape[0]
        first, last = {}, {}
        for k, sp in enumerate(spans):
            o = owner[k]
            if o < 0:
                continue
            first.setdefault(o, sp.start)
            last[o] = sp.end
        kept, scores = 0, []
        for i, s in enumerate(sents):
            if i not in first:
                continue
            a = max(0.0, first[i] * sec_per_frame - 0.15)
            b = min(len(w16) / SR, last[i] * sec_per_frame + 0.25)
            if b - a < 0.8 or b - a > 25:
                continue
            clip16 = w16[int(a * SR):int(b * SR)]
            score = right_pct("".join(c for c in s if c not in PUNCT), heard(clip16))
            scores.append(score)
            if score < MIN_SCORE:
                continue
            key = f"{OUT}clips/{name}_{i:04d}.wav"
            f = TMP / "c.wav"
            sf.write(f, w24[int(a * SR_OUT):int(b * SR_OUT)], SR_OUT)
            s3.upload_file(str(f), BUCKET, key, ExtraArgs={"ContentType": "audio/wav"})
            manifest.append({"audio": key, "text": s, "seconds": round(b - a, 2), "score": score, "reading": name,
                             "speaker": "news_reader", "lang": "ti", "only": job.get("only", "studio")})
            kept += 1
        avg = round(float(np.mean(scores))) if scores else 0
        print(f"PAIR {name} {len(sents)} {kept} {avg}", flush=True)
    except Exception as e:
        print(f"PAIRFAIL {name} {str(e)[:200]}", flush=True)

key = f"{OUT}manifest.jsonl"
s3.put_object(Bucket=BUCKET, Key=key, Body="\n".join(json.dumps(m, ensure_ascii=False) for m in manifest).encode(),
              ContentType="application/x-ndjson")
print(f"MANIFEST {key} {len(manifest)} {round(sum(m['seconds'] for m in manifest) / 60, 1)}", flush=True)
