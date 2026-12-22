"""🎙️ HehuLab — the journalist as our lead voice, step 2 (Fik, Dec 21): find her best STYLE clips.
Runs in the Chatterbox environment (/opt/tts) on the GPU:  python style_clips.py job.json
job = {"keys": ["news_reader/12 ….mp3", …], "out": "studio/jobs/<id>/out/", "per_style": 4,
       "lines": {"story": "...", "news": "...", "lively": "..."}}

What it does:
1. reads every recording (skips the first 30 s and last 20 s: intros, jingles, goodbyes),
2. learns HER voice from the whole collection (the voice fingerprint most pieces share),
3. cuts 10-second pieces and keeps only pieces that are clearly her (another speaker or loud music = left out),
4. measures each piece: how fast she talks, how much her voice goes up and down, how lively it is, pauses,
5. picks the best pieces for 📖 storytelling (calm, warm, more melody, pauses), 📰 news (steady, clear, even pace)
   and 📢 lively (energetic), at most one piece per recording per style so the choices differ,
6. for every chosen piece: saves HER piece (her_*.mp3) and the AI reading a test line IN THAT STYLE (ai_*.mp3).
Printed lines the worker reads: SAMPLE <s3 key>, REPORT <json>.
"""
import json, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
import torch
import librosa

import voice_job as vj  # Chatterbox + our Tigrinya language base + listening AI, loaded once

SR, S16 = vj.S3GEN_SR, 16000
job = json.load(open(sys.argv[1]))
TMP = Path(tempfile.mkdtemp(dir=str(vj.DATA)))
PIECE = 10.0


def load(key):
    src = TMP / ("src" + Path(key).suffix)
    vj.s3.download_file(vj.BUCKET, key, str(src))
    dst = TMP / "full.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(SR), str(dst)], check=True)
    wav, _ = librosa.load(str(dst), sr=SR)
    src.unlink(missing_ok=True)
    return wav


def pieces(wav):
    n = int(PIECE * SR)
    a, b = int(30 * SR), len(wav) - int(20 * SR)
    out = []
    for s in range(a, b - n, int(n * 1.5)):
        p = wav[s:s + n]
        if np.sqrt(np.mean(p ** 2)) > 0.01:
            out.append((s / SR, p))
    return out


def measure(p):
    """Speaking rate, melody, liveliness and pauses of one piece (simple, explainable numbers)."""
    w = librosa.resample(p, orig_sr=SR, target_sr=S16)
    hop = 160
    rms = librosa.feature.rms(y=w, hop_length=hop)[0]
    voiced = rms > max(0.01, np.percentile(rms, 30))
    pause = 1.0 - float(voiced.mean())
    onsets = librosa.onset.onset_detect(y=w, sr=S16, hop_length=hop, units="time")
    rate = len(onsets) / PIECE  # ≈ syllables per second
    f0 = librosa.yin(w, fmin=120, fmax=400, sr=S16, hop_length=hop)
    f0 = f0[(f0 > 125) & (f0 < 390)][: len(voiced)]
    melody = float(np.std(np.log(f0))) if len(f0) > 20 else 0.0  # how much the voice goes up and down
    lively = float(np.std(rms[voiced])) / (float(np.mean(rms[voiced])) + 1e-6) if voiced.any() else 0.0
    # music under the voice makes the "quiet" parts loud: skip those pieces
    floor = float(np.percentile(rms, 10)) / (float(np.percentile(rms, 90)) + 1e-6)
    return {"rate": rate, "melody": melody, "lively": lively, "pause": pause, "floor": floor}


keys = job["keys"]
vj.log(f"🎙️ Reading {len(keys)} recordings…")
allp = []  # (file, start, piece)
for k in keys:
    try:
        wav = load(k)
    except Exception as e:
        vj.log(f"   ⚠️ {k}: {e}")
        continue
    ps = pieces(wav)
    vj.log(f"   {Path(k).name[:50]}: {len(wav) / SR / 60:.1f} min · {len(ps)} pieces")
    allp += [(k, s, p) for s, p in ps]
if len(allp) < 10:
    raise SystemExit("not enough audio")

# 2+3. her voice = what most pieces share; keep the pieces close to it
emb = []
for c in range(0, len(allp), 48):  # in small batches (GPU memory)
    batch = [librosa.resample(p, orig_sr=SR, target_sr=S16) for _, _, p in allp[c:c + 48]]
    emb.append(np.asarray(vj.ve.embeds_from_wavs(batch, sample_rate=S16)))
