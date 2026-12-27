"""HehuLab — train the STUDIO language model further (runs in /opt/tts on the GPU), built on train_base.py (Dec 4).
  python train_studio.py train_job.json
train_job = {"data_key": "training/v3/studio/data.jsonl",   # rows {audio, text, lang, speaker, sec}
             "base": "training/v2/full/model", "out": "training/v3/studio/model", "budget_min": 150,
             "status_key": "studio/jobs/<id>/status.json", "card": "studio_same", "tests": [...]}
What it does (Fik, Dec 10):
 1. downloads every approved recording (+ the news reader's sentence clips) and measures them (speech tokens + voice print)
 2. continues training our ⭐ language base (it is NOT started from zero) until the time budget is used,
    keeping the best moment (lowest test loss) — Tigrinya and Amharic together, so nothing is forgotten
 3. fair test: the OLD and the NEW model read the same sentences with the same Studio voice; our listening AI scores both
 4. saves the new model to `out` (the old one is never overwritten) and prints RESULT old% new%
The news reader's recordings are inside, so this model is for the Studio only — never Rodas / kids.
"""
import copy, json, os, random, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import boto3
import numpy as np
import torch
import torch.nn.functional as F
import librosa
import soundfile as sf

job = json.load(open(sys.argv[1]))
BUCKET = os.environ.get("BUCKET", "hehulab-voices-data")
BASE, OUTP = job.get("base", "training/v2/full/model"), job.get("out", "training/v3/studio/model")
BUDGET = float(job.get("budget_min", 150)) * 60
DATA = Path("/opt/dlami/nvme/data") if Path("/opt/dlami/nvme").exists() else Path("/data")
OUT = DATA / "out_train"
for p in (DATA / "raw", DATA / "wav", OUT):
    p.mkdir(parents=True, exist_ok=True)
s3 = boto3.client("s3")
T0 = time.time()
random.seed(7)


def log(msg):
    print(time.strftime("%H:%M:%S"), f"[{(time.time() - T0) / 60:5.1f} min]", msg, flush=True)


def status(msg, progress):
    """Live progress for the launcher in CloudShell (the job's status.json)."""
    if not job.get("status_key"):
        return
    try:
        st = json.loads(s3.get_object(Bucket=BUCKET, Key=job["status_key"])["Body"].read())
    except Exception:
        st = {}
    st.update(status="running", message=msg, progress=int(progress))
    s3.put_object(Bucket=BUCKET, Key=job["status_key"], Body=json.dumps(st, ensure_ascii=False).encode(),
                  ContentType="application/json")


# ---------- 1. the recordings ----------
body = s3.get_object(Bucket=BUCKET, Key=job["data_key"])["Body"].read().decode()
items = [json.loads(x) for x in body.splitlines() if x.strip()]
LANGS = sorted({r["lang"] for r in items})
log(f"📋 {len(items):,} recordings · " + " · ".join(f"{l} {sum(1 for r in items if r['lang'] == l):,}" for l in LANGS))
status(f"Downloading {len(items):,} recordings", 5)


def fetch(r):
    name = r["audio"].replace("/", "_")
    src, dst = DATA / "raw" / name, DATA / "wav" / (Path(name).stem + ".wav")
    try:
        if not dst.exists():
            if not src.exists():
                s3.download_file(BUCKET, r["audio"], str(src))
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-ac", "1", "-ar", "16000", str(dst)], check=True)
        r["wav"] = str(dst)
        return r
    except Exception:
        return None


with ThreadPoolExecutor(32) as ex:
    items = [r for r in ex.map(fetch, items) if r]
log(f"   ✅ {len(items):,} ready")

# ---------- 2. Chatterbox + our ⭐ language base ----------
from chatterbox.mtl_tts import ChatterboxMultilingualTTS, punc_norm
from chatterbox.models.t3.modules.cond_enc import T3Cond
from chatterbox.models.s3tokenizer import drop_invalid_tokens
from chatterbox.models.s3gen import S3GEN_SR
from tokenizers import Tokenizer

dev = "cuda"
tts = ChatterboxMultilingualTTS.from_pretrained(device=dev)
t3, s3gen, ve = tts.t3, tts.s3gen, tts.ve
for f in ("t3_hehu.pt", "tokenizer_hehu.json"):
    s3.download_file(BUCKET, f"{BASE}/{f}", str(DATA / f"base_{f}"))
