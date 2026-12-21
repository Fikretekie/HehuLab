"""🎨 HehuLab — our AI draws pictures for scenes that have none (Dec 15, 2026), on our GPU.

FLUX.1-schnell (Black Forest Labs, Apache 2.0: commercial use OK), 4 steps → a few seconds per picture.
Runs in its own program folder /opt/img:   python img_job.py job.json
job.json: {"items": [{"prompt": "...", "out": "/path/pic.jpg", "seed": 1}], "style": "photo" | "cartoon"}
Prints: IMG <out> <seconds>   ·   IMG_FAIL <out> <reason>
"""
import json
import sys
import time
from pathlib import Path

import torch
from diffusers import FluxPipeline

job = json.loads(Path(sys.argv[1]).read_text())
STYLE = {
    "photo": "Photorealistic cinematic photo, natural light, sharp focus, rich detail, true skin tones. ",
    "cartoon": "Bright 2D cartoon illustration in a children's animated film style, friendly round shapes, clean lines. ",
    "bible": "A classic painted Bible illustration in natural, true-to-life daylight colors (not golden, no orange tint), soft oil-painting texture, reverent and gentle, ancient Middle Eastern clothing and places. ",
    "book": "A soft watercolor children's picture-book illustration, gentle colors, warm and friendly, original characters only. ",
}.get(job.get("style", "photo"), "Photorealistic cinematic photo, natural light, sharp focus. ")
END = " One single picture, no collage, no split screen, no panels. No text, no letters, no words, no watermark, no logo."

t0 = time.time()
pipe = FluxPipeline.from_pretrained("black-forest-labs/FLUX.1-schnell", torch_dtype=torch.bfloat16)
pipe.enable_model_cpu_offload()  # fits next to nothing else on the 48 GB GPU, and keeps memory safe
print(f"MODEL_READY {time.time() - t0:.0f}", flush=True)
i2i = None
for it in job["items"]:
    t = time.time()
    try:
        if it.get("init"):  # ✨ Dec 18: a light repaint of an existing picture (quality sync), same size
            from diffusers import FluxImg2ImgPipeline
            from PIL import Image
            if i2i is None:
                i2i = FluxImg2ImgPipeline.from_pipe(pipe)
            init = Image.open(it["init"]).convert("RGB")
            w, h = (init.width // 16) * 16, (init.height // 16) * 16
            init = init.resize((w, h))
            img = i2i(STYLE + "rich light, fine painted detail. " + it["prompt"].strip() + END, image=init,
                      strength=float(it.get("strength", 0.28)), num_inference_steps=8, guidance_scale=0.0,
                      max_sequence_length=256, height=h, width=w,
                      generator=torch.Generator("cpu").manual_seed(int(it.get("seed", 1)))).images[0]
            img.save(it["out"], quality=95)
            print(f"IMG {it['out']} {time.time() - t:.1f}", flush=True)
            continue
        img = pipe(STYLE + it["prompt"].strip() + END, num_inference_steps=4, guidance_scale=0.0,
                   max_sequence_length=256, height=768, width=1344,
                   generator=torch.Generator("cpu").manual_seed(int(it.get("seed", 1)))).images[0]
        img.save(it["out"], quality=93)
        print(f"IMG {it['out']} {time.time() - t:.1f}", flush=True)
    except Exception as e:
        print(f"IMG_FAIL {it['out']} {str(e)[:200]}", flush=True)
