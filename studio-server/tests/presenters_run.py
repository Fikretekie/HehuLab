"""Runs ON the GPU machine: turn our 5 AI teacher photos into TV-news presenter photos (HehuLab Studio).
Qwen-Image-Edit-2511 (Alibaba, Apache 2.0: commercial use OK) keeps the face, hair and dress and changes the pose and
place: facing the camera at a news desk. 2 versions per presenter + one contact sheet with all of them."""
import json, os, subprocess, sys, time
from pathlib import Path

B, J = sys.argv[1], sys.argv[2]
T0 = time.time()
W = Path("/opt/dlami/nvme/pres") if Path("/opt/dlami/nvme").exists() else Path("/data/pres")
W.mkdir(parents=True, exist_ok=True)
SRC = {  # the photos already made for the teachers (staging backup of Nov 25)
    "rodas": "backups/staging-20261125-1240/images/rodas.jpg",
    "bilen": "backups/staging-20261125-1240/images/teachers/bilen.jpg",
    "tigre": "backups/staging-20261125-1240/images/teachers/tigre.jpg",
    "kunama": "backups/staging-20261125-1240/images/teachers/kunama.jpg",
    "somali": "backups/staging-20261125-1240/images/teachers/somali.jpg",
}
PROMPT = ("Make this same woman a TV news presenter. She sits at a modern news desk in a bright TV news studio and looks "
          "straight into the camera, head and shoulders, friendly calm face with her mouth closed, hands resting on the "
          "desk. Keep her face, skin tone, hair and traditional dress exactly the same. Photorealistic, sharp, soft "
          "studio light, wide 16:9 TV frame with her in the center.")


def log(m):
    print(f"{time.strftime('%H:%M:%S')} [{int((time.time() - T0) / 60)} min] {m}", flush=True)


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError((r.stdout[-1500:] + r.stderr[-2500:]).strip())
    return r.stdout


log("📦 1/3 Installing the image editor (~5 min) and downloading Qwen-Image-Edit (~55 GB, ~10 min)...")
V = Path("/opt/qie")
sh(["uv", "venv", "-p", "3.11", str(V)])
py = str(V / "bin/python")
# ONE install from PyPI with fixed versions that fit together (tested on Dec 8 in a clean Python 3.11:
# torch 2.6.0+cu124, transformers 4.57.6, diffusers 0.38.0 -> every import below works)
sh(["uv", "pip", "install", "-p", py, "torch==2.6.0", "torchvision==0.21.0", "diffusers==0.38.0", "transformers>=4.57,<5",
    "accelerate", "bitsandbytes", "safetensors", "sentencepiece", "pillow", "huggingface_hub[hf_transfer]"])
# pre-check BEFORE the 55 GB download: if anything is missing, the log shows the real reason
r = subprocess.run([py, "-c", "import torch, transformers, diffusers; print(torch.__version__, torch.cuda.is_available(), "
                    "transformers.__version__, diffusers.__version__); import transformers.models.qwen2_5_vl.modeling_qwen2_5_vl; "
                    "from diffusers import QwenImageEditPlusPipeline, QwenImageTransformer2DModel; print('IMPORTS_OK')"],
                   capture_output=True, text=True)
log("   pre-check: " + (r.stdout.strip().replace("\n", " · ") or "(nothing)"))
if "IMPORTS_OK" not in r.stdout:
    log("❌ the image editor did not install right:\n" + r.stderr[-3000:])
    log("❌ JOB FAILED")
    sys.exit(1)
for name, key in SRC.items():
    sh(["aws", "s3", "cp", f"s3://{B}/{key}", str(W / f"{name}.jpg"), "--only-show-errors"])
log("   ✅ installed; photos: " + ", ".join(SRC))

