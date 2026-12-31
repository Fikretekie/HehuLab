"""HehuLab Studio worker — voice part (runs in the Chatterbox environment /opt/tts).
Loads our Tigrinya language base ONCE, then reads every item in a list:
  python voice_job.py items.json     items = [{"text": ..., "voice": "studio_same", "out": "/path/file.mp3"}, ...]
Each item becomes one MP3 (sentences made one by one, checked by our listening AI, up to 3 tries).
Prints "ITEM_DONE <out> <seconds> <pct>" or "ITEM_FAIL <out> <reason>" per item, for worker.py to read.
Made from the tested news-voice program (ai_studio_news.sh, Dec 5–6).
"""
import dataclasses, json, os, re, subprocess, time
from pathlib import Path

import boto3
import numpy as np
import torch
import librosa
import soundfile as sf

BUCKET = os.environ.get("BUCKET", "hehulab-voices-data")
CARDS = os.environ.get("CARDS", "training/v2/cards2/cards")
BASE = os.environ.get("BASE", "training/v2/full/model")
DATA = Path("/opt/dlami/nvme/data") if Path("/opt/dlami/nvme").exists() else Path("/data")
OUT = DATA / "out"
OUT.mkdir(parents=True, exist_ok=True)
s3 = boto3.client("s3")
T0 = time.time()
dev = "cuda"
torch.set_grad_enabled(False)


def log(msg):
    print(time.strftime("%H:%M:%S"), f"[{(time.time() - T0) / 60:4.1f} min]", msg, flush=True)


# ---------- 2. load Chatterbox + our ⭐ best language base ----------
from chatterbox.mtl_tts import ChatterboxMultilingualTTS, punc_norm
from chatterbox.models.t3.modules.cond_enc import T3Cond
from chatterbox.models.s3tokenizer import drop_invalid_tokens
from chatterbox.models.s3gen import S3GEN_SR
from tokenizers import Tokenizer

log("🧠 Loading Chatterbox + our language base…")
tts = ChatterboxMultilingualTTS.from_pretrained(device=dev)
t3, s3gen, ve = tts.t3, tts.s3gen, tts.ve
for f in ("t3_hehu.pt", "tokenizer_hehu.json"):
    s3.download_file(BUCKET, f"{BASE}/{f}", str(DATA / f))
ck = torch.load(DATA / "t3_hehu.pt", map_location="cpu")
n = ck["text_vocab"]
d = t3.text_emb.weight.shape[1]
t3.text_emb = torch.nn.Embedding(n, d).to(dev)
t3.text_head = torch.nn.Linear(d, n, bias=False).to(dev)
t3.load_state_dict(ck["t3"])
t3.eval()
tok = Tokenizer.from_file(str(DATA / "tokenizer_hehu.json"))
log("   ✅ language base loaded")

VOWELS = [f"[v{i}]" for i in range(1, 9)]
PUNCT = {"።": ".", "፡": " ", "፣": ",", "፤": ",", "፥": ",", "፦": ",", "፧": "?", "፨": "."}


def text_ids(text, lang="ti"):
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



s3tok = s3gen.tokenizer
_cards = {}


def load_card(name):
    """A voice card = the saved AI voice (blend, style, pitch). Loaded once, then kept."""
    if name not in _cards:
        path = DATA / f"card_{name}.pt"
        s3.download_file(BUCKET, f"{CARDS}/{name}.pt", str(path))
        card = torch.load(path, map_location="cpu")
        cond = T3Cond(speaker_emb=card["speaker_emb"], cond_prompt_speech_tokens=card["prompt_tokens"],
                      emotion_adv=card["emotion"] * torch.ones(1, 1, 1)).to(device=dev)
        ref = {k: (v.to(dev) if torch.is_tensor(v) else v) for k, v in card["ref"].items()}
        _cards[name] = (cond, ref, card["cfg"], card["temperature"])
        log(f"🎙️ Voice card: {card['voice']} · {card['pitch']} pitch")
    return _cards[name]


def speak(text, cond, ref, cfg=0.5, temp=0.7, max_new=1000, lang="ti"):
    ids = torch.tensor([text_ids(text, lang)], device=dev)
    ids = torch.cat([ids, ids], dim=0)
    with torch.inference_mode():
        st = t3.inference(t3_cond=cond, text_tokens=ids, max_new_tokens=max_new, temperature=temp, cfg_weight=cfg,
                          repetition_penalty=1.5, min_p=0.05, top_p=1.0)[0]
        st = drop_invalid_tokens(st).to(dev)
        wav, _ = s3gen.inference(speech_tokens=st, ref_dict=ref)
    return wav.squeeze(0).float().cpu().numpy()



