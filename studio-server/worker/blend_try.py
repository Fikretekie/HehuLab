"""🎙️ HehuLab — the journalist's NARRATION with a DIFFERENT girl's SOUND (Fik, Dec 21).
Runs in the Chatterbox environment (/opt/tts) on the GPU:  python blend_try.py job.json
job = {"style_keys": {"story1": "studio/jobs/<id>/out/her_story_1.mp3", "story2": "…her_story_2.mp3"},
       "girls": [{"name": "Ruth", "keys": [...]}, {"name": "Adiam", "keys": [...]}, {"name": "Aki", "keys": [...]}],
       "her_share": 0.3, "line": "…", "out": "studio/jobs/<id>/out/", "card_prefix": "jb_"}

How it works — our voice AI has two parts:
  • the WRITER of the speech (T3) decides the rhythm, pauses and melody = HOW it is told. It gets the journalist's
    storytelling clip, so the narration stays hers.
  • the SOUND MAKER (S3Gen) decides the colour of the voice = WHO it sounds like. It gets another girl's clip and a
    voice fingerprint that is mostly that girl (her_share of the journalist, e.g. 30%), so it sounds like a new person.
For every style clip × every girl (and a mix of all girls) it reads the same story line and SAVES a voice card,
so the one Fik picks can be switched on straight away (step 3). Prints SAMPLE <key>, CARD <name>, REPORT <json>.
"""
import json, os, random, subprocess, sys, tempfile
from pathlib import Path

import numpy as np
import torch
import librosa

if json.load(open(sys.argv[1])).get("brain_path"):  # 🧠 try the voices with the brain that was just trained (nothing is switched)
    os.environ["BASE"] = json.load(open(sys.argv[1]))["brain_path"]
import voice_job as vj

SR, S16 = vj.S3GEN_SR, 16000
job = json.load(open(sys.argv[1]))
random.seed(5)
TMP = Path(tempfile.mkdtemp(dir=str(vj.DATA)))


def ffclean(wav, chain):
    """🧽 Dec 23 (Fik: the men sound 'static'): clean a clip with ffmpeg filters (hum, hiss, harsh highs)."""
    a, b = TMP / "c_in.wav", TMP / "c_out.wav"
    import soundfile as sf
    sf.write(str(a), wav, SR)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(a), "-af", chain, str(b)], check=True)
    return librosa.load(str(b), sr=SR)[0].astype(np.float32)


REF_CLEAN = "highpass=f=70,lowpass=f=7000,afftdn=nf=-28"
OUT_POLISH = "highpass=f=70,afftdn=nf=-30,lowpass=f=9500,equalizer=f=3000:t=q:w=1:g=2"

HER = float(job.get("her_share", 0.3))


def load(key):
    src = TMP / ("src" + Path(key).suffix)
    vj.s3.download_file(vj.BUCKET, key, str(src))
    dst = TMP / "a.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(SR), str(dst)], check=True)
    wav, _ = librosa.load(str(dst), sr=SR)
    src.unlink(missing_ok=True)
    return librosa.effects.trim(wav, top_db=35)[0]


def prints(clips):
    """Clips -> (speaker fingerprint for the writer, sound fingerprint for the sound maker)."""
    w16 = [librosa.resample(c, orig_sr=SR, target_sr=S16) for c in clips]
    emb = torch.from_numpy(np.asarray(vj.ve.embeds_from_wavs(w16, sample_rate=S16))).float().mean(0, keepdim=True)
    emb = emb / emb.norm(dim=-1, keepdim=True)
    xv = torch.stack([vj.s3gen.embed_ref(c[: 10 * SR], SR, device=vj.dev)["embedding"].detach().cpu() for c in clips[:10]]).mean(0)
    return emb, xv


# 1. the journalist's style clips (from step 2) — her narration
styles = {}
for name, key in job["style_keys"].items():
    styles[name] = load(key)
    vj.log(f"📖 style {name}: {len(styles[name]) / SR:.1f} s")
her_emb, her_xv = prints(list(styles.values()))