ck = torch.load(DATA / "base_t3_hehu.pt", map_location="cpu")
n_vocab, d = ck["text_vocab"], t3.text_emb.weight.shape[1]
t3.text_emb = torch.nn.Embedding(n_vocab, d).to(dev)
t3.text_head = torch.nn.Linear(d, n_vocab, bias=False).to(dev)
t3.load_state_dict(ck["t3"])
OLD = copy.deepcopy(ck["t3"])  # the old model, for the fair test at the end
tok = Tokenizer.from_file(str(DATA / "base_tokenizer_hehu.json"))
log("🧠 language base loaded (training continues from it)")


def set_vocab(n):
    """Give t3 a text vocabulary of size n, keeping the rows it already has (new rows start as the average row)."""
    global n_vocab
    old_e, old_h = t3.text_emb.weight.data, t3.text_head.weight.data
    if old_e.shape[0] == n:
        return
    e, h = torch.nn.Embedding(n, d).to(dev), torch.nn.Linear(d, n, bias=False).to(dev)
    k = min(n, old_e.shape[0])
    with torch.no_grad():
        e.weight[:k] = old_e[:k]
        h.weight[:k] = old_h[:k]
        if n > k:
            e.weight[k:] = old_e.mean(0)
            h.weight[k:] = old_h.mean(0)
    t3.text_emb, t3.text_head, n_vocab = e, h, n


# 🌍 Dec 13: a new language (Somali "so", Swahili "sw") gets its own tag token like [ti] and [am], so the model knows
# which language it reads. The tokenizer and the model grow by one row per new language; old rows are untouched.
from tokenizers import AddedToken
new_tags = [f"[{l}]" for l in LANGS if tok.token_to_id(f"[{l}]") is None]
if new_tags:
    tok.add_special_tokens([AddedToken(t, special=True, normalized=False) for t in new_tags])
    set_vocab(max(n_vocab, tok.get_vocab_size()))
    tok.save(str(DATA / "base_tokenizer_hehu.json"))
    log(f"🌍 new language tags: {' '.join(new_tags)} (vocabulary now {n_vocab:,})")

VOWELS = [f"[v{i}]" for i in range(1, 9)]
PUNCT = {"።": ".", "፡": " ", "፣": ",", "፤": ",", "፥": ",", "፦": ",", "፧": "?", "፨": ".", "‹": '"', "›": '"', "«": '"', "»": '"'}


def text_ids(text, lang):
    out = []
    t = "".join(PUNCT.get(c, c) for c in str(text))
    for ch in punc_norm(" ".join(t.split())):
        cp = ord(ch)
        if 0x1200 <= cp < 0x1358:
            o = (cp - 0x1200) % 8
            out.append(chr(cp - o) + VOWELS[o])
        elif 0x1358 <= cp < 0x1400:
            continue
        else:
            out.append(ch.lower())
    s = (f"[{lang}]" + "".join(out)).replace(" ", "[SPACE]")
    return [t3.hp.start_text_token] + tok.encode(s).ids + [t3.hp.stop_text_token]


def keep_end(wav, sr):
    """✂️ Dec 26: the quiet before and after a sentence is cut, but the last sound fades out completely and 0.2 s of quiet stays. (Before, everything
    30 dB under the loudest sound was cut off, so the voice learned to stop in the middle of its last sound: 36 and 51 sudden stops in two films.)"""
    _, (a, b) = librosa.effects.trim(wav, top_db=30)
    _, (_, b2) = librosa.effects.trim(wav, top_db=45)
    end = min(len(wav), max(b, min(b2, b + int(0.3 * sr))) + int(0.2 * sr))
    out = wav[max(0, a - int(0.05 * sr)):end]
    short = int(0.15 * sr) - max(0, end - b)  # (the recording itself was cut too early: a little quiet is added)
    return np.concatenate([out, np.zeros(max(0, short), dtype=out.dtype)])


# ---------- 3. speech tokens + voice prints ----------
status("Measuring every recording (speech tokens + voice prints)", 12)
s3tok = s3gen.tokenizer
bad = 0