# ---------- 5. our listening AI (for the cut-off check) ----------
from transformers import Wav2Vec2BertForCTC, Wav2Vec2BertProcessor
asr_dir = DATA / "asr_w2v"
asr_dir.mkdir(exist_ok=True)
for o in s3.list_objects_v2(Bucket=BUCKET, Prefix="training/v1/asr_w2v/").get("Contents", []):
    f = asr_dir / Path(o["Key"]).name
    if not f.exists():
        s3.download_file(BUCKET, o["Key"], str(f))
proc = Wav2Vec2BertProcessor.from_pretrained(str(asr_dir))
asr = Wav2Vec2BertForCTC.from_pretrained(str(asr_dir)).to(dev).eval()


def heard(wav24):
    w = librosa.resample(wav24, orig_sr=S3GEN_SR, target_sr=16000)
    inp = proc(audio=w, sampling_rate=16000, return_tensors="pt").to(dev)
    with torch.no_grad():
        return proc.batch_decode(asr(**inp).logits.argmax(-1))[0]


try:
    import pyloudnorm as pyln
    _meter = pyln.Meter(S3GEN_SR)
except Exception:
    pyln = None


def polish(wav):
    """Even, gentle volume (-20 LUFS) — no stretching, no robotic sound."""
    if pyln is None:
        return (wav / max(1e-6, float(np.abs(wav).max())) * 0.8).astype(np.float32)
    try:
        return np.clip(pyln.normalize.loudness(wav, _meter.integrated_loudness(wav), -20.0), -0.98, 0.98).astype(np.float32)
    except Exception:
        return wav


def right_pct(a, b):
    a, b = "".join(a.split()), "".join(b.split())
    d = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        prev, d[0] = d[0], i
        for j, cb in enumerate(b, 1):
            prev, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, prev + (ca != cb))
    return round(100 * (1 - min(1, d[len(b)] / max(1, len(a)))))



def mp3(wav, path, speed=1.0):
    """speed > 1: a little faster, same pitch (ffmpeg atempo); 1.0-1.15 still sounds natural."""
    w = path.with_suffix(".wav")
    sf.write(w, wav, S3GEN_SR)
    tempo = ["-filter:a", f"atempo={speed:.3f}"] if abs(speed - 1.0) > 0.005 else []
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(w), *tempo, "-ac", "1", "-b:a", "64k", str(path)],
                   check=True)
    w.unlink()


def ends_right(clean, h):
    """Was the end of the line really spoken? (Sun & Moon: "ገዛ ሰርሑ" and "ክሳብ ኣፍልቢ" were dropped at the end.)
    The last 5 letters of the text must be close to some 5–8 letters at the end of what our listening AI heard."""
    a = "".join(clean.split())[-5:]
    b = "".join(str(h).split())
    if len(a) < 3:
        return True
    tail = b[-9:]
    return any(right_pct(a, tail[k:k + n]) >= 60 for n in (4, 5, 6) for k in range(0, max(1, len(tail) - n + 1)))


def too_long(wav, clean):
    """Far slower than any person reads (more than ~1 second per 3 letters, plus 2 s) = extra sounds or babble."""
    return len(wav) / S3GEN_SR > len(clean) / 3.0 + 2.0


def too_short(wav, clean):
    """🗣️ Dec 20 (Sun & Moon, scene 2: 7 words, only ~1 second of voice): a line read MUCH faster than any person
    can read it has lost words, even if the listening AI guessed the rest. ~16 letters a second is very fast Tigrinya."""
    return len(wav) / S3GEN_SR < len(clean) / 16.0


def lost_words(wav, clean, lang):
    """🌍 Dec 27: no listening AI for Amharic, Swahili, Somali, English, so only the time can tell. "Welcome to HehuLab. Today we tell you a beautiful story."
    came out in 1.0 s (the others needed 3.0 to 3.7), an Amharic line in 1.2 s (others 3.5 to 4.3). Measured on 40 readings: 10 to 18 letters a second is normal."""
    return len(wav) / S3GEN_SR < len(clean) / (18.0 if lang == "am" else 24.0) and len(clean) > 6