# 2. every girl's sound
girls = []
for g in job["girls"]:
    keys = list(g["keys"]); random.shuffle(keys)
    clips = []
    for k in keys:
        try:
            w = load(k)
        except Exception as e:
            vj.log(f"   ⚠️ {k}: {e}"); continue
        if len(w) > 2 * SR:
            clips.append(w[: 12 * SR])
        if len(clips) >= 20:
            break
    if len(clips) < 3:
        vj.log(f"   ⚠️ {g['name']}: too few clips, skipped"); continue
    emb, xv = prints(clips)
    best = max(clips, key=lambda c: min(len(c), 10 * SR) * float(np.sqrt(np.mean(c ** 2))))[: 10 * SR]
    girls.append({"name": g["name"], "emb": emb, "xv": xv, "clip": best})
    vj.log(f"👩 {g['name']}: {len(clips)} clips")
# 👨 Dec 23 (Fik: "all of them sound like me"): free, open voice collections of strangers (CMU ARCTIC, free to use),
# so a new man can be mixed from people who are NOT us. job["open_voices"] = [{"name", "url"}] (a .tar.bz2 of wavs)
for ov in job.get("open_voices") or []:
    try:
        import tarfile, urllib.request
        tgz = TMP / f"{ov['name']}.tar.bz2"
        urllib.request.urlretrieve(ov["url"], str(tgz))
        with tarfile.open(tgz) as tf:
            wavs = [m for m in tf.getmembers() if m.name.endswith(".wav")]
            random.shuffle(wavs)
            clips = []
            for m in wavs[:60]:
                p = TMP / "ov.wav"
                p.write_bytes(tf.extractfile(m).read())
                w, _ = librosa.load(str(p), sr=SR)
                w = librosa.effects.trim(w, top_db=35)[0]
                if len(w) > 2 * SR:
                    clips.append(w[: 12 * SR].astype(np.float32))
                if len(clips) >= 20:
                    break
        tgz.unlink(missing_ok=True)
        if len(clips) >= 3:
            emb, xv = prints(clips)
            best = max(clips, key=lambda c: min(len(c), 10 * SR) * float(np.sqrt(np.mean(c ** 2))))[: 10 * SR]
            girls.append({"name": ov["name"], "emb": emb, "xv": xv, "clip": best})
            vj.log(f"👨 open voice {ov['name']}: {len(clips)} clips")
    except Exception as e:
        vj.log(f"   ⚠️ open voice {ov.get('name')}: {e}")
# 👨 Dec 23 (Fik: "75% is still me — find something better"): the VoicePrivacy method — a big, clean pool of MEN
# (LibriTTS-R, studio-restored, CC BY 4.0), keep the men FARTHEST from Fik/Tesfit, average a random set of them into a
# pseudo-speaker (a person who does not exist). job["pool"] = {"repo", "splits": [...], "far": 16}
POOL = []
if job.get("pool"):
    import io, soundfile as sf
    from huggingface_hub import HfApi, hf_hub_download
    try:
        import pyarrow.parquet as pq
    except ImportError:
        import shutil  # the voice program's Python is made by uv and has no pip → install with uv
        uv = shutil.which("uv") or next((p for p in ("/root/.local/bin/uv", "/usr/local/bin/uv", "/root/.cargo/bin/uv") if Path(p).exists()), None)
        cmd = [uv, "pip", "install", "-q", "--python", sys.executable, "pyarrow"] if uv else [sys.executable, "-m", "pip", "install", "-q", "pyarrow"]
        subprocess.run(cmd, check=True)
        import pyarrow.parquet as pq
    pj = job["pool"]
    files = [x for x in HfApi().list_repo_files(pj["repo"], repo_type="dataset")
             if x.endswith(".parquet") and any(f"/{sp}/" in x for sp in pj["splits"])]
    vj.log(f"👥 pool: {len(files)} files")
    keep_files = not pj.get("tidy")
    per = {}
    for fn in files:
        try:
            local = hf_hub_download(pj["repo"], fn, repo_type="dataset")
            t = pq.read_table(local, columns=["audio", "speaker_id"])
            if not keep_files:  # a big pool (about 8 GB): read, then away with it
                Path(local).resolve().unlink(missing_ok=True)
        except Exception as e:
            vj.log(f"   ⚠️ {fn}: {e}"); continue
        for au, spk_id in zip(t.column("audio").to_pylist(), t.column("speaker_id").to_pylist()):
            if len(per.setdefault(spk_id, [])) >= 6:
                continue
            try:
                w, r = sf.read(io.BytesIO(au["bytes"]), dtype="float32")
                if w.ndim > 1:
                    w = w.mean(1)
                if r != SR:
                    w = librosa.resample(w, orig_sr=r, target_sr=SR)
                w = librosa.effects.trim(w, top_db=35)[0]
                if len(w) > 3 * SR:
                    per[spk_id].append(w[: 12 * SR].astype(np.float32))
            except Exception:
                pass
    for spk_id, clips in per.items():
        if len(clips) < 3:
            continue
        f0 = float(np.median(librosa.yin(np.concatenate(clips[:2]), fmin=60, fmax=400, sr=SR)))
        if (f0 > 160) != (pj.get("sex") == "women") or f0 > 270:  # 👩 Dec 26: a pool of women (over 160 Hz), else men only; over 270 Hz = sounds like a child
            continue
        emb, xv = prints(clips)
        POOL.append({"name": f"pool{spk_id}", "emb": emb, "xv": xv, "clips": clips, "f0": f0})
    vj.log(f"👥 pool: {len(POOL)} {pj.get('sex') or 'men'}")
    if not POOL:
        raise SystemExit("the pool of strangers is empty")  # (never fall back to the people we know)