def neighbours(rows, pause, longest=15.0):
    """📖 Dec 26: the program only ever saw single sentences, so it never learned to go on after a full stop. Two sentences that follow each other in
    the SAME reading of the journalist become one more example, with her own pause between them."""
    by = {r["audio"]: r for r in rows}
    out = []
    for r in rows:
        m = re.match(r"(.*_)(\d{4})(\.wav)$", r["audio"])
        n = m and by.get(f"{m[1]}{int(m[2]) + 1:04d}{m[3]}")
        if n and r["sec"] + n["sec"] + pause <= longest:
            a, b = r["text"].strip(), n["text"].strip()
            out.append({**r, "audio": r["audio"] + "+", "text": (a if a[-1:] in "።?!፧" else a + "።") + " " + b, "wavs": [r["wav"], n["wav"]],
                        "sec": r["sec"] + n["sec"] + pause, "ai_text": bool(r.get("ai_text") or n.get("ai_text"))})
    return out


if job.get("join_pause"):
    more = neighbours([r for r in items if r["speaker"] == "news_reader"], float(job["join_pause"]))
    items += more
    log(f"📖 {len(more)} pairs of sentences that follow each other (the journalist, {job['join_pause']} s between them)")
for i, r in enumerate(items):
    try:
        if r.get("wavs"):
            two = [keep_end(librosa.load(w, sr=16000)[0], 16000) for w in r["wavs"]]
            quiet = np.zeros(max(0, int((float(job["join_pause"]) - 0.25) * 16000)), dtype=np.float32)  # (0.2 s + 0.05 s of quiet are in the pieces)
            wav = np.concatenate([two[0], quiet, two[1]])
        else:
            wav = keep_end(librosa.load(r["wav"], sr=16000)[0], 16000)
        toks, _ = s3tok.forward([wav])
        r["stoks"] = toks[0].cpu().tolist()
        r["vp"] = ve.embeds_from_wavs([wav], sample_rate=16000)[0].tolist()
        r["tids"] = text_ids(r["text"], r["lang"])
    except Exception:
        bad += 1
        r["stoks"] = None
    if i % 1000 == 0:
        log(f"   {i:,}/{len(items):,}")
items = [r for r in items if r.get("stoks") and 10 <= len(r["stoks"]) <= 400 and len(r["tids"]) < 300]
log(f"   ✅ {len(items):,} usable ({bad} could not be read)")
by_spk = {}
for r in items:
    by_spk.setdefault(r["speaker"], []).append(r)
PLEN = t3.hp.speech_cond_prompt_len


def prompt_of(r):
    pool = by_spk[r["speaker"]]
    other = random.choice(pool) if len(pool) > 1 else r
    seq = list(other["stoks"])
    while len(seq) < PLEN:
        seq += random.choice(pool)["stoks"]
    return seq[:PLEN], other["vp"]


random.shuffle(items)
test = [r for r in items if random.random() < 0.02][:60]
test_ids = {r["audio"] for r in test}
train = [r for r in items if r["audio"] not in test_ids]
# ⭐ some speakers count more (Fik, Dec 10: the news reader is very fluent -> her sentences 5x)
for spk, times in (job.get("repeat") or {}).items():
    extra = [r for r in train if r["speaker"] == spk and not r.get("ai_text")]  # only text a person wrote counts more
    train += extra * (int(times) - 1)
    log(f"   ⭐ {spk}: {len(extra)} sentences × {times}")
hard = [r for r in train if r.get("hard")]
if job.get("repeat_hard") and hard:  # 🗣️ Dec 26 (Fik: ደቂሱ, ቃል, words that end hard): real people saying the hard words count more
    train += hard * (int(job["repeat_hard"]) - 1)
    log(f"   🗣️ hard words: {len(hard):,} sentences × {job['repeat_hard']}")
log(f"📚 Train {len(train):,} · held-out test {len(test)}")

# ---------- 4. training (continues from the base, gentler learning rates) ----------
t3.train()
s3gen.eval(); ve.eval()
for p in list(s3gen.parameters()) + list(ve.parameters()):
    p.requires_grad_(False)
new_params = list(t3.text_emb.parameters()) + list(t3.text_head.parameters())
ids_new = {id(p) for p in new_params}
opt = torch.optim.AdamW([{"params": new_params, "lr": 1e-4},
                         {"params": [p for p in t3.parameters() if id(p) not in ids_new], "lr": 1e-5}], weight_decay=0.01)
ACCUM = 8
START, STOP = t3.hp.start_speech_token, t3.hp.stop_speech_token


