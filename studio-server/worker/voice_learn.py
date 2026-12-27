"""🎧 HehuLab — the listening lesson, step 1 (Fik, Dec 26: "let's start build learning"). Runs in /opt/tts on the GPU: python voice_learn.py job.json
job = {"out": "studio/jobs/<id>/out/", "keys": [the journalist's recordings], "lines": [film sentences], "voices": ["hana", "liban"], "film": worker's
documentary tune, "practice": [{"text", "audio" (a PERSON reading it), "words": [hard words in it]}], "reads": 6, "pairs": 20, "part": "all" | "old_brain"}
1. ⏱️ her pauses: how long the journalist stops (short breath, end of a sentence) and how fast she reads, and the same for our voice
2. 🎚️ the same film sentences read in different ways (film settings / test settings / test settings + her pauses / the brain of our tests) → blind
3. 🗣️ hard words (ደቂሱ, ቃል …): the voice reads each sentence several times, the listening AI scores every reading; it also hears the PERSON's recording:
   a word it does not even understand from a person is no lesson. Best and worst readings are kept (their speech tokens) for the training of step 2
4. 👂 the 20 pairs best / worst with the biggest difference → Fik listens blind: does the listening AI hear what he hears?
Nothing is trained or changed here. Printed: SAMPLE <key>, REPORT <json> (the answers are only in the report)."""
import json
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HARD = {"ቀ": "ቀ", "ቐ": "ቐ", "ጸ": "ጸ", "ጨ": "ጨ", "ጠ": "ጠ", "ዐ": "ዓ", "ሐ": "ሓ", "ኸ": "ኸ"}
row = lambda c: chr(0x1200 + (ord(c) - 0x1200) // 8 * 8) if 0x1200 <= ord(c) < 0x1358 else c


def two_kinds(sil):
    """Pauses in seconds → (short breath, end of a sentence): the middle of the two natural groups."""
    x = np.log(np.array([s for s in sil if 0.15 <= s <= 2.5]))
    if len(x) < 20:
        return None
    a, b = np.percentile(x, 25), np.percentile(x, 85)
    for _ in range(30):
        far = abs(x - a) > abs(x - b)
        if far.all() or not far.any():
            return None
        a, b = x[~far].mean(), x[far].mean()
    return round(float(np.exp(np.median(x[~far]))), 2), round(float(np.exp(np.median(x[far]))), 2)


def word_score(word, heard, pct):
    """How well one word was heard (0–100): the best matching place in what the listening AI wrote."""
    w, h = "".join(c for c in word if c not in "።፡፣?!.,"), "".join(str(heard).split())
    return max([pct(w, h[k:k + n]) for n in range(max(1, len(w) - 1), len(w) + 2) for k in range(max(1, len(h) - n + 1))] or [0])


def pick_pairs(rows, want):
    """The pairs with the clearest difference, at least 8 points, one per sentence."""
    good = [r for r in rows if r["best"]["score"] - r["worst"]["score"] >= 8]
    return sorted(good, key=lambda r: r["worst"]["score"] - r["best"]["score"])[:want]


def letters_report(rows):
    """Per hard letter: how well the voice and a person are understood."""
    out = {}
    for r in rows:
        for w in r["words"]:
            for c in {HARD[row(x)] for x in w["word"] if row(x) in HARD}:
                a = out.setdefault(c, {"voice": [], "person": []})
                a["voice"].append(w["voice"])
                if w.get("person") is not None:
                    a["person"].append(w["person"])
    return {c: {"voice": round(float(np.mean(a["voice"]))), "person": round(float(np.mean(a["person"]))) if a["person"] else None, "n": len(a["voice"])} for c, a in out.items()}


def main():
    import librosa
    import torch
    import voice_job as vj  # Chatterbox + the language brain + the listening AI, loaded once
    job = json.load(open(sys.argv[1]))
    SR, OUT, rnd = vj.S3GEN_SR, job["out"], random.Random(job.get("seed", job["out"]))
    tmp = Path(tempfile.mkdtemp(dir=str(vj.DATA)))

    def tell(msg, progress):
        """⏱️ Live progress for the window in CloudShell (the order's own status.json)."""
        vj.log(msg)
        try:
            key = OUT[:-len("out/")] + "status.json"
            st = json.loads(vj.s3.get_object(Bucket=vj.BUCKET, Key=key)["Body"].read())
            st.update(status="running", message=msg, progress=progress)
            vj.s3.put_object(Bucket=vj.BUCKET, Key=key, Body=json.dumps(st, ensure_ascii=False).encode(), ContentType="application/json")
        except Exception as e:
            vj.log(f"   (progress not saved: {str(e)[:80]})")

    def save(wav, name, speed=1.0):
        f = tmp / f"{name}.mp3"
        vj.mp3(wav, f, speed)
        vj.s3.upload_file(str(f), vj.BUCKET, OUT + f.name, ExtraArgs={"ContentType": "audio/mpeg"})
        print(f"SAMPLE {OUT}{f.name}", flush=True)
        return f.name

    def load(key, sr):
        src, dst = tmp / ("src" + Path(key).suffix), tmp / "src.wav"
        vj.s3.download_file(vj.BUCKET, key, str(src))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(sr), str(dst)], check=True)
        return librosa.load(str(dst), sr=sr)[0]

    def silences(w, sr):
        s = librosa.effects.split(w, top_db=35, frame_length=1024, hop_length=256)
        return [(b[0] - a[1]) / sr for a, b in zip(s, s[1:])], s

    def rate(w16):  # letters a second while speaking
        t = "".join(vj.proc.batch_decode(vj.asr(**vj.proc(audio=w16, sampling_rate=16000, return_tensors="pt").to(vj.dev)).logits.argmax(-1))[0].split())
        return len(t) / (len(w16) / 16000)

    rep = {"base": vj.BASE, "blind": {}, "voices": job["voices"]}
    text = " ".join(job["lines"])
    film, plain = job["film"], {"gap": job["film"].get("gap", 0.6), "comma": job["film"].get("comma", 0.25), "speed": 1.0}
    if job.get("part") == "old_brain":  # the brain our voice tests used, when the films use another one
        for v in job["voices"]:
            wav, sp, sc = vj.read_text(text, *vj.load_card(f"jb_story_{v}"), plain)
            rep["blind"][v] = {"brain": save(wav, f"x_{v}_{rnd.getrandbits(32):08x}", sp), "clear": round(float(np.mean(sc or [0])))}
        print("REPORT " + json.dumps(rep, ensure_ascii=False), flush=True)
        return
    # 1) ⏱️ her pauses and pace
    sil, speeds = [], []
    for n, key in enumerate(job["keys"]):
        tell(f"⏱️ Listening to the journalist: recording {n + 1} of {len(job['keys'])}", 8 + 12 * n // max(1, len(job["keys"])))
        try:
            w = load(key, 16000)[30 * 16000:-20 * 16000]
            q, spans = silences(w, 16000)
            sil += q
            for a, b in [x for x in spans if 2 <= (x[1] - x[0]) / 16000 <= 12][5:11]:
                speeds.append(rate(w[a:b]))
        except Exception as e:
            vj.log(f"   ⚠️ {Path(key).name}: {str(e)[:120]}")
    hers = two_kinds(sil)
    rep["her"] = {"breath": hers[0], "sentence": hers[1], "letters": round(float(np.median(speeds)), 1) if speeds else None, "pauses": len(sil)} if hers else None
    vj.log(f"⏱️ the journalist: {rep['her']}")
    # 2) 🎚️ the same sentences, read in different ways
    ways = {"film": film, "test": plain}
    ours, ours_rate = [], []
    for v in job["voices"]:
        tell(f"🎚️ {v} reads the film sentences in different ways", 22)
        card, b = vj.load_card(f"jb_story_{v}"), {}
        for name in ("film", "test", "her"):
            if name == "her":
                if not hers:
                    continue
                q = two_kinds_or(ours)
                r = float(np.median(ours_rate)) if ours_rate else None
                # the voice leaves some quiet of its own at the end of a part: only what is missing to HER pause is added
                ways["her"] = {**plain, "comma": round(min(0.6, max(0.05, plain["comma"] + hers[0] - q[0])), 2), "gap": round(min(1.3, max(0.2, plain["gap"] + hers[1] - q[1])), 2),
                               "speed": round(min(1.12, max(0.9, rep["her"]["letters"] / r)), 2) if r and rep["her"]["letters"] else 1.0}
                rep["her_tune"] = ways["her"]
            wav, sp, sc = vj.read_text(text, *card, ways[name])
            b[name] = save(wav, f"x_{v}_{rnd.getrandbits(32):08x}", sp)
            b[f"clear_{name}"] = round(float(np.mean(sc or [0])))
            if name == "test" and v == job["voices"][0]:
                w16 = librosa.resample(wav, orig_sr=SR, target_sr=16000)
                ours, spans = silences(w16, 16000)
                ours_rate = [rate(w16[a:c]) for a, c in spans if (c - a) / 16000 >= 1.5]
        rep["blind"][v] = b
        vj.log(f"🎚️ {v}: {b}")
    # 3) 🗣️ the hard words
    cond, ref, cfg, temp = vj.load_card(f"jb_story_{job['voices'][0]}")
    rows, keep = [], []
    for n, p in enumerate(job["practice"]):
        try:
            t = vj.breaths(vj.normalize(p["text"]))
            clean, tries, person = "".join(c for c in t if c not in "።፡፣?!.,\"“”"), [], None
            if p.get("audio"):
                h = vj.heard(load(p["audio"], SR))
                person = {w: word_score(w, h, vj.right_pct) for w in p["words"]}
            for _ in range(int(job.get("reads", 6))):
                ids = torch.tensor([vj.text_ids(t, "ti")] * 2, device=vj.dev)
                with torch.inference_mode():
                    st = vj.t3.inference(t3_cond=cond, text_tokens=ids, max_new_tokens=1000, temperature=min(1.0, temp + 0.1), cfg_weight=cfg,
                                         repetition_penalty=1.5, min_p=0.05, top_p=1.0)[0]
                    st = vj.drop_invalid_tokens(st).to(vj.dev)
                    wav = vj.s3gen.inference(speech_tokens=st, ref_dict=ref)[0].squeeze(0).float().cpu().numpy()
                h = vj.heard(wav)
                ws = {w: word_score(w, h, vj.right_pct) for w in p["words"]}
                sure = [ws[w] for w in p["words"] if person is None or person[w] >= 75]  # (only words it understands from a person count)
                whole = 40 if vj.too_long(wav, clean) or vj.too_short(wav, clean) else vj.right_pct(clean, h)
                score = 0.5 * whole + 0.5 * (float(np.mean(sure)) if sure else whole) - 8 * vj.cut_off(wav, clean) - 6 * (not vj.last_letter(clean, h))
                tries.append({"score": round(score, 1), "words": ws, "heard": h, "wav": wav, "tokens": st.tolist()})
            tries.sort(key=lambda x: -x["score"])
            r = {"text": p["text"], "best": tries[0], "worst": tries[-1],
                 "words": [{"word": w, "voice": round(float(np.mean([x["words"][w] for x in tries]))), "person": person and person[w]} for w in p["words"]]}
            rows.append(r)
            keep.append({"text": p["text"], "lang": "ti", "voice": job["voices"][0], "best": {k: tries[0][k] for k in ("score", "heard", "tokens")},
                         "worst": {k: tries[-1][k] for k in ("score", "heard", "tokens")}, "person": p.get("audio")})
        except Exception as e:
            vj.log(f"   ⚠️ {p['text'][:30]}: {str(e)[:160]}")
        if n % 5 == 4:
            tell(f"🗣️ {n + 1} of {len(job['practice'])} hard sentences practiced", 28 + 60 * (n + 1) // len(job["practice"]))
    if keep:
        vj.s3.put_object(Bucket=vj.BUCKET, Key="training/v4/practice/" + OUT.rstrip("/").split("/")[-2] + ".jsonl", ContentType="application/x-ndjson",
                         Body="\n".join(json.dumps(x, ensure_ascii=False) for x in keep).encode())
    rep["letters"], rep["sentences"] = letters_report(rows), len(rows)
    rep["words"] = sorted(({k: w[k] for k in ("word", "voice", "person")} for r in rows for w in r["words"]), key=lambda w: w["voice"])[:40]
    # 4) 👂 the blind pairs
    rep["pairs"] = []
    for k, r in enumerate(pick_pairs(rows, int(job.get("pairs", 20)))):
        first = rnd.random() < 0.5
        a, b = (r["best"], r["worst"]) if first else (r["worst"], r["best"])
        save(vj.polish(a["wav"]), f"p{k + 1:02d}_A")
        save(vj.polish(b["wav"]), f"p{k + 1:02d}_B")
        rep["pairs"].append({"n": k + 1, "text": r["text"], "ai": "A" if first else "B", "scores": [r["best"]["score"], r["worst"]["score"]]})
    print("REPORT " + json.dumps(rep, ensure_ascii=False), flush=True)


def two_kinds_or(sil):
    """Our own reading is short (few pauses): the two groups when there are enough, else a split in the middle."""
    k = two_kinds(sil)
    if k:
        return k
    x = sorted(s for s in sil if 0.15 <= s <= 2.5) or [0.25, 0.6]
    return float(np.median(x[:max(1, len(x) // 2)])), float(np.median(x[len(x) // 2:]))


if __name__ == "__main__":
    main()