GEN = W / "gen.py"
GEN.write_text(r'''
import sys, time, torch
from pathlib import Path
from PIL import Image, ImageFilter
W = Path(sys.argv[1]); names = sys.argv[2].split(","); prompt = sys.argv[3]
M = "Qwen/Qwen-Image-Edit-2511"
from diffusers import QwenImageEditPlusPipeline, QwenImageTransformer2DModel
from diffusers import BitsAndBytesConfig as DQ
from transformers import Qwen2_5_VLForConditionalGeneration, BitsAndBytesConfig as TQ
q = dict(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16)
t0 = time.time()
tr = QwenImageTransformer2DModel.from_pretrained(M, subfolder="transformer", quantization_config=DQ(**q), torch_dtype=torch.bfloat16)
te = Qwen2_5_VLForConditionalGeneration.from_pretrained(M, subfolder="text_encoder", quantization_config=TQ(**q), torch_dtype=torch.bfloat16)
pipe = QwenImageEditPlusPipeline.from_pretrained(M, transformer=tr, text_encoder=te, torch_dtype=torch.bfloat16)
try:
    pipe.to("cuda")
except Exception as e:  # some versions do not move 4-bit parts with .to(): let diffusers place them
    print("note: model offload", str(e)[:120], flush=True)
    pipe.enable_model_cpu_offload()
print(f"MODEL_READY {time.time() - t0:.0f}", flush=True)
for n in names:
    src = Image.open(W / f"{n}.jpg").convert("RGB")
    # a wide 16:9 canvas: her photo in the middle, a soft blurred copy behind (the editor then builds the studio)
    bg = src.resize((1344, int(1344 * src.height / src.width))).crop((0, 0, 1344, 768)).filter(ImageFilter.GaussianBlur(30))
    fg = src.resize((int(768 * src.width / src.height), 768)); bg.paste(fg, ((1344 - fg.width) // 2, 0))
    for seed in (1, 2):
        t = time.time()
        try:
            img = pipe(image=[bg], prompt=prompt, negative_prompt=" ", true_cfg_scale=4.0, guidance_scale=1.0, num_inference_steps=40,
                       generator=torch.Generator("cuda").manual_seed(seed), height=768, width=1344).images[0]
            out = W / f"{n}_news_{seed}.jpg"; img.save(out, quality=92)
            print(f"IMG_DONE {out.name} {time.time() - t:.0f}", flush=True)
        except Exception as e:
            print(f"IMG_FAIL {n}_{seed} {str(e)[:300]}", flush=True)
''')
log("🎨 2/3 Making the news photos (2 per presenter)...")
env = dict(os.environ, HF_HUB_ENABLE_HF_TRANSFER="1", HF_HOME=str(W / "hf"))
p = subprocess.Popen([py, str(GEN), str(W), ",".join(SRC), PROMPT], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
made, tail = [], []
for line in p.stdout:
    tail = (tail + [line.rstrip()])[-25:]
    if line.startswith("MODEL_READY"):
        log(f"   ✅ model ready in {line.split()[1]} s")
    elif line.startswith("IMG_DONE"):
        _, name, s = line.split()
        made.append(name)
        sh(["aws", "s3", "cp", str(W / name), f"s3://{B}/{J}/photos/{name}", "--only-show-errors"])
        log(f"   🖼️ {name} ({s} s)")
    elif line.startswith("IMG_FAIL"):
        log("   ⚠️ " + line.strip()[:300])
p.wait()
if not made:
    log("❌ no photos. Last lines:\n" + "\n".join(tail))
    log("❌ JOB FAILED")
    sys.exit(1)

log("🗂️ 3/3 One sheet with all of them...")
order = [f"{n}_news_{s}.jpg" for n in SRC for s in (1, 2)]
tiles = []
for name in order:
    src = W / name if (W / name).exists() else None
    t = W / f"t_{name}"
    label = name.replace("_news_", " · version ").replace(".jpg", "")
    if src:
        sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf",
            f"scale=672:384,drawtext=font='DejaVu Sans':text='{label}':fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6:x=12:y=12", str(t)])
    else:
        sh(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=gray:s=672x384", "-frames:v", "1", "-vf",
            f"drawtext=font='DejaVu Sans':text='{label} (failed)':fontsize=26:fontcolor=white:x=12:y=12", str(t)])
    tiles.append(t)
args = []
for t in tiles:
    args += ["-i", str(t)]
sh(["ffmpeg", "-y", "-loglevel", "error", *args, "-filter_complex",
    "".join(f"[{i}:v]" for i in range(len(tiles))) + f"xstack=inputs={len(tiles)}:layout=" +
    "|".join(f"{(i % 2) * 672}_{(i // 2) * 384}" for i in range(len(tiles))), "-q:v", "3", str(W / "all_presenters.jpg")])
sh(["aws", "s3", "cp", str(W / "all_presenters.jpg"), f"s3://{B}/{J}/photos/all_presenters.jpg", "--only-show-errors"])
log(f"✅ JOB DONE {len(made)} photos")