def batch_loss(r):
    prompt, vp = prompt_of(r)
    cond = T3Cond(speaker_emb=torch.tensor([vp], device=dev), cond_prompt_speech_tokens=torch.tensor([prompt], device=dev),
                  emotion_adv=0.5 * torch.ones(1, 1, 1, device=dev))
    text = torch.tensor([r["tids"]], device=dev)
    speech = torch.tensor([[START] + r["stoks"] + [STOP]], device=dev)
    out = t3.forward(t3_cond=cond, text_tokens=text, text_token_lens=torch.tensor([text.shape[1]], device=dev),
                     speech_tokens=speech, speech_token_lens=torch.tensor([speech.shape[1]], device=dev), training=True)
    ls = F.cross_entropy(out.speech_logits[0, :-1].float(), speech[0, 1:])
    lt = F.cross_entropy(out.text_logits[0, :-1].float(), text[0, 1:])
    return ls, lt


def eval_loss():
    t3.eval()
    tot = 0.0
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.bfloat16):
        for r in test[:30]:
            tot += batch_loss(r)[0].item()
    t3.train()
    return tot / max(1, min(30, len(test)))


train_start = time.time()
train_budget = BUDGET - (train_start - T0) - 20 * 60  # keep 20 minutes for the fair test + saving
start_loss = eval_loss()
log(f"🏋️  Training for {train_budget / 60:.0f} minutes · start test loss {start_loss:.3f}")
best = {"loss": start_loss, "step": 0, "state": None}
step, run_l = 0, []
while time.time() - train_start < train_budget:
    random.shuffle(train)
    for r in train:
        with torch.autocast("cuda", dtype=torch.bfloat16):
            ls, lt = batch_loss(r)
            loss = (ls + 0.1 * lt) / ACCUM
        loss.backward()
        run_l.append(ls.item())
        step += 1
        if step % ACCUM == 0:
            torch.nn.utils.clip_grad_norm_(t3.parameters(), 1.0)
            opt.step(); opt.zero_grad(set_to_none=True)
        if step % 1000 == 0:
            tl = eval_loss()
            mark = ""
            if tl < best["loss"]:
                best.update(loss=tl, step=step, state={k: v.detach().to("cpu", copy=True) for k, v in t3.state_dict().items()})
                mark = " ⭐ best"
            used = (time.time() - train_start) / train_budget
            log(f"   step {step:,} · train loss {np.mean(run_l[-500:]):.3f} · test loss {tl:.3f}{mark}")
            status(f"Training: step {step:,} · test loss {tl:.3f} (started at {start_loss:.3f}, lower is better)",
                   20 + 65 * min(1, used))
        if time.time() - train_start >= train_budget:
            break
t3.eval()
if best["state"] is None:
    log("⚠️ the test loss never got better than the start — the old model stays")
NEW = best["state"]

# ---------- 5. save the new model FIRST (the old one is never overwritten), then the fair test ----------
if NEW is not None:
    torch.save({"t3": NEW, "text_vocab": n_vocab, "new_tokens": ck.get("new_tokens")}, OUT / "t3_hehu.pt")
    s3.upload_file(str(OUT / "t3_hehu.pt"), BUCKET, f"{OUTP}/t3_hehu.pt")
    s3.upload_file(str(DATA / "base_tokenizer_hehu.json"), BUCKET, f"{OUTP}/tokenizer_hehu.json")
    log(f"💾 new model saved to {OUTP}")
    status("New model saved · fair test: old vs new", 87)

# ---------- 6. fair test: OLD vs NEW, same voice, same sentences ----------
status("Fair test: old model vs new model, same sentences", 88)
from transformers import Wav2Vec2BertForCTC, Wav2Vec2BertProcessor
asr_dir = DATA / "asr_w2v"
asr_dir.mkdir(exist_ok=True)
for o in s3.list_objects_v2(Bucket=BUCKET, Prefix="training/v1/asr_w2v/").get("Contents", []):
    f = asr_dir / Path(o["Key"]).name
    if not f.exists():
        s3.download_file(BUCKET, o["Key"], str(f))
proc = Wav2Vec2BertProcessor.from_pretrained(str(asr_dir))
asr = Wav2Vec2BertForCTC.from_pretrained(str(asr_dir)).to(dev).eval()

card_path = DATA / "card_test.pt"
s3.download_file(BUCKET, f"training/v2/cards2/cards/{job.get('card', 'studio_same')}.pt", str(card_path))
card = torch.load(card_path, map_location="cpu")
cond = T3Cond(speaker_emb=card["speaker_emb"], cond_prompt_speech_tokens=card["prompt_tokens"],
              emotion_adv=card["emotion"] * torch.ones(1, 1, 1)).to(device=dev)