# ✂️ Dec 26 (Fik: "when the sentence is long it's cut at the very end", 9:44 of his film: ይኽእላ stopped in 20 ms, after 8 seconds without a breath)
HARD_ENDS = set("ትክቅጥጽብድግፕችጭ") | set("tkpbdgqc")  # these letters stop suddenly by nature


def stop_ms(wav, sr=None):
    """How long the very last sound of the line takes to fade away (ms). A person's voice needs about 35–150; under 26 = it was cut off."""
    hop = int((sr or S3GEN_SR) * 0.005)
    n = len(wav) // hop
    if n < 20:
        return 999
    r = 20 * np.log10(np.sqrt((np.asarray(wav[:n * hop], dtype=np.float64).reshape(n, hop) ** 2).mean(1)) + 1e-7)
    top = np.percentile(r[r > -60], 90) if (r > -60).any() else 0
    loud = np.nonzero(r >= top - 38)[0]
    if not len(loud):
        return 999
    k = last = int(loud[-1])
    while k > 0 and r[k] < top - 12:
        k -= 1
    return (last - k) * 5 if last < n - 2 else min(20, (last - k) * 5)  # (still loud when the file ends = cut)


def cut_off(wav, clean):
    last = "".join(clean.split())[-1:].lower()
    return bool(last) and last not in HARD_ENDS and stop_ms(wav) < 26


def last_letter(clean, h):
    """Was the LAST letter heard too (its consonant; the listening AI often mixes up the vowel)?"""
    a, b = "".join(clean.split())[-1:], "".join(str(h).split())[-2:]
    fam = lambda c: (ord(c) - 0x1200) // 8 if 0x1200 <= ord(c) < 0x1358 else c.lower()
    return not a or fam(a) in {fam(c) for c in b}


def soft_end(wav):
    """The last 40 ms before the voice stops fade out (only used when the best reading still stops suddenly)."""
    wav = np.array(wav, dtype=np.float32)
    lim = float(np.abs(wav).max() or 0) * 0.02
    at = np.nonzero(np.abs(wav) > lim)[0]
    if len(at):
        e = int(at[-1]) + 1
        n = min(e, int(0.04 * S3GEN_SR))
        wav[e - n:e] *= np.cos(np.linspace(0, np.pi / 2, n)).astype(np.float32)
        wav[e:] = 0
    return wav


