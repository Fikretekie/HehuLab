"""🧑‍💼 Test (Dec 27, Fik: "let's go ahead and test both of them"): the same invented face, the same voice and the same words in two talking-avatar programs,
side by side: EchoMimic V3 Flash (Apache 2.0) and LongCat-Video-Avatar 1.6 (MIT). Only for ads, only the owner; nothing here is offered to customers yet.
worker.py calls make(); avatar_run.py is the part that runs inside each program."""
import json
import os
import re
import time
import wave
from pathlib import Path

HERE, HOME = Path(__file__).parent, Path("/opt/avatar")
TORCH = ["torch==2.6.0", "torchvision==0.21.0", "torchaudio==2.6.0", "setuptools<81"]
PROGRAMS = {
    "echo": {"name": "EchoMimic V3 Flash", "git": "https://github.com/antgroup/echomimic_v3.git", "commit": "7e89489ca51c0d008fc1963ec6c03fc5bd0b9397",
             "pip": TORCH + ["Pillow", "einops", "safetensors", "timm", "torchdiffeq", "torchsde", "decord", "numpy<2", "scikit-image", "opencv-python-headless<5",
                             "omegaconf", "SentencePiece", "imageio[ffmpeg]", "ftfy", "accelerate", "diffusers==0.35.2", "transformers==4.57.3", "moviepy==2.2.1",
                             "librosa", "pyloudnorm"],
             "files": [("alibaba-pai/Wan2.1-Fun-V1.1-1.3B-InP", "fc913c34361f4ec879e2f9c78b4f11ae50a937d1", "Wan2.1-Fun-V1.1-1.3B-InP",
                        ["Wan2.1_VAE.pth", "config.json", "configuration.json", "diffusion_pytorch_model.safetensors", "google/umt5-xxl/*",
                         "models_clip_open-clip-xlm-roberta-large-vit-huge-14.pth", "models_t5_umt5-xxl-enc-bf16.pth", "xlm-roberta-large/*"]),
                       ("BadToBest/EchoMimicV3", "311e176905a8c4c24b240b530488fe636ce4d249", "EchoMimicV3", ["echomimicv3-flash-pro/*"]),
                       ("TencentGameMate/chinese-wav2vec2-base", "3991242c806928916fff4a8c0e4f76acf661b743", "chinese-wav2vec2-base",
                        ["config.json", "preprocessor_config.json", "pytorch_model.bin"])]},
    "longcat": {"name": "LongCat Avatar 1.6", "git": "https://github.com/meituan-longcat/LongCat-Video.git", "commit": "58eb336edc5c8c63389838727e40b8c18434e54e",
                "pip": TORCH + ["numpy==1.26.4", "transformers==4.41.0", "loguru==0.7.2", "diffusers==0.35.1", "einops==0.8.0", "ftfy==6.2.0", "psutil", "regex", "tqdm",
                                "sentencepiece", "protobuf", "triton==3.2.0", "opencv-python-headless<4.12", "imageio==2.37.0", "imageio-ffmpeg==0.6.0",
                                "scipy==1.15.3", "soundfile==0.13.1", "librosa==0.11.0", "pyloudnorm==0.1.1"],
                "files": [("meituan-longcat/LongCat-Video", None, "LongCat-Video", ["tokenizer/*", "text_encoder/*", "vae/*"]),
                          ("meituan-longcat/LongCat-Video-Avatar-1.6", None, "LongCat-Video-Avatar-1.6",
                           ["base_model_int8/*", "loraA/*", "loraB/*", "scheduler/*", "whisper-large-v3/*.json", "whisper-large-v3/*.txt",
                            "whisper-large-v3/model.safetensors"])]},
}
FPS, LONGEST = 25, 113  # EchoMimic: one shot of at most 113 pictures (4.5 seconds), cut where the voice breathes


