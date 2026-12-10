"""HehuLab Studio — make a new blended AI voice card (runs in the Chatterbox environment /opt/tts, on the GPU).
  python voice_card.py card_job.json
card_job = {"name": "news_blend", "base": "studio_same",
            "speakers": [{"name": "news reader", "weight": 0.35, "keys": ["news_reader/12 ….mp3", …]},
                         {"name": "Ruth", "weight": 0.25, "keys": ["raw/<user>/<rec>.webm", …]}, …],
            "sentences": ["…", …], "samples_prefix": "studio/voicecards/news_blend/"}
How the blend works (Fik, Dec 10): every speaker gives a "voice fingerprint" (the speaker embedding the AI
listens for, and the timbre vector the sound maker uses) from many clips; the fingerprints are mixed by the
weights. The speaking style (rhythm, how sentences start) comes from the biggest speaker's clean 10-second clip.
The result sounds like none of them alone. The settings (pace, feeling) are copied from the base card.
Then it reads the test sentences with the NEW card and with the base card, so they can be compared.
Prints "SAMPLE <s3 key>" for every test MP3 and "CARD <s3 key>" for the card.
"""
import json, random, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
import torch
import librosa

import voice_job as vj  # loads Chatterbox + our Tigrinya language base + the listening AI once

S3GEN_SR = vj.S3GEN_SR
S3_SR = 16000
job = json.load(open(sys.argv[1]))
random.seed(job.get("seed", 7))
TMP = Path(tempfile.mkdtemp(dir=str(vj.DATA)))


def load_audio(key):
    """Any audio (mp3, mpeg, webm…) -> mono float wav at 24 kHz, silence at the ends trimmed."""
    src = TMP / ("src" + Path(key).suffix)
    vj.s3.download_file(vj.BUCKET, key, str(src))
    dst = TMP / "clip.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(S3GEN_SR), str(dst)],
                   check=True)
    wav, _ = librosa.load(str(dst), sr=S3GEN_SR)
    src.unlink(missing_ok=True)
    return librosa.effects.trim(wav, top_db=35)[0]


def windows(wav, sec=10.0, skip=15.0, most=6):
    """Long readings (news files) -> several clean 10-second pieces (the first seconds — intro/music — are skipped)."""
    n, start = int(sec * S3GEN_SR), int(skip * S3GEN_SR) if len(wav) > 3 * skip * S3GEN_SR else 0
    out = []
    for a in range(start, len(wav) - n, n * 3):
        piece = wav[a:a + n]
        if np.sqrt(np.mean(piece ** 2)) > 0.01:  # not silent
            out.append(piece)
        if len(out) >= most:
            break
    return out


def speaker_prints(sp):
    """One speaker -> (speaker embedding for the AI, timbre vector for the sound maker, best 10-second clip)."""
    clips = []
    keys = list(sp["keys"])
    random.shuffle(keys)
    for k in keys:
        try:
            wav = load_audio(k)
        except Exception as e:
            vj.log(f"   ⚠️ {k}: {e}")
            continue
        if len(wav) > 40 * S3GEN_SR:
            clips += windows(wav)
        elif len(wav) > 1.5 * S3GEN_SR:
            clips.append(wav)
        if len(clips) >= 40:
            break
    if len(clips) < 3:
        raise RuntimeError(f"not enough clean audio for {sp['name']}")
    w16 = [librosa.resample(c, orig_sr=S3GEN_SR, target_sr=S3_SR) for c in clips]
    emb = torch.from_numpy(vj.ve.embeds_from_wavs(w16, sample_rate=S3_SR)).mean(0, keepdim=True)
    emb = emb / emb.norm(dim=-1, keepdim=True)
    xv = []
    for c in clips[:12]:
        xv.append(vj.s3gen.embed_ref(c[: 10 * S3GEN_SR], S3GEN_SR, device=vj.dev)["embedding"].detach().cpu())
    xvec = torch.stack(xv).mean(0)
    best = max(clips, key=lambda c: min(len(c), 10 * S3GEN_SR) * float(np.sqrt(np.mean(c ** 2))))
    vj.log(f"   🎙️ {sp['name']}: {len(clips)} clips · weight {sp['weight']:.0%}")
    return emb, xvec, best[: 10 * S3GEN_SR]


vj.log(f"🧪 Making the voice card “{job['name']}”")
total = sum(float(s["weight"]) for s in job["speakers"])
prints = [(float(s["weight"]) / total, *speaker_prints(s)) for s in job["speakers"]]
speaker_emb = sum(w * e for w, e, _, _ in prints)
speaker_emb = speaker_emb / speaker_emb.norm(dim=-1, keepdim=True)
xvec = sum(w * x for w, _, x, _ in prints)
lead = max(prints, key=lambda p: p[0])[3]  # the biggest speaker's clean clip sets the speaking style
ref = vj.s3gen.embed_ref(lead, S3GEN_SR, device=vj.dev)
ref["embedding"] = xvec.to(vj.dev)
lead16 = librosa.resample(lead, orig_sr=S3GEN_SR, target_sr=S3_SR)
plen = vj.t3.hp.speech_cond_prompt_len
prompt_tokens, _ = vj.s3tok.forward([lead16[: 6 * S3_SR]], max_len=plen)
prompt_tokens = torch.atleast_2d(prompt_tokens).cpu()

base_path = vj.DATA / "card_base.pt"
vj.s3.download_file(vj.BUCKET, f"{vj.CARDS}/{job.get('base', 'studio_same')}.pt", str(base_path))
base = torch.load(base_path, map_location="cpu")
card = {"voice": job["name"], "pitch": "normal", "speaker_emb": speaker_emb.cpu(), "prompt_tokens": prompt_tokens,
        "emotion": base["emotion"], "cfg": base["cfg"], "temperature": base["temperature"],
        "ref": {k: (v.detach().cpu() if torch.is_tensor(v) else v) for k, v in ref.items()},
        "blend": {s["name"]: round(float(s["weight"]) / total, 3) for s in job["speakers"]},
        "only": job.get("only", "")}
card_path = vj.DATA / f"card_{job['name']}.pt"
torch.save(card, card_path)
card_key = f"{vj.CARDS}/{job['name']}.pt"
vj.s3.upload_file(str(card_path), vj.BUCKET, card_key)
print(f"CARD {card_key}", flush=True)
vj.log("   ✅ card saved")

# 🔊 test sentences: the new card and the base card read the same lines, to compare
for name in (job["name"], job.get("base", "studio_same")):
    vj._cards.pop(name, None)
    cond, cref, cfg, temp = vj.load_card(name)
    pieces = []
    for s in job["sentences"]:
        w, heard, pct, tries = vj.say(vj.normalize(s), cond, cref, cfg, temp)
        vj.log(f"   {name}: {pct}% clear · {s[:40]}")
        pieces += [w, np.zeros(int(0.45 * S3GEN_SR), dtype=np.float32)]
    out = vj.OUT / f"sample_{name}.mp3"
    vj.mp3(np.concatenate(pieces), out)
    key = f"{job['samples_prefix']}sample_{name}.mp3"
    vj.s3.upload_file(str(out), vj.BUCKET, key, ExtraArgs={"ContentType": "audio/mpeg"})
    print(f"SAMPLE {key}", flush=True)
vj.log("✅ voice card done")