if not girls:
    raise SystemExit("no girl voices found")
# a mix of all girls (sounds like none of them alone)
mix_emb = sum(g["emb"] for g in girls) / len(girls)
mix_xv = sum(g["xv"] for g in girls) / len(girls)
girls.append({"name": "Mix", "emb": mix_emb / mix_emb.norm(dim=-1, keepdim=True), "xv": mix_xv, "clip": girls[0]["clip"]})
# 👩 Dec 21 (Fik: "two more girls, different pitch, completely separate, not like the family"): new invented women from
# the same 3-girl mix — each takes the SOUND from a different girl's clip moved to a different pitch, plus the mixed
# fingerprint, so she sounds like none of them.
if job.get("avoid_her"):  # 👩 Dec 26 (Fik: "I can tell this is Aki, this is Adiam, this is the journalist"): she counts as a person to stay away from too
    girls.append({"name": "Journalist", "emb": her_emb, "xv": her_xv, "clip": list(styles.values())[0]})
REAL = [g for g in girls if g["name"] != "Mix"]  # 🚫 Dec 23 (Fik's rule): the new voice must NOT sound like any of them


def likeness(w):
    """🚫 How much a voice sounds like each real person (voice-encoder similarity, 0–100)."""
    o16 = librosa.resample(np.asarray(w, dtype=np.float32).reshape(-1), orig_sr=SR, target_sr=S16).astype(np.float32)
    oe = torch.from_numpy(np.asarray(vj.ve.embeds_from_wavs([o16], sample_rate=S16))).float().mean(0, keepdim=True)
    oe = oe / oe.norm(dim=-1, keepdim=True)
    return {r["name"]: round(100 * float((oe * (r["emb"] / r["emb"].norm(dim=-1, keepdim=True))).sum())) for r in REAL}


def stranger_level(pool, people):
    """🚫 Dec 26 (Fik: "completely disappear"): how much do women who have NOTHING to do with our people score like them? A new voice may not score
    higher than 9 of 10 of these strangers. → 0–100, or None without a pool."""
    unit = lambda e: np.asarray(e, dtype=np.float64).reshape(-1) / (np.linalg.norm(np.asarray(e, dtype=np.float64)) + 1e-9)
    tops = [max(float(unit(p["emb"]) @ unit(r["emb"])) for r in people) for p in pool if people]
    return round(100 * float(np.percentile(tops, 90))) if len(tops) >= 5 else None


