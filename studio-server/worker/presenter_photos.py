"""🎤 HehuLab — NEW, cleaner news photos of our 5 AI presenters (Dec 14, 2026).

Why new ones (Fik: "the girl's picture is bad, it fights the news background"):
  - the first photos (Dec 8) were made with a 4-bit squeezed model → grainy, speckled skin and dress
  - the studio behind her had fake, broken TV text ("TVI ERS") and a busy screen
  - she sat small behind a big desk, so in the corner box her face was tiny and blurry
This time: the big picture model at full quality (16-bit; only its text reader is squeezed), bigger 1664x928 pictures,
closer framing (waist up, face large) and a plain, softly lit studio wall with NO text or screens.
Qwen-Image-Edit-2511 (Alibaba, Apache 2.0: commercial use OK). Runs in its own program folder /opt/qie.
  python presenter_photos.py job.json    job.json: {"work": dir, "names": [...], "seeds": [3, 4]}
Prints: PHOTO <name> <seed> <path>   (the worker saves them as versions 3 and 4)
"""
import json
import sys
import time
from pathlib import Path

import torch
from PIL import Image, ImageFilter
from diffusers import QwenImageEditPlusPipeline
from transformers import BitsAndBytesConfig as TQ
from transformers import Qwen2_5_VLForConditionalGeneration

job = json.loads(Path(sys.argv[1]).read_text())
W = Path(job["work"])
M = "Qwen/Qwen-Image-Edit-2511"
PROMPT = ("Make this same woman a professional TV news presenter. Medium close-up from the waist up, she sits at a "
          "simple modern news desk, shoulders square to the camera and looks straight into the lens, friendly calm "
          "face, mouth closed. Behind her a clean, plain, softly lit deep-blue studio wall with gentle bokeh lights. "
          "No text, no letters, no logos, no screens with writing anywhere. Keep her face, skin tone, hair and "
          "traditional dress exactly the same. Photorealistic photo, tack-sharp focus on her face, smooth clean skin "
          "texture, no grain, soft even studio lighting, 16:9 frame with her in the center.")
NEG = "text, letters, words, logo, watermark, grain, noise, speckles, blurry, low quality, distorted face, extra fingers"

t0 = time.time()
# the text reader (7B) squeezed to 4-bit barely changes the picture; the picture model itself stays full 16-bit
te = Qwen2_5_VLForConditionalGeneration.from_pretrained(
    M, subfolder="text_encoder", torch_dtype=torch.bfloat16,
    quantization_config=TQ(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.bfloat16))
pipe = QwenImageEditPlusPipeline.from_pretrained(M, text_encoder=te, torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()  # 40 GB picture model: only the part that works sits on the GPU
print(f"MODEL_READY {time.time() - t0:.0f}", flush=True)

for n in job["names"]:
    src = Image.open(W / f"{n}.jpg").convert("RGB")
    # wide 16:9 canvas: her photo big in the middle, a soft blurred copy fills the sides
    CW, CH = 1664, 928
    bg = src.resize((CW, int(CW * src.height / src.width)), Image.LANCZOS).crop((0, 0, CW, CH)).filter(ImageFilter.GaussianBlur(40))
    fg = src.resize((int(CH * src.width / src.height), CH), Image.LANCZOS)
    bg.paste(fg, ((CW - fg.width) // 2, 0))
    for seed in job.get("seeds", [3, 4]):
        t = time.time()
        try:
            img = pipe(image=[bg], prompt=PROMPT, negative_prompt=NEG, true_cfg_scale=4.0, guidance_scale=1.0,
                       num_inference_steps=50, generator=torch.Generator("cuda").manual_seed(seed),
                       height=CH, width=CW).images[0]
            out = W / f"{n}_{seed}.jpg"
            img.save(out, quality=95)
            print(f"PHOTO {n} {seed} {out} {time.time() - t:.0f}", flush=True)
        except Exception as e:
            print(f"PHOTO_FAIL {n} {seed} {str(e)[:300]}", flush=True)