ref = {k: (v.to(dev) if torch.is_tensor(v) else v) for k, v in card["ref"].items()}


def right_pct(a, b):
    a, b = "".join(a.split()), "".join(b.split())
    dd = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, dd[0] = dd[0], i
        for j, cb in enumerate(b, 1):
            prev, dd[j] = dd[j], min(dd[j] + 1, dd[j - 1] + 1, prev + (ca != cb))
    return round(100 * (1 - min(1, dd[len(b)] / max(1, len(a)))))


def clarity(state, tag):
    # Chatterbox adds a "patched_model" speed-up part to t3 on its first inference; it is not in our saved models,
    # so it must go before another model is loaded (this made the Dec 10 test fail at 88%)
    if "patched_model" in t3._modules:
        del t3._modules["patched_model"]
    t3.compiled = False
    set_vocab(state["text_emb.weight"].shape[0])
    t3.load_state_dict(state)
    t3.eval()
    scores, pieces = [], []
    torch.manual_seed(1)
    for k, text in enumerate(job["tests"]):
        ids = torch.tensor([text_ids(text, "ti")], device=dev)
        ids = torch.cat([ids, ids], dim=0)
        with torch.inference_mode():
            st = t3.inference(t3_cond=cond, text_tokens=ids, max_new_tokens=1000, temperature=card["temperature"],
                              cfg_weight=card["cfg"], repetition_penalty=1.5, min_p=0.05, top_p=1.0)[0]
            st = drop_invalid_tokens(st).to(dev)
            wav, _ = s3gen.inference(speech_tokens=st, ref_dict=ref)
        w = wav.squeeze(0).float().cpu().numpy()
        inp = proc(audio=librosa.resample(w, orig_sr=S3GEN_SR, target_sr=16000), sampling_rate=16000, return_tensors="pt").to(dev)
        with torch.no_grad():
            heard = proc.batch_decode(asr(**inp).logits.argmax(-1))[0]
        scores.append(right_pct("".join(c for c in text if c not in "።፡፣?!.,"), heard))
        if k < 4:
            pieces += [w, np.zeros(int(0.45 * S3GEN_SR), dtype=np.float32)]
    f = OUT / f"sample_{tag}.wav"
    sf.write(f, np.concatenate(pieces), S3GEN_SR)
    mp3 = f.with_suffix(".mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-ac", "1", "-b:a", "64k", str(mp3)], check=True)
    key = f"{OUTP.rsplit('/', 1)[0]}/sample_{tag}.mp3"
    s3.upload_file(str(mp3), BUCKET, key, ExtraArgs={"ContentType": "audio/mpeg"})
    print(f"SAMPLE {key}", flush=True)
    return round(float(np.mean(scores)), 1)


def listen(state, tag):
    """🎧 New languages our listening AI can't score (Somali, Swahili): make a sample for Fik to judge by ear."""
    said = [x for x in job.get("listen") or [] if x[1] in LANGS]  # only languages that are really in the data
    if not said:
        return
    if "patched_model" in t3._modules:
        del t3._modules["patched_model"]
    t3.compiled = False
    set_vocab(state["text_emb.weight"].shape[0])
    t3.load_state_dict(state)
    t3.eval()
    torch.manual_seed(1)
    pieces = []
    for text, lang in said:
        ids = torch.tensor([text_ids(text, lang)], device=dev)
        ids = torch.cat([ids, ids], dim=0)
        with torch.inference_mode():
            st = t3.inference(t3_cond=cond, text_tokens=ids, max_new_tokens=1000, temperature=card["temperature"],
                              cfg_weight=card["cfg"], repetition_penalty=1.5, min_p=0.05, top_p=1.0)[0]
            wav, _ = s3gen.inference(speech_tokens=drop_invalid_tokens(st).to(dev), ref_dict=ref)
        pieces += [wav.squeeze(0).float().cpu().numpy(), np.zeros(int(0.45 * S3GEN_SR), dtype=np.float32)]
    f = OUT / f"sample_{tag}.wav"
    sf.write(f, np.concatenate(pieces), S3GEN_SR)
    mp3 = f.with_suffix(".mp3")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-ac", "1", "-b:a", "64k", str(mp3)], check=True)
    key = f"{OUTP.rsplit('/', 1)[0]}/sample_{tag}.mp3"
    s3.upload_file(str(mp3), BUCKET, key, ExtraArgs={"ContentType": "audio/mpeg"})
    print(f"SAMPLE {key}", flush=True)