def far_pairs(pool, people, n, size=2):
    """👩 Dec 26, 2nd try: the first 9 women were AVERAGES of 4 strangers; an average is a "middle" voice, and a middle voice is a little like everybody.
    Now only `size` strangers per woman: the combination farthest from the people we know, nobody used twice, and not like the women already made."""
    from itertools import combinations
    unit = lambda e: np.asarray(e, dtype=np.float64).reshape(-1) / (np.linalg.norm(np.asarray(e, dtype=np.float64)) + 1e-9)
    ppl, vec = [unit(r["emb"]) for r in people], [unit(p["emb"]) for p in pool]
    idx = sorted(range(len(pool)), key=lambda i: max(float(vec[i] @ q) for q in ppl))[:40]
    combos = [(c, unit(sum(vec[i] for i in c))) for c in combinations(idx, size)]
    used, made, out = set(), [], []
    for _ in range(n):
        free = [(c, e) for c, e in combos if not used & set(c)]
        if not free:
            break
        c, e = min(free, key=lambda x: max(float(x[1] @ q) for q in ppl) + 0.3 * max([float(x[1] @ m) for m in made] or [0]))
        used |= set(c); made.append(e); out.append([pool[i] for i in c])
    return out


# 📏 Dec 23: measure voices Fik already approved (e.g. Hana vs Ruth/Adiam/Aki) — so we know what "a new person" scores
calib = []
for name, key in (job.get("calibrate") or {}).items():
    try:
        calib.append({"name": name, "like": likeness(load(key))})
    except Exception as e:
        vj.log(f"   ⚠️ calibrate {name}: {e}")
def hertz(w):
    """How high a voice speaks (middle pitch)."""
    f = librosa.yin(np.asarray(w, dtype=np.float32), fmin=60, fmax=400, sr=SR)
    loud = librosa.feature.rms(y=np.asarray(w, dtype=np.float32), frame_length=2048, hop_length=512)[0]
    n = min(len(f), len(loud))
    return round(float(np.median(f[:n][loud[:n] > 0.3 * loud.max()])))