def say(text, cond, ref, cfg, temp, check=True, lang="ti", depth=0):
    """Make one line; our listening AI checks it and it is made again (up to 4 tries) if words are missing.
    🛟 Dec 20: if it still skips words, the line is read in two halves (each checked the same way) and joined —
    short pieces are much harder for the voice model to cut short."""
    clean = "".join(c for c in text if c not in "።፡፣?!.,\"“”")
    best, rank = None, None
    for attempt in range(4):
        wav = speak(text, cond, ref, cfg, temp, 150 if len(text.strip()) <= 3 else 1000, lang)
        cut = cut_off(wav, clean)
        if not check:  # (no listening AI for this language: only the sudden stop is checked)
            lost = lost_words(wav, clean, lang)
            bad = 100 * lost + 50 * too_long(wav, clean) + 6 * cut
            if best is None or bad < rank:
                best, rank = (wav, "", None, attempt + 1), bad
            if not bad or (bad == 6 and attempt >= 2):  # (only the sudden stop: at most 2 more tries, as before)
                break
            continue
        h = heard(wav)
        pct = right_pct(clean, h)
        if too_short(wav, clean):
            pct = min(pct, 50)
        if too_long(wav, clean):  # 🗣️ Dec 20: a 3-second sentence came out 20+ seconds (the voice babbled on)
            pct = min(pct, 40)
        if not ends_right(clean, h):  # 🗣️ Dec 20: the voice often stops early — the LAST word must be heard
            pct = min(pct, 60)
        # ✂️ the same words, but the end cut off or its last letter missing = a worse reading; it is read again (at most 2 more times for this alone)
        flaws = 6 * cut + 4 * (not last_letter(clean, h))
        if best is None or pct - flaws > rank:
            best, rank = (wav, h, pct, attempt + 1), pct - flaws
        if pct >= 85 and (not flaws or attempt >= 2):
            break
    if cut_off(best[0], clean):
        best = (soft_end(best[0]), *best[1:])
    if not check:
        w = text.split()
        if rank >= 100 and len(w) >= 4 and depth < 2:  # 🛟 words are still missing after 4 tries: two short halves are much easier to read
            log(f"   🔁 '{text[:40]}' ({lang}) was much too short, read in two halves")
            two = [say(" ".join(x), cond, ref, cfg, temp, check, lang, depth + 1)[0] for x in (w[: len(w) // 2], w[len(w) // 2:])]
            return np.concatenate([two[0], np.zeros(int(0.12 * S3GEN_SR), dtype=np.float32), two[1]]), "", None, best[3]
        return polish(best[0]), "", None, best[3]
    words = text.split()
    if best[2] < 80 and len(words) >= 4 and depth < 2:
        mid = len(words) // 2
        a_, b_ = " ".join(words[:mid]), " ".join(words[mid:])
        w1, h1, p1, _ = say(a_, cond, ref, cfg, temp, check, lang, depth + 1)
        w2, h2, p2, _ = say(b_, cond, ref, cfg, temp, check, lang, depth + 1)
        p = round((p1 * len(a_) + p2 * len(b_)) / max(1, len(a_) + len(b_)))
        log(f"   🔁 '{text[:40]}' read in two halves: {best[2]}% → {p}%")
        if p > best[2]:
            joined = np.concatenate([w1, np.zeros(int(0.12 * S3GEN_SR), dtype=np.float32), w2])
            return joined, h1 + " " + h2, p, best[3]
    return polish(best[0]), best[1], best[2], best[3]


ONES = ["", "ሓደ", "ክልተ", "ሰለስተ", "ኣርባዕተ", "ሓሙሽተ", "ሽዱሽተ", "ሸውዓተ", "ሸሞንተ", "ትሽዓተ"]
TENS = ["", "ዓሰርተ", "ዕስራ", "ሰላሳ", "ኣርብዓ", "ሓምሳ", "ሱሳ", "ሰብዓ", "ሰማንያ", "ተስዓ"]


def num_words(n):
    """Numbers → Tigrinya words (up to 999,999), so the AI reads them right: 1200 → ሓደ ሽሕን ክልተ ሚእትን."""
    n = int(n)
    if n == 0:
        return "ዜሮ"
    parts = []
    if n >= 1000:
        th = n // 1000
        parts.append(("ሽሕ" if th == 1 else num_words(th) + " ሽሕ"))
        n %= 1000
    if n >= 100:
        h = n // 100
        parts.append(("ሚእቲ" if h == 1 else ONES[h] + " ሚእቲ"))
        n %= 100
    if n >= 10:
        parts.append(TENS[n // 10])
        n %= 10
    if n:
        parts.append(ONES[n])
    return "ን ".join(parts) + ("ን" if len(parts) > 1 else "")


def normalize(text):
    text = re.sub(r"(\d),(\d{3})", r"\1\2", text)
    return re.sub(r"\d+", lambda m: num_words(m.group()), text)


# 🔤 Dec 29 (Fik: "when saying RSF it is very slow, I think because of the dot"): the names of the English letters, as Tigrinya and Amharic write them
ABC_NAMES = ("ዳብልዩ ኤክስ ኤች ኤፍ ኤል ኤም ኤን ኤስ ኤይ ኣይ አይ ጄይ ኬይ ኪው ኣር አር ዋይ ዜድ ቢ ሲ ዲ ኢ ጂ ጄ ኬ ኦ ፒ ቲ ዩ ቪ ዚ ኤ").split()
_ABC = "(?:" + "|".join(ABC_NAMES) + ")"
_PRE = "(?:[ንብዝካናከየለበስወ]|ናይ|ካብ|ናብ)?"  # to, by, of… (not every letter: "እዩ. ኣይኮነን" is two sentences). The page has the same rule: components/sentences.js
SHORT_NAME = re.compile(rf"(?<!\w){_PRE}{_ABC}(?:(?:\s*[.፡]\s*{_ABC}){{2,}}(?=\w{{0,3}}(?!\w))|\s*[.፡]\s*{_ABC}(?=[ንናምው]?(?!\w)))")


def short_names(text):
    """ኣር.ኤስ.ኤፍ → ኣር ኤስ ኤፍ: a dot between letter names is not the end of a sentence, so the voice must not stop there."""
    t = SHORT_NAME.sub(lambda m: re.sub(r"\s*[.፡]\s*", " ", m.group()), str(text))
    # the dot after the last letter ("ኣር.ኤስ.ኤፍ. ኣጥቂዑ") goes too, only when it was a dotted name and the sentence goes on
    return re.sub(rf"((?<!\w){_PRE}{_ABC}(?: {_ABC})+)\.(?=\s+\w)", r"\1", t) if t != str(text) else t


QUOTES = "\"“”„«»‹›'‘’`"


def sentences(block):
    # 🐐 Dec 17 (Lost Goat, scene 7 had no voice): quote marks are not spoken. After `ተሻቒለ!"` the split left a
    # piece that was only `"`, and the voice model crashed on it ("Expected reduction dim 1 to have non-zero size").
    # So quotes are removed, and a piece with no letters at all is never sent to the voice.
    block = re.sub("[" + re.escape(QUOTES) + "]", "", block)
    parts = re.split(r"(?<=[።?!፧.])\s+|(?<=[።?!፧])", block.strip())
    return [p.strip() for p in parts if p and re.search(r"\w", p)]


def clauses(sentence, min_words=3):
    """Split one sentence at its commas (፣ , ፤ ፥ ፦) so the voice takes a short breath there.
    A piece shorter than 3 words stays joined to its neighbour (tiny pieces sound choppy)."""
    parts = [p.strip() for p in re.split(r"(?<=[፣,፤፥፦])\s*", sentence) if p.strip()]
    out = []
    for p in parts:
        if out and (len(out[-1].split()) < min_words or len(p.split()) < min_words):
            out[-1] = out[-1] + " " + p
        else:
            out.append(p)
    return out or [sentence]


BREATH = 60  # letters: about 5 seconds of reading


def breaths(text):
    """🌬️ Dec 26: many writers use ፡ like a comma ("ሓደ፡ ክልተ፡ ሰለስተ"). It was read as a plain space, so 8 seconds came in one breath. Now it is a
    comma. In old-style writing with ፡ between ALL words it stays a space."""
    t = re.sub(r"\s*፡\s*", lambda m: "፡ " if m.group() != "፡" else "፡", str(text))
    if len(re.findall(r"፡", t)) > 0.6 * max(1, len(re.findall(r"[^\s፡]+", t))):
        return text
    return re.sub(r"፡(?=\s|$)", "፣", t)


# 🌬️ Dec 30: where a narrator may breathe when the writer put no comma: only before / after joining words, never inside a name or a number
CUT_BEFORE = {"ti": "ምኽንያቱ ምኽንያቱ፡ ስለዚ ብምኽንያት ከምኡውን ከምኡ ወይ ወይስ ሽዑ ካብኡ ግን ኮይኑ ዋላ", "am": "ምክንያቱም ስለዚህ ነገር እንዲሁም ወይም ወይስ ግን ከዚያ",
              "en": "but because which while so when although where who and", "sw": "lakini kwa ambayo ambao wakati ingawa na", "so": "laakiin sababtoo markaa halka iyo"}
CUT_AFTER = {"ti": "ድማ ግን እውን", "am": "ደግሞ ግን"}
CUT_BEFORE, CUT_AFTER = ({k: set(v.split()) for k, v in d.items()} for d in (CUT_BEFORE, CUT_AFTER))


def cut_long(part, run, lang="ti"):
    """A part longer than `run` letters with no comma in it → two or more, cut at a joining word near the middle, at least 3 words on each side.
    No such word = it stays whole: a stop in the wrong place sounds worse than a long breath."""
    w = part.split()
    if len(part) <= run or len(w) < 6:
        return [part]
    key = lambda x: re.sub(r"[^\w]", "", x).lower()
    before, after = CUT_BEFORE.get(lang, set()), CUT_AFTER.get(lang, set())
    ok = [k for k in range(3, len(w) - 2) if (key(w[k]) in before and key(w[k - 1]) not in before) or (key(w[k - 1]) in after)]
    if not ok:
        return [part]
    k = min(ok, key=lambda k: abs(len(" ".join(w[:k])) - len(part) / 2))
    left = " ".join(w[:k])
    if re.search(r"\w$", left):
        left += "፣" if lang in ("ti", "am") else ","  # (the comma tells the voice that the sentence goes on)
    return cut_long(left, run, lang) + cut_long(" ".join(w[k:]), run, lang)


def short_breaths(sentence, own, run=None, lang="ti"):
    """A long sentence is read in parts of at most ~5 seconds, cut only at its commas; short neighbours stay together (own = every comma is a cut,
    for a writer who used real commas ፣). run = the style's longest part in letters (documentary, storytelling): also cut at joining words."""
    if run:
        return [q for p in short_breaths(sentence, own, None if own else -run) for q in cut_long(p, run, lang)] if run > 0 else _joined(sentence, -run)
    if own:
        return clauses(sentence)
    return _joined(sentence, BREATH)


def _joined(sentence, most):
    out = []
    for p in clauses(sentence):
        if out and len(out[-1]) + len(p) <= most:
            out[-1] += " " + p
        else:
            out.append(p)
    return out


def read_text(text, cond, ref, cfg, temp, tune, lang="ti"):
    """One whole text in a style (worker.STYLE_TUNE) → (sound, speed for mp3(), the listening AI's scores). Films and voice tests both use this."""
    # 🎚️ the style's pace and feeling: Chatterbox reads slower with a lower cfg weight, livelier/faster with more "emotion";
    # the pause between sentences sets the calm of a documentary.
    cfg = min(0.9, max(0.15, cfg + float(tune.get("cfg_add", 0))))
    temp = min(1.0, max(0.4, temp + float(tune.get("temp_add", 0))))
    if tune.get("emo_add"):
        cond = dataclasses.replace(cond, emotion_adv=(cond.emotion_adv + float(tune["emo_add"])).clamp(0.25, 1.0))
    speed = min(1.3, max(0.8, float(tune.get("speed", 1.0))))
    # pauses are made longer by the same factor, so after the speed-up they are exactly as set
    pause = np.zeros(int(float(tune.get("gap", 0.35)) * speed * S3GEN_SR), dtype=np.float32)
    breath = np.zeros(int(float(tune.get("comma", 0)) * speed * S3GEN_SR), dtype=np.float32)
    long = np.zeros(int(float(tune.get("long") or tune.get("gap", 0.35)) * speed * S3GEN_SR), dtype=np.float32)  # 🌬️ Dec 30: storytelling waits after a question or a strong sentence (!)
    run = int(tune.get("run") or 0) or None
    pieces, scores = [], []
    mode = tune.get("comma_mode", "split")  # split: each comma piece read alone + a breath (default)
    # our listening AI checks Tigrinya only; numbers are written out in Tigrinya words only for Tigrinya
    check = lang == "ti"
    text = short_names(text)
    said = normalize(text) if lang == "ti" else text
    own = not re.search(r"፡(\s|$)", said)  # (a text with real commas ፣ only: cut at every one, as before)
    for s in sentences(breaths(said)):
        if mode == "hint":  # whole sentence, a doubled comma nudges the model to pause by itself
            s = re.sub(r"[፣,]\s*", "፣ ፣ ", s)
        cl = short_breaths(s, own, run, lang) if len(breath) and mode == "split" else [s]
        for k, c in enumerate(cl):
            w, _h, pct, _tries = say(c, cond, ref, cfg, temp, check, lang)
            pieces += [w, breath if k < len(cl) - 1 else (long if re.search(r"[?!፧]$", s) else pause)]
            if pct is not None:
                scores.append(pct)
    return (np.concatenate(pieces) if pieces else np.zeros(int(0.35 * S3GEN_SR), dtype=np.float32)), speed, scores


import sys


def main():
    items = json.load(open(sys.argv[1]))
    log(f"🎙️ {len(items)} voice item(s)")
    ask = os.environ.get("HEHU_ASK") == "1"  # 👥 Dec 25: several programs / machines share this list — ask before each part
    for it in items:
        out = Path(it["out"])
        if ask:
            print(f"ITEM_ASK {out}", flush=True)
            a = sys.stdin.readline().strip()
            if a == "stop":
                break
            if a != "yes":
                continue
        try:
            try:
                cond, ref, cfg, temp = load_card(it.get("voice", "studio_same"))
            except Exception as e:  # 👩 Dec 21: a girl's style card not made yet → her story card
                if not it.get("fallback"):
                    raise
                log(f"   ⚠️ voice card {it.get('voice')} missing ({e}) — using {it['fallback']}")
                cond, ref, cfg, temp = load_card(it["fallback"])
            wav, speed, scores = read_text(it["text"], cond, ref, cfg, temp, it.get("tune") or {}, it.get("lang") or "ti")
            out.parent.mkdir(parents=True, exist_ok=True)
            mp3(wav, out, speed)
            pct = round(float(np.mean(scores))) if scores else 0
            print(f"ITEM_DONE {out} {len(wav) / S3GEN_SR:.2f} {pct}", flush=True)
        except Exception as e:  # one bad item never stops the others
            print(f"ITEM_FAIL {out} {str(e)[:200]}", flush=True)
    log("✅ voice items done")


if __name__ == "__main__":  # voice_card.py imports this file for its models and say()
    main()