def old_new(states):
    """👂 The film sentences by each voice with the old and the new brain; the file names don't say which is which."""
    rep, rnd = {"blind": {}, "base": BASE, "pairs": []}, random.Random(time.time_ns())
    for tag, state in states:
        if "patched_model" in t3._modules:
            del t3._modules["patched_model"]
        t3.compiled = False
        set_vocab(state["text_emb.weight"].shape[0])
        t3.load_state_dict(state)
        t3.eval()
        for v in job["voices"]:
            p = DATA / f"card_{v}.pt"
            s3.download_file(BUCKET, f"training/v2/cards2/cards/jb_story_{v}.pt", str(p))
            cd = torch.load(p, map_location="cpu")
            c = T3Cond(speaker_emb=cd["speaker_emb"], cond_prompt_speech_tokens=cd["prompt_tokens"], emotion_adv=cd["emotion"] * torch.ones(1, 1, 1)).to(device=dev)
            rf = {k: (x.to(dev) if torch.is_tensor(x) else x) for k, x in cd["ref"].items()}
            torch.manual_seed(7)
            pieces, scores = [], []
            for text in job["lines"]:
                ids = torch.tensor([text_ids(re.sub(r"፡(?=\s)", "፣", text), "ti")] * 2, device=dev)
                with torch.inference_mode():
                    st = t3.inference(t3_cond=c, text_tokens=ids, max_new_tokens=1000, temperature=cd["temperature"], cfg_weight=cd["cfg"],
                                      repetition_penalty=1.5, min_p=0.05, top_p=1.0)[0]
                    w = s3gen.inference(speech_tokens=drop_invalid_tokens(st).to(dev), ref_dict=rf)[0].squeeze(0).float().cpu().numpy()
                inp = proc(audio=librosa.resample(w, orig_sr=S3GEN_SR, target_sr=16000), sampling_rate=16000, return_tensors="pt").to(dev)
                with torch.no_grad():
                    scores.append(right_pct("".join(ch for ch in text if ch not in "።፡፣?!.,"), proc.batch_decode(asr(**inp).logits.argmax(-1))[0]))
                pieces += [w, np.zeros(int(0.35 * S3GEN_SR), dtype=np.float32)]
            f = OUT / f"x_{v}_{rnd.getrandbits(32):08x}.wav"
            sf.write(f, np.concatenate(pieces), S3GEN_SR)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-ac", "1", "-b:a", "96k", str(f.with_suffix(".mp3"))], check=True)
            key = f"{OUTP.rsplit('/', 1)[0]}/{f.stem}.mp3"
            s3.upload_file(str(f.with_suffix(".mp3")), BUCKET, key, ExtraArgs={"ContentType": "audio/mpeg"})
            print(f"SAMPLE {key}", flush=True)
            rep["blind"].setdefault(v, {}).update({tag: f"{f.stem}.mp3", f"clear_{tag}": round(float(np.mean(scores)))})
    print("REPORT " + json.dumps(rep, ensure_ascii=False), flush=True)


import traceback
old_pct = new_pct = -1
try:
    old_pct = clarity({k: v.to(dev) for k, v in OLD.items()}, "old_model")
    log(f"🎯 OLD model: {old_pct}% clear")
    new_pct = clarity({k: v.to(dev) for k, v in NEW.items()}, "new_model") if NEW is not None else old_pct
    log(f"🎯 NEW model: {new_pct}% clear")
    if NEW is not None:
        listen({k: v.to(dev) for k, v in NEW.items()}, "new_languages")
        if job.get("voices"):
            old_new([("old", {k: v.to(dev) for k, v in OLD.items()}), ("new", {k: v.to(dev) for k, v in NEW.items()})])
except Exception:
    log("⚠️ the fair test failed (the new model IS saved):\n" + traceback.format_exc()[-1500:])
s3.put_object(Bucket=BUCKET, Key=f"{OUTP.rsplit('/', 1)[0]}/results.json", ContentType="application/json",
              Body=json.dumps({"old_pct": old_pct, "new_pct": new_pct, "steps": step, "best_step": best["step"],
                               "start_loss": round(start_loss, 3), "best_loss": round(best["loss"], 3),
                               "train": len(train), "base": BASE, "out": OUTP}, indent=1).encode())

print(f"RESULT {old_pct} {new_pct} {step} {best['step']}", flush=True)
log("✅ training done")