if job.get("own_melody"):  # 👩 Dec 27 (Fik: "the journalist is still there"): her SOUND was out, but every voice began by copying the MELODY of her recording
    # (Liban's rhythm came from her too). Now each voice keeps its sound and begins from the speech of its OWN strangers, then follows its own Tigrinya reading.
    plen, rep, line = vj.t3.hp.speech_cond_prompt_len, {"tries": [], "calib": calib, "melody": True}, vj.normalize(job["line"])
    line2 = vj.normalize(job["line2"])
    cond_of = lambda cd, tok: vj.T3Cond(speaker_emb=cd["speaker_emb"], cond_prompt_speech_tokens=torch.atleast_2d(tok).cpu(), emotion_adv=torch.ones(1, 1, 1) * 0.6).to(device=vj.dev)
    for o in job["own_melody"]:
        p = TMP / "card.pt"
        vj.s3.download_file(vj.BUCKET, f"{vj.CARDS}/{o['card']}.pt", str(p))
        cd = torch.load(p, map_location="cpu", weights_only=False)
        ref = {k: (x.to(vj.dev) if torch.is_tensor(x) else x) for k, x in cd["ref"].items()}
        if o.get("up"):  # 👩 Dec 27 (Fik: "women, but they sound a bit like a man"): the same person with a smaller throat. ONE clean step (played a little faster = higher
            # and brighter, like Ayana), on the voice's own clear reading; the fingerprint comes from the changed clip, or it would pull her back
            clip = librosa.resample(load(o["clip"]), orig_sr=SR, target_sr=int(SR / float(o["up"])))[: 10 * SR]
            clip = (clip / (np.max(np.abs(clip)) + 1e-6) * 0.9).astype(np.float32)
            emb, xv = prints([clip])
            ref = vj.s3gen.embed_ref(clip, SR, device=vj.dev)
            ref["embedding"] = xv.to(vj.dev)
            cd = {**cd, "speaker_emb": emb, "ref": {k: (x.detach().cpu() if torch.is_tensor(x) else x) for k, x in ref.items()}}
        start, best = cd["ref"]["prompt_token"][:, :plen].round().long(), None  # the strangers' own speech, inside the voice's sound clip (saved as 12.0: the reader wants 12)
        if o.get("up"):
            start = cd["prompt_tokens"]  # (her own way of reading stays)
        want = 0
        if o.get("tempo"):  # 🎵 Dec 27 (Fik: "18 is good, but the earlier one is better in speed and rhythm"): her sound stays, the way of reading comes from that other voice
            p3 = TMP / "tempo.pt"
            vj.s3.download_file(vj.BUCKET, f"{vj.CARDS}/{o['tempo']['card']}.pt", str(p3))
            start, want = torch.load(p3, map_location="cpu", weights_only=False)["prompt_tokens"], len(load(o["tempo"]["clip"]))
        for take in range(int(job.get("takes", 3))):
            torch.manual_seed(100 + take)
            own = start
            if not want:
                w, _, _, _ = vj.say(line, cond_of(cd, start), ref, 0.35, 0.7)
                own, _ = vj.s3tok.forward([librosa.resample(np.asarray(w, dtype=np.float32), orig_sr=SR, target_sr=S16)[: 6 * S16]], max_len=plen)
            c = cond_of(cd, own)
            a, _, p1, _ = vj.say(line, c, ref, 0.35, 0.7)
            b, _, p2, _ = vj.say(line2, c, ref, 0.35, 0.7)
            w = np.concatenate([a, np.zeros(int(0.59 * SR), dtype=np.float32), b])
            like, pct = likeness(w), round((p1 + p2) / 2)
            rank = (max(like.values()) if o.get("up") else like.get("Journalist", 0)) + max(0, 92 - pct)  # far from her, but never a badly read one
            if want:  # (the take whose length is nearest to the reading he liked)
                rank = max(0, 92 - pct) + 100 * abs(len(w) / want - 1)
            if best is None or rank < best[0]:
                best = (rank, w, torch.atleast_2d(own).cpu(), pct, like)
        name, out = o.get("save_as") or f"{o['card']}_own", vj.OUT / f"own_{o['tag']}.mp3"
        vj.mp3(best[1], out)
        vj.s3.upload_file(str(out), vj.BUCKET, f"{job['out']}own_{o['tag']}.mp3", ExtraArgs={"ContentType": "audio/mpeg"})
        print(f"SAMPLE {job['out']}own_{o['tag']}.mp3", flush=True)
        cp = vj.DATA / f"card_{name}.pt"
        torch.save({**cd, "voice": name, "prompt_tokens": best[2]}, cp)
        vj.s3.upload_file(str(cp), vj.BUCKET, f"{vj.CARDS}/{name}.pt")
        print(f"CARD {name}", flush=True)
        rep["tries"].append({"name": o["tag"], "card": name, "clear_pct": best[3], "like": best[4], "hz": hertz(best[1]), "sec": round(len(best[1]) / SR, 1), "want": round(want / SR, 1)})
        vj.log(f"   {o['tag']}: {best[3]}% clear")
    print("REPORT " + json.dumps(rep, ensure_ascii=False), flush=True)
    vj.log("✅ own melodies done")
    sys.exit(0)
