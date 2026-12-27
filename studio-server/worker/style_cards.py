"""🎙️ HehuLab — Hana, Zuri, Ayana in every STYLE (Fik, Dec 21).
Runs in the Chatterbox environment (/opt/tts) on the GPU:  python style_cards.py job.json
job = {"girls": {"hana": "jb_story1_mix", "zuri": "jb_story1_girl2deep", "ayana": "jb_story1_girl3thin"},
       "clips": {"news": ["studio/jobs/<id>/out/her_news_1.mp3", …], "lively": [...]},
       "lines": {"news": "…", "lively": "…", "story": "…"}, "langs": {"en": "…", "am": "…", "sw": "…", "so": "…"},
       "out": "studio/jobs/<id>/out/"}

Each girl's approved card keeps its SOUND (who she is: ref + fingerprint) — never changed. Only the WRITER part
(the journalist's 6-second clip = how it is told) is swapped: her news clip → news style, her lively clip → lively.
The clearest of her clips per style is picked automatically (average of the 3 girls). Saves cards
jb_<news|lively|story>_<girl>; the story card is the approved card itself (copied). Also reads one line in English,
Amharic, Swahili and Somali with each girl, so Fik can hear the other languages. Prints SAMPLE, REPORT.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

import librosa
import torch

if json.load(open(sys.argv[1])).get("brain_path"):  # 🧠 the brain Fik heard and liked these voices with
    os.environ["BASE"] = json.load(open(sys.argv[1]))["brain_path"]
import voice_job as vj

SR, S16 = vj.S3GEN_SR, 16000
job = json.load(open(sys.argv[1]))
TMP = Path(tempfile.mkdtemp(dir=str(vj.DATA)))
STYLE = {"news": {"emotion": 0.45, "cfg": 0.5}, "lively": {"emotion": 0.75, "cfg": 0.4}}  # as in style_clips.py


def load(key):
    src = TMP / ("src" + Path(key).suffix)
    vj.s3.download_file(vj.BUCKET, key, str(src))
    dst = TMP / "a.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", str(SR), str(dst)], check=True)
    wav, _ = librosa.load(str(dst), sr=SR)
    return librosa.effects.trim(wav, top_db=35)[0]


def card_file(name):
    p = vj.DATA / f"card_{name}.pt"
    vj.s3.download_file(vj.BUCKET, f"{vj.CARDS}/{name}.pt", str(p))
    return torch.load(p, map_location="cpu")


def cond_of(card, tok=None, emotion=None):
    c = vj.T3Cond(speaker_emb=card["speaker_emb"], cond_prompt_speech_tokens=card["prompt_tokens"] if tok is None else tok,
                  emotion_adv=torch.ones(1, 1, 1) * (card["emotion"] if emotion is None else emotion)).to(device=vj.dev)
    ref = {k: (v.to(vj.dev) if torch.is_tensor(v) else v) for k, v in card["ref"].items()}
    return c, ref


def sample(w, tag):
    out = vj.OUT / f"{tag}.mp3"
    vj.mp3(w, out)
    key = f"{job['out']}{tag}.mp3"
    vj.s3.upload_file(str(out), vj.BUCKET, key, ExtraArgs={"ContentType": "audio/mpeg"})
    print(f"SAMPLE {key}", flush=True)


def save(card, name):
    p = vj.DATA / f"card_{name}.pt"
    torch.save({**card, "voice": name}, p)
    vj.s3.upload_file(str(p), vj.BUCKET, f"{vj.CARDS}/{name}.pt")


def finished(name, card=None):
    """♻️ A reading that an earlier order made already (job "have" = its folder): copied, not made again."""
    if not job.get("have") or name in (job.get("redo") or []):  # (redo = a reading that came out wrong)
        return False
    try:
        if card:
            vj.s3.head_object(Bucket=vj.BUCKET, Key=f"{vj.CARDS}/{card}.pt")
        vj.s3.copy_object(CopySource={"Bucket": vj.BUCKET, "Key": f"{job['have']}{name}.mp3"}, Bucket=vj.BUCKET, Key=f"{job['out']}{name}.mp3")
    except Exception:
        return False
    print(f"SAMPLE {job['out']}{name}.mp3", flush=True)
    return True


def read(text, c, ref, card, lang="ti"):
    """One reading. Dec 27, samples_only (new words for the ▶ samples): read sentence by sentence with short breaths, like in a film."""
    if not job.get("samples_only"):
        w, _h, pct, _t = vj.say(vj.normalize(text) if lang == "ti" else text, c, ref, card["cfg"], card["temperature"], check=lang == "ti", lang=lang)
        return w, pct
    w, _speed, scores = vj.read_text(text, c, ref, card["cfg"], card["temperature"], {"gap": 0.35, "comma": 0.2}, lang)
    return w, round(sum(scores) / len(scores)) if scores else None


if job.get("people"):  # 👩👨 Dec 27 (Fik: "much better, add those girls"): every new voice in every style and language, WITHOUT the journalist's clips
    # (style = only feeling + pace; the way of reading stays the voice's own). New ids: the voices in today's films are not touched.
    rep, ready = {"tries": []}, {}
    for o in job["people"]:
        card = {**card_file(o["card"]), "emotion": 0.6, "cfg": 0.35, "temperature": 0.7}  # (exactly how Fik heard it)
        ready[o["id"]] = card
        for style, line in job["lines"].items():
            if finished(f"{style}_{o['id']}", f"jb_{style}_{o['id']}"):
                rep["tries"].append({"name": f"{style}_{o['id']}", "clear_pct": None, "sec": None})
                continue
            made = {**card, **STYLE.get(style, {}), "style": style}
            c, ref = cond_of(made)
            w, pct = read(line, c, ref, made)
            if not job.get("samples_only"):  # (only new words: the voices in the films are never touched)
                save(made, f"jb_{style}_{o['id']}")
            sample(w, f"{style}_{o['id']}")
            rep["tries"].append({"name": f"{style}_{o['id']}", "clear_pct": pct, "sec": round(len(w) / SR, 1)})
        vj.log(f"   ✓ {o['id']} in every style")
    if job.get("langs") and job.get("brain_other"):
        # 🧠 Dec 27: the other languages need the 4-language brain. Changing the brain inside a running program failed (order 1227-150320-46a52d), so a second, fresh program reads them
        f2 = TMP / "langs.json"
        f2.write_text(json.dumps({**{k: v for k, v in job.items() if k != "brain_other"}, "lines": {}, "brain_path": job["brain_other"]}, ensure_ascii=False))
        p2 = subprocess.run([sys.executable, __file__, str(f2)], capture_output=True, text=True)
        for ln in p2.stdout.splitlines():
            if ln.startswith("REPORT "):
                rep["tries"] += json.loads(ln[7:])["tries"]
            else:
                print(ln, flush=True)
        if p2.returncode:
            rep["langs_error"] = (p2.stderr.strip().splitlines() or ["no reason given"])[-1][:300]
            vj.log(f"   ⚠️ the other languages stopped: {rep['langs_error']}")
        job["langs"] = {}
    for lang, text in (job.get("langs") or {}).items():
        for i, card in ready.items():
            if finished(f"{lang}_{i}"):
                rep["tries"].append({"name": f"{lang}_{i}", "clear_pct": None, "sec": None})
                continue
            c, ref = cond_of(card)
            try:
                w, _p = read(text, c, ref, card, lang)
                sample(w, f"{lang}_{i}")
                rep["tries"].append({"name": f"{lang}_{i}", "clear_pct": None, "sec": round(len(w) / SR, 1)})
            except Exception as e:
                vj.log(f"   ⚠️ {lang} {i}: {e}")
    print("REPORT " + json.dumps(rep, ensure_ascii=False), flush=True)
    vj.log("✅ all voices ready")
    sys.exit(0)

girls = {g: card_file(c) for g, c in job["girls"].items()}
plen = vj.t3.hp.speech_cond_prompt_len
report = {"styles": {}, "tries": []}
lines = job["lines"]

# 1. story = the approved cards themselves
for g, card in girls.items():
    save(card, f"jb_story_{g}")
    c, ref = cond_of(card)
    w, _h, pct, _t = vj.say(vj.normalize(lines["story"]), c, ref, card["cfg"], card["temperature"])
    sample(w, f"story_{g}")
    report["tries"].append({"name": f"story · {g}", "clear_pct": pct})

# 2. news + lively: try each of her clips, keep the clearest (average over the 3 girls)
for style, keys in job["clips"].items():
    best = None
    for key in keys:
        try:
            clip = load(key)
        except Exception as e:
            vj.log(f"   ⚠️ {key}: {e}"); continue
        p16 = librosa.resample(clip, orig_sr=SR, target_sr=S16)
        tok, _ = vj.s3tok.forward([p16[: 6 * S16]], max_len=plen)
        tok = torch.atleast_2d(tok).cpu()
        made, pcts = {}, []
        for g, card in girls.items():
            c, ref = cond_of(card, tok, STYLE[style]["emotion"])
            w, _h, pct, _t = vj.say(vj.normalize(lines[style]), c, ref, STYLE[style]["cfg"], card["temperature"])
            made[g] = (w, pct); pcts.append(pct)
        avg = sum(pcts) / len(pcts)
        vj.log(f"   {style} · {Path(key).name}: {avg:.0f}% clear")
        if best is None or avg > best[0]:
            best = (avg, key, tok, made)
    if not best:
        raise SystemExit(f"no {style} clip could be read")
    report["styles"][style] = {"clip": Path(best[1]).name, "clear_pct": round(best[0])}
    for g, card in girls.items():
        save({**card, "prompt_tokens": best[2], "emotion": STYLE[style]["emotion"], "cfg": STYLE[style]["cfg"],
              "style": style}, f"jb_{style}_{g}")
        w, pct = best[3][g]
        sample(w, f"{style}_{g}")
        report["tries"].append({"name": f"{style} · {g}", "clear_pct": pct})

# 3. the other languages (story card) — so Fik hears them before customers do
for lang, text in (job.get("langs") or {}).items():
    for g, card in girls.items():
        c, ref = cond_of(card)
        try:
            w, _h, pct, _t = vj.say(text, c, ref, card["cfg"], card["temperature"], check=False, lang=lang)
            sample(w, f"{lang}_{g}")
        except Exception as e:
            vj.log(f"   ⚠️ {lang} {g}: {e}")
print("REPORT " + json.dumps(report, ensure_ascii=False), flush=True)
vj.log("✅ style cards done")
