"""🖼️ HehuLab picture helpers on our GPU (Dec 14, 2026), in their own program folder /opt/up:

  python up_job.py mask    photo.jpg  mask.png    → cut the presenter out of her photo (white = her, black = studio).
        BiRefNet (MIT license). Her photo is a still picture and lip sync only moves her mouth, so ONE mask
        fits every frame of her talking video — the corner box then shows only her, standing on the news picture.
  python up_job.py upscale in.mp4     out.mp4   → 📺 4K (3840x2160): every frame made sharper and 2x bigger by
        Real-ESRGAN x2plus (BSD-3 license; x2 = 4x faster than x4), then fitted to 4K. The sound is copied unchanged.
Prints: MASK <path> · UPSCALED <path> <frames> <seconds>
"""
import json
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import torch

mode, src, dst = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
dev = "cuda"


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate", "-of", "json", str(path)], capture_output=True, text=True).stdout
    s = json.loads(out)["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(num) / float(den)


if mode == "mask":
    from PIL import Image
    from torchvision import transforms
    from transformers import AutoModelForImageSegmentation
    net = AutoModelForImageSegmentation.from_pretrained("ZhengPeng7/BiRefNet", trust_remote_code=True).to(dev).eval().half()
    img = Image.open(src).convert("RGB")
    tf = transforms.Compose([transforms.Resize((1024, 1024)), transforms.ToTensor(),
                             transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])
    with torch.no_grad():
        pred = net(tf(img).unsqueeze(0).to(dev).half())[-1].sigmoid().float().cpu()[0, 0]
    mask = Image.fromarray((pred.numpy() * 255).astype(np.uint8)).resize(img.size, Image.LANCZOS)
    mask.save(dst)
    print(f"MASK {dst}", flush=True)

elif mode == "upscale":
    from spandrel import ModelLoader
    wpath = Path("/opt/up/RealESRGAN_x2plus.pth")
    if not wpath.exists():
        urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth", wpath)
    desc = ModelLoader().load_from_file(str(wpath))
    k = int(desc.scale)
    model = desc.model.to(dev).eval().half()
    w, h, fps = probe(src)
    t0 = time.time()
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(src), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    # k times bigger, then fitted to exactly 3840x2160 (with the original sound)
    wr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w * k}x{h * k}",
                           "-r", f"{fps}", "-i", "-", "-i", str(src), "-map", "0:v", "-map", "1:a?",
                           "-vf", "scale=3840:2160:flags=lanczos,setsar=1", "-c:v", "libx264", "-preset", "medium",
                           "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", str(dst)],
                          stdin=subprocess.PIPE)
    n, size = 0, w * h * 3
    with torch.no_grad():
        while True:
            buf = rd.stdout.read(size)
            if len(buf) < size:
                break
            x = torch.from_numpy(np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy()).to(dev)
            x = x.permute(2, 0, 1).unsqueeze(0).half() / 255.0
            y = model(x).clamp(0, 1)[0].permute(1, 2, 0).mul(255).round().byte().cpu().numpy()
            wr.stdin.write(y.tobytes())
            n += 1
    wr.stdin.close()
    wr.wait()
    rd.wait()
    if wr.returncode:
        raise SystemExit("4K writing failed")
    print(f"UPSCALED {dst} {n} {time.time() - t0:.0f}", flush=True)