if job.get("variants"):
    by = {g["name"]: g for g in girls}
    made, PAIRS = [], {}
    for grp in {tuple(v["pair"]) for v in job["variants"] if v.get("pair")}:  # 👩 2 strangers per woman, chosen together per pitch group
        group = [p for p in POOL if grp[0] <= p["f0"] < grp[1]]
        PAIRS[grp] = far_pairs(group, REAL, sum(tuple(v.get("pair") or ()) == grp for v in job["variants"]))
        vj.log(f"   👩 pitch {grp[0]} to {grp[1]}: {len(group)} strangers, {len(PAIRS[grp])} new women")
    for v in job["variants"]:
        if v.get("pair") or v.get("control"):
            if v.get("control"):  # 📏 one ordinary stranger alone, through the same machine and the same line: the fair ruler. Never shown, never a voice of ours
                pick = [sorted(POOL, key=lambda p: p["f0"])[int(len(POOL) * float(v["control"]))]]
            else:
                if not PAIRS[tuple(v["pair"])]:
                    vj.log(f"   ⚠️ {v['tag']}: no strangers left in this pitch group"); continue
                pick = PAIRS[tuple(v["pair"])].pop(0)
            e = sum(p["emb"] for p in pick) / len(pick)
            parts = [p["clips"][k % len(p["clips"])][int(0.3 * SR): int(2.8 * SR)] for k in range(4) for p in pick]
            fade = int(0.12 * SR); src_clip = parts[0]
            for p in parts[1:]:
                wv = np.linspace(0, 1, fade)
                src_clip = np.concatenate([src_clip[:-fade], src_clip[-fade:] * (1 - wv) + p[:fade] * wv, p[fade:]])
            clip = (src_clip[: 10 * SR] / (np.max(np.abs(src_clip)) + 1e-6) * 0.9).astype(np.float32)
            made.append({"name": v["tag"], "emb": e / e.norm(dim=-1, keepdim=True), "xv": sum(p["xv"] for p in pick) / len(pick), "clip": clip,
                         "share": 0.0, "rhythm": v.get("rhythm"), "control": bool(v.get("control"))})
            continue
        if v.get("pseudo") and POOL:  # 👨 a person who does not exist: the men farthest from the real people, averaged
            avoid = [g for g in girls if g["name"] in v["pseudo"].get("avoid", [])]
            def near(p):
                return max(float((p["emb"] * (a["emb"] / a["emb"].norm(dim=-1, keepdim=True))).sum()) for a in avoid) if avoid else 0
            lo, hi = v["pseudo"].get("f0") or (0, 999)  # 👩 each new woman from her own pitch group, so the three are different from each other
            group = [p for p in POOL if lo <= p["f0"] < hi]
            group = group if len(group) >= 4 else sorted(POOL, key=lambda p: abs(p["f0"] - (lo + hi) / 2))[:8]
            far = sorted(group, key=near)[: int(v["pseudo"].get("far", 16))]
            rnd = random.Random(int(v["pseudo"].get("seed", 1)))
            pick = rnd.sample(far, min(int(v["pseudo"].get("take", 8)), len(far)))
            e = sum(p["emb"] for p in pick) / len(pick)
            parts = [p["clips"][k % len(p["clips"])][: int(1.25 * SR)] for k in range(2) for p in pick]
            fade = int(0.12 * SR); src_clip = parts[0]
            for p in parts[1:]:
                wv = np.linspace(0, 1, fade)
                src_clip = np.concatenate([src_clip[:-fade], src_clip[-fade:] * (1 - wv) + p[:fade] * wv, p[fade:]])
            clip = (src_clip[: 10 * SR] / (np.max(np.abs(src_clip)) + 1e-6) * 0.9).astype(np.float32)
            vj.log(f"   👨 {v['tag']}: {len(pick)} strangers far away (closest to the real people: {max(near(p) for p in pick):.2f})")
            made.append({"name": v["tag"], "emb": e / e.norm(dim=-1, keepdim=True), "xv": sum(p["xv"] for p in pick) / len(pick),
                         "clip": clip, "share": v.get("share", 0.0 if job.get("own_prompt") else 0.0001), "polish": v.get("polish")})
            continue
        if v.get("blend_clip"):  # 🧩 Dec 21 (girl 3 still sounded like Adiam): a sound clip made of SHORT pieces of
            # every girl (so no single girl's voice colour leads) …
            parts = []
            use = [g for g in girls if g["name"] != "Mix" and (not v.get("only") or g["name"] in v["only"])]  # 👨 only: these speakers
            piece = max(1.5, min(2.5, 10.0 / max(1, len(use))))  # every chosen speaker is in the 10-second sample
            for k in range(4):
                for g in use:
                    c = g["clip"]
                    a0 = int((k * piece % max(0.1, len(c) / SR - piece)) * SR)
                    parts.append(c[a0:a0 + int(piece * SR)])
            # soft joins (0.15 s crossfade) — hard cuts made try 2 sound less clear
            fade = int(0.15 * SR); src_clip = parts[0]
            for p in parts[1:]:
                if len(p) <= fade or len(src_clip) <= fade:
                    src_clip = np.concatenate([src_clip, p]); continue
                w = np.linspace(0, 1, fade)
                src_clip = np.concatenate([src_clip[:-fade], src_clip[-fade:] * (1 - w) + p[:fade] * w, p[fade:]])
            src_clip = src_clip[: 10 * SR]
        else:
            src_clip = (by.get(v.get("clip_from", "Ruth")) or girls[0])["clip"]
        # … then a new "throat size" (formant shift): play it faster/slower (moves pitch AND voice colour), then put the
        # pitch back → the same melody from a differently sized voice = a different person
        f = float(v.get("formant", 1.0))
        if abs(f - 1.0) > 0.001:
            src_clip = librosa.resample(src_clip, orig_sr=SR, target_sr=int(SR / f))  # f>1: smaller throat (brighter)
            src_clip = librosa.effects.pitch_shift(src_clip, sr=SR, n_steps=-12 * np.log2(f))
        # 🎚️ try 3 (Fik: "make 2 deep, 3 thin, and clear like 1"): `throat` = ONE clean step (play slower = deeper
        # + bigger voice, faster = thinner + smaller voice). No phase-vocoder pitch tricks → stays clear.
        t = float(v.get("throat", 1.0))
        if abs(t - 1.0) > 0.001:
            src_clip = librosa.resample(src_clip, orig_sr=SR, target_sr=int(SR / t))
        sh = float(v.get("shift", 0))
        if abs(sh) > 0.01 and v.get("ref_clean"):  # 🧽 finer pitch change (bigger windows, best resampling) = less "static"
            try:
                clip = librosa.effects.pitch_shift(src_clip, sr=SR, n_steps=sh, n_fft=4096, hop_length=256, res_type="soxr_vhq")
            except TypeError:
                clip = librosa.effects.pitch_shift(src_clip, sr=SR, n_steps=sh)
        else:
            clip = librosa.effects.pitch_shift(src_clip, sr=SR, n_steps=sh) if abs(sh) > 0.01 else src_clip
        clip = (clip / (np.max(np.abs(clip)) + 1e-6) * 0.9).astype(np.float32)  # (float32: the voice encoder refuses float64)
        if v.get("ref_clean"):
            clip = ffclean(clip, REF_CLEAN)
        if v.get("own_print"):  # 👨 Dec 22 (Fik: "turn Hana into a man"): the fingerprint comes from the CHANGED clip itself
            # (a girls' fingerprint would pull the sound back to a woman)
            c16 = librosa.resample(clip, orig_sr=SR, target_sr=S16).astype(np.float32)
            own_emb = torch.from_numpy(np.asarray(vj.ve.embeds_from_wavs([c16], sample_rate=S16))).float().mean(0, keepdim=True)
            own_xv = vj.s3gen.embed_ref(clip[: 10 * SR], SR, device=vj.dev)["embedding"].detach().cpu()
            made.append({"name": v["tag"], "emb": own_emb, "xv": own_xv, "clip": clip, "share": v.get("share", 0.0001), "polish": v.get("polish")})
            continue
        if v.get("only"):  # 👨 the fingerprint of the chosen speakers only (not of everyone)
            sel = [g for g in girls if g["name"] in v["only"]] or girls
            e = sum(g["emb"] for g in sel) / len(sel)
            made.append({"name": v["tag"], "emb": e / e.norm(dim=-1, keepdim=True), "xv": sum(g["xv"] for g in sel) / len(sel),
                         "clip": clip, "share": v.get("share"), "polish": v.get("polish")})
            continue
        made.append({"name": v["tag"], "emb": by["Mix"]["emb"], "xv": mix_xv, "clip": clip, "share": v.get("share")})
    girls = made