emb = np.concatenate(emb)
emb /= np.linalg.norm(emb, axis=1, keepdims=True)
centre = emb.mean(0)
for _ in range(3):  # sharpen: forget the pieces that are not like the middle (guests, music)
    sim = emb @ (centre / np.linalg.norm(centre))
    centre = emb[sim >= np.percentile(sim, 40)].mean(0)
centre /= np.linalg.norm(centre)
sim = emb @ centre
cut = max(0.75, float(np.percentile(sim, 25)))
keep = [i for i in range(len(allp)) if sim[i] >= cut]
vj.log(f"   👤 her voice: {len(keep)} of {len(allp)} pieces are clearly her (other voices / music left out)")

rows = []
for i in keep:
    k, s, p = allp[i]
    m = measure(p)
    if m["floor"] > 0.35:  # music bed or noise under the voice
        continue
    rows.append({"i": i, "file": k, "at": s, "sim": float(sim[i]), **m})
if len(rows) < 6:
    raise SystemExit("too few clean pieces of her voice")
z = lambda key: (lambda v: (v - v.mean()) / (v.std() + 1e-6))(np.array([r[key] for r in rows]))
rate, mel, liv, pau, sm = z("rate"), z("melody"), z("lively"), z("pause"), z("sim")
score = {
    "story": -0.8 * rate + 1.0 * mel + 0.6 * pau + 0.2 * liv + 0.5 * sm,   # calm, warm, melody, breathing pauses
    "news": 0.5 * rate - 0.6 * np.abs(mel) - 0.6 * np.abs(pau) - 0.4 * np.abs(liv) + 0.8 * sm,  # steady, clear, even
    "lively": 0.6 * rate + 0.5 * mel + 1.0 * liv - 0.4 * pau + 0.4 * sm,  # energetic
}
lines = job.get("lines") or {}
per = int(job.get("per_style", 4))
report = {"pieces": len(allp), "her": len(keep), "clean": len(rows), "picked": {}}
used = set()
plen = vj.t3.hp.speech_cond_prompt_len
for style in ("story", "news", "lively"):
    order = np.argsort(-score[style])
    picked, files = [], set()
    for j in order:
        r = rows[j]
        if r["file"] in files or r["i"] in used:
            continue
        picked.append(r); files.add(r["file"]); used.add(r["i"])
        if len(picked) >= per:
            break
    report["picked"][style] = []
    for n, r in enumerate(picked, 1):
        p = allp[r["i"]][2]
        name = f"{style}_{n}"
        her = vj.OUT / f"her_{name}.mp3"
        vj.mp3(vj.polish(p), her)
        key = f"{job['out']}her_{name}.mp3"
        vj.s3.upload_file(str(her), vj.BUCKET, key, ExtraArgs={"ContentType": "audio/mpeg"})
        print(f"SAMPLE {key}", flush=True)
        # a style card made from THIS piece: her voice fingerprint + this piece's way of speaking
        p16 = librosa.resample(p, orig_sr=SR, target_sr=S16)
        tok, _ = vj.s3tok.forward([p16[: 6 * S16]], max_len=plen)
        spk = torch.from_numpy(centre).float().view(1, -1)
        cond = vj.T3Cond(speaker_emb=spk, cond_prompt_speech_tokens=torch.atleast_2d(tok),
                         emotion_adv=torch.ones(1, 1, 1) * {"story": 0.6, "news": 0.45, "lively": 0.75}[style]).to(device=vj.dev)
        ref = vj.s3gen.embed_ref(p, SR, device=vj.dev)
        cfg = {"story": 0.35, "news": 0.5, "lively": 0.4}[style]
        line = lines.get(style) or "ሰላም።"
        w, heard, pct, tries = vj.say(vj.normalize(line), cond, ref, cfg, 0.7)
        ai = vj.OUT / f"ai_{name}.mp3"
        vj.mp3(w, ai)
        key = f"{job['out']}ai_{name}.mp3"
        vj.s3.upload_file(str(ai), vj.BUCKET, key, ExtraArgs={"ContentType": "audio/mpeg"})
        print(f"SAMPLE {key}", flush=True)
        info = {"n": n, "file": Path(r["file"]).name, "at_min": round(r["at"] / 60, 1), "rate": round(r["rate"], 2),
                "melody": round(r["melody"], 3), "pause": round(r["pause"], 2), "clear_pct": pct}
        report["picked"][style].append(info)
        vj.log(f"   {style} {n}: {info['file'][:40]} at {info['at_min']} min · AI {pct}% clear")
print("REPORT " + json.dumps(report, ensure_ascii=False), flush=True)
vj.log("✅ style clips done")