def setup(which, sh, log):
    """Program + AI files, once per machine. -> (python, folder, weights)"""
    p, folder = PROGRAMS[which], HOME / which
    code, py, weights = folder / "code", folder / "venv/bin/python", folder / "weights"
    if (folder / ".ready").exists():
        return py, code, weights
    log(f"📦 Installing {p['name']} (about 8 minutes the first time)...")
    folder.mkdir(parents=True, exist_ok=True)
    if not (code / ".git").exists():
        sh(["git", "clone", "-q", p["git"], str(code)])
    sh(["git", "checkout", "-q", p["commit"]], cwd=code)
    if not py.exists():
        sh(["uv", "venv", "-q", "-p", "3.10", str(folder / "venv")])
    sh(["uv", "pip", "install", "-q", "-p", str(py), *p["pip"]])
    for repo, rev, name, want in p["files"]:
        inc = [x for w in want for x in ("--include", w)]
        sh(["hf", "download", repo, *(["--revision", rev] if rev else []), *inc, "--local-dir", str(weights / name)],
           env=dict(os.environ, HF_HUB_ENABLE_HF_TRANSFER="1"))
    (folder / ".ready").write_text("ok")
    return py, code, weights


def shots(samples, rate, longest=LONGEST):
    """Where to cut the voice for EchoMimic: at its quietest places. -> [(first picture, number of pictures)], every number is 4 x n + 1."""
    import numpy as np
    total = int(np.ceil(len(samples) / rate * FPS))
    hop = rate // FPS
    loud = np.array([float(np.abs(samples[i * hop:(i + 1) * hop]).mean()) if len(samples[i * hop:(i + 1) * hop]) else 0.0 for i in range(total)])
    loud = np.convolve(loud, np.ones(5) / 5, "same")
    out, at = [], 0
    while total - at > longest:
        parts = -(-(total - at) // longest)
        ideal = (total - at) / parts
        options = [n for n in range(41, longest + 1, 4) if total - at - n >= 41 or total - at - n <= 0]
        n = min(options, key=lambda n: loud[min(at + n, total) - 1] * 40 / (loud.max() + 1e-9) + abs(n - ideal) / 25)
        out.append((at, n))
        at += n
    left = total - at
    out.append((at, max(41, left + (1 - left) % 4)))
    return out


def save(path, samples, rate):
    import numpy as np
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes((np.clip(samples, -1, 1) * 32767).astype("<i2").tobytes())


def run(which, items, job, photo, work, sh, log):
    py, code, weights = setup(which, sh, log)
    f = work / f"{which}.json"
    f.write_text(json.dumps({"photo": str(photo), "prompt": job["prompt"], "items": items, "weights": str(weights), "size": job.get("size") or "480p"}))
    t = time.time()
    out = sh([str(py), str(HERE / "avatar_run.py"), which, str(f)], cwd=code,
             env=dict(os.environ, PYTORCH_CUDA_ALLOC_CONF="expandable_segments:True", TOKENIZERS_PARALLELISM="false"))
    took = [float(x) for x in re.findall(r"^TOOK (\d+)", out, re.M)]
    gb = re.search(r"^MEMORY ([\d.]+)", out, re.M)
    return {"drawing_s": round(took[-1]) if took else None, "all_s": round(time.time() - t), "gpu_gb": float(gb[1]) if gb else None}


def finish(parts, sound, seconds, dst, sh, work):
    """The shots behind each other, the real voice on top, 720 x 1280 for the phone (every second EchoMimic shot stands a little closer = a cut, not a jump)."""
    ins, vf = [], []
    for i, p in enumerate(parts):
        ins += ["-i", str(p)]
        z = 1.12 if i % 2 else 1.0
        vf.append(f"[{i}:v]scale={int(720 * z)}:{int(1280 * z)}:force_original_aspect_ratio=increase:flags=lanczos,crop=720:1280:(iw-720)/2:(ih-1280)/4,"
                  f"unsharp=5:5:0.5:5:5:0,setsar=1,fps={FPS}[v{i}]")
    sh(["ffmpeg", "-y", "-loglevel", "error", *ins, "-i", str(sound), "-filter_complex",
        ";".join(vf) + ";" + "".join(f"[v{i}]" for i in range(len(parts))) + f"concat=n={len(parts)}:v=1:a=0[v]", "-map", "[v]", "-map", f"{len(parts)}:a",
        "-t", f"{seconds:.3f}", "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart", str(dst)])


def make(job, photo, voice, work, sh, log, say, upload):
    """-> (keys, report). One program that fails never takes the other one with it."""
    import numpy as np
    rate, raw = 16000, work / "voice16.wav"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(voice), "-ar", str(rate), "-ac", "1", str(raw)])
    with wave.open(str(raw)) as w:
        sound = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    seconds, report, keys = len(sound) / rate, {"seconds": round(len(sound) / rate, 1), "programs": {}}, []
    pic = work / "face.png"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(photo), "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", str(pic)])
    for step, which in enumerate(job.get("programs") or ["echo", "longcat"]):
        name = PROGRAMS[which]["name"]
        say(20 + 40 * step, f"{name}: installing, then making the avatar talk (about 15 to 20 minutes)")
        try:
            if which == "echo":
                items = []
                for i, (at, n) in enumerate(shots(sound, rate)):
                    a = int(at / FPS * rate)
                    piece = sound[a:a + int(n / FPS * rate)]
                    piece = np.concatenate([piece, np.zeros(int((n / FPS + 0.03) * rate) - len(piece), np.float32)])
                    save(work / f"echo_{i}.wav", piece, rate)
                    items.append({"wav": str(work / f"echo_{i}.wav"), "out": str(work / f"echo_{i}.mp4")})
            else:
                full = work / "long.wav"  # (a little quiet at the end: its last picture is never shorter than the voice)
                save(full, np.concatenate([sound, np.zeros(rate // 4, np.float32)]), rate)
                items = [{"wav": str(full), "out": str(work / "longcat_raw.mp4")}]
            r = run(which, items, job, pic, work, sh, log)
            dst = work / f"{which}.mp4"
            finish([x["out"] for x in items], voice, seconds, dst, sh, work)
            keys.append(upload(dst))
            log(f"✅ {name}: {seconds:.1f} s of talking, drawn in {r['drawing_s']} s, everything {r['all_s']} s, {r['gpu_gb']} GB")
        except Exception as e:
            r = {"error": str(e)[-1200:]}
            log(f"⚠️ {name}: {str(e)[-600:]}")
        report["programs"][which] = {"name": name, **r}
        say(20 + 40 * (step + 1), f"{name}: " + ("did not work" if r.get("error") else "ready"), report)
    return keys, report


def talk(photo, wavs, prompt, work, sh, log, done=lambda i, mp4: None):
    """🧑‍💼 The avatar of an ad: one invented face says every wav (one shot each) -> [mp4 720 x 1280]. LongCat (Fik's choice, Dec 27); EchoMimic when it fails.
    🐞 Jan 1: every wav is its OWN run of the program. LongCat can start only once in one run ("default process group twice"), so every ad where the presenter
    opened and closed lost LongCat. done(i, mp4) = this shot is ready: the caller keeps it, a later failure never costs it again."""
    import numpy as np
    rate, sounds = 16000, []
    pic = work / "face.png"
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(photo), "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920", str(pic)])
    for i, f in enumerate(wavs):
        raw = work / f"talk_{i}_16.wav"
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(f), "-ar", str(rate), "-ac", "1", str(raw)])
        with wave.open(str(raw)) as w:
            sounds.append(np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768)
    why, out, programs = [], [], ["longcat", "echo"]
    for i, s in enumerate(sounds):
        while programs:
            which = programs[0]
            try:
                mine = []
                for j, (at, n) in enumerate([(0, None)] if which == "longcat" else shots(s, rate)):
                    a = int(at / FPS * rate)
                    piece = s[a:] if n is None else s[a:a + int(n / FPS * rate)]
                    pad = rate // 4 if n is None else int((n / FPS + 0.03) * rate) - len(piece)
                    save(work / f"{which}_{i}_{j}.wav", np.concatenate([piece, np.zeros(max(0, pad), np.float32)]), rate)
                    mine.append({"wav": str(work / f"{which}_{i}_{j}.wav"), "out": str(work / f"{which}_{i}_{j}.mp4")})
                r = run(which, mine, {"prompt": prompt}, pic, work, sh, log)
                dst = work / f"avatar_{i}.mp4"
                finish([x["out"] for x in mine], wavs[i], len(s) / rate, dst, sh, work)
            except Exception as e:
                why.append(f"{PROGRAMS[which]['name']}: {str(e)[:400]}")  # (the real reason stands first, see why_failed)
                log(f"⚠️ {why[-1]}")
                programs.pop(0)  # (it is not asked again for the other shots)
                continue
            out.append(dst)
            log(f"✅ presenter {i + 1} of {len(sounds)} ({PROGRAMS[which]['name']}): {len(s) / rate:.1f} s of talking, drawn in {r['drawing_s']} s, everything {r['all_s']} s, {r['gpu_gb']} GB")
            done(i, dst)
            break
        else:
            raise RuntimeError("the avatar could not talk: " + " | ".join(why))
    return out