plen = vj.t3.hp.speech_cond_prompt_len
report = {"her_share": HER, "tries": [], "calib": calib, "stranger": stranger_level(POOL, REAL)}
line = job["line"]
for sname, sclip in [(k, v) for k, v in styles.items() if k in (job.get("only_styles") or styles)]:
    p16 = librosa.resample(sclip, orig_sr=SR, target_sr=S16)
    tok, _ = vj.s3tok.forward([p16[: 6 * S16]], max_len=plen)
    tok = torch.atleast_2d(tok).cpu()
    for g in girls:
        HER = float(g["share"]) if g.get("share") is not None else float(job.get("her_share", 0.3))
        spk = HER * her_emb + (1 - HER) * g["emb"]
        spk = spk / spk.norm(dim=-1, keepdim=True)
        ref = vj.s3gen.embed_ref(g["clip"], SR, device=vj.dev)  # the SOUND comes from the girl's clip…
        ref["embedding"] = (HER * her_xv + (1 - HER) * g["xv"]).to(vj.dev)  # …and a fingerprint that is mostly her
        cond = vj.T3Cond(speaker_emb=spk, cond_prompt_speech_tokens=tok,
                         emotion_adv=torch.ones(1, 1, 1) * 0.6).to(device=vj.dev)  # the RHYTHM comes from the journalist
        if g.get("rhythm"):  # 🎵 the rhythm comes from one of our men (a stranger too) instead of the journalist's own recording
            rt, _ = vj.s3tok.forward([librosa.resample(load(g["rhythm"]), orig_sr=SR, target_sr=S16)[: 6 * S16]], max_len=plen)
            cond = vj.T3Cond(speaker_emb=spk, cond_prompt_speech_tokens=torch.atleast_2d(rt).cpu(), emotion_adv=torch.ones(1, 1, 1) * 0.6).to(device=vj.dev)
        w, heard, pct, tries = vj.say(vj.normalize(line), cond, ref, 0.35, 0.7)
        own = tok
        if job.get("own_prompt"):  # 👩 the journalist's recording leaves the voice card: from now on the new woman follows her OWN reading (same rhythm)
            p2, _ = vj.s3tok.forward([librosa.resample(np.asarray(w, dtype=np.float32), orig_sr=SR, target_sr=S16)[: 6 * S16]], max_len=plen)
            own = torch.atleast_2d(p2).cpu()
            cond = vj.T3Cond(speaker_emb=spk, cond_prompt_speech_tokens=own, emotion_adv=torch.ones(1, 1, 1) * 0.6).to(device=vj.dev)
            w, heard, pct, tries = vj.say(vj.normalize(line), cond, ref, 0.35, 0.7)
        if g.get("control"):
            report.setdefault("controls", []).append({"name": g["name"], "clear_pct": pct, "like": likeness(w)})
            vj.log(f"   📏 {g['name']}: measured"); continue
        tag = f"{sname}_{g['name'].lower()}"
        out = vj.OUT / f"blend_{tag}.mp3"
        vj.mp3(w, out)
        key = f"{job['out']}blend_{tag}.mp3"
        vj.s3.upload_file(str(out), vj.BUCKET, key, ExtraArgs={"ContentType": "audio/mpeg"})
        print(f"SAMPLE {key}", flush=True)
        if g.get("polish"):  # 🧽 the same voice, cleaned after it was made (we hear what the clean-up adds)
            pol = vj.OUT / f"blend_{tag}_polish.mp3"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out), "-af", OUT_POLISH, "-b:a", "128k", str(pol)], check=True)
            vj.s3.upload_file(str(pol), vj.BUCKET, f"{job['out']}blend_{tag}_polish.mp3", ExtraArgs={"ContentType": "audio/mpeg"})
            print(f"SAMPLE {job['out']}blend_{tag}_polish.mp3", flush=True)
        # the voice card, ready for step 3 (not shown to customers until Fik switches it on)
        cname = f"{job.get('card_prefix', 'jb_')}{tag}"
        card = {"voice": cname, "pitch": "normal", "speaker_emb": spk.cpu(), "prompt_tokens": own, "emotion": 0.6,
                "cfg": 0.35, "temperature": 0.7, "ref": {k: (v.detach().cpu() if torch.is_tensor(v) else v) for k, v in ref.items()},
                "blend": {"journalist (style)": HER, g["name"]: round(1 - HER, 2)}, "only": "studio"}
        cp = vj.DATA / f"card_{cname}.pt"
        torch.save(card, cp)
        vj.s3.upload_file(str(cp), vj.BUCKET, f"{vj.CARDS}/{cname}.pt")
        print(f"CARD {cname}", flush=True)
        like = {}
        try:
            like = likeness(w)
        except Exception as e:
            vj.log(f"   ⚠️ likeness: {e}")
        report["tries"].append({"name": tag, "card": cname, "clear_pct": pct, "like": like})
        vj.log(f"   {tag}: {pct}% clear")
print("REPORT " + json.dumps(report, ensure_ascii=False), flush=True)
vj.log("✅ blend tries done")
