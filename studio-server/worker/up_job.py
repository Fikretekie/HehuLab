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
    # ⚡ Dec 19 (Ebed-Melech 4K took 4+ hours): since videos are Full HD, x2 makes 3840x2160 frames (4x the work of 720p)
    # and the CPU encoder (libx264 medium) was the slowest part. Now: frames in batches on the GPU, the GPU's own
    # encoder (NVENC) when it works, PROGRESS lines for the live card, and a time limit — if the AI sharpening would
    # take longer than the limit, the rest of the video is made 4K by the fast way (lanczos + light sharpen), so a
    # customer never waits hours. Prints: PROGRESS <done> <total> <seconds_left> · UPSCALED <path> <frames> <s> [fast]
    import threading
    import queue
    limit_s = float(sys.argv[4]) * 60 if len(sys.argv) > 4 else 45 * 60
    w, h, fps = probe(src)
    try:
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)],
                                   capture_output=True, text=True).stdout.strip() or 0)
    except ValueError:
        dur = 0
    total = max(1, int(dur * fps))

    def gpu_encoder():
        """h264_nvenc if this machine's ffmpeg + driver can really use it (a 1-second test), else the CPU (faster preset)."""
        t = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=3840x2160:r=30:d=1",
                            "-c:v", "h264_nvenc", "-f", "null", "-"], capture_output=True)
        if t.returncode == 0:
            return ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "19", "-b:v", "0"]
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]

    enc = gpu_encoder()
    print(f"ENCODER {enc[1]}", flush=True)

    def fast_4k(out):
        """The fast way: lanczos 2x + a light sharpen, encoded on the GPU when possible (about real time)."""
        r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(src), "-vf",
                            "scale=3840:2160:flags=lanczos,unsharp=5:5:0.6:5:5:0.0,setsar=1", *enc, "-pix_fmt", "yuv420p",
                            "-c:a", "copy", "-movflags", "+faststart", str(out)], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("4K (fast) failed: " + r.stderr[-400:])

    from spandrel import ModelLoader
    wpath = Path("/opt/up/RealESRGAN_x2plus.pth")
    if not wpath.exists():
        urllib.request.urlretrieve("https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth", wpath)
    desc = ModelLoader().load_from_file(str(wpath))
    k = int(desc.scale)
    model = desc.model.to(dev).eval().half().to(memory_format=torch.channels_last)
    t0 = time.time()
    rd = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(src), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                          stdout=subprocess.PIPE)
    wr = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w * k}x{h * k}",
                           "-r", f"{fps}", "-i", "-", "-i", str(src), "-map", "0:v", "-map", "1:a?",
                           "-vf", "scale=3840:2160:flags=lanczos,setsar=1", *enc, "-pix_fmt", "yuv420p", "-c:a", "copy",
                           "-movflags", "+faststart", str(dst)], stdin=subprocess.PIPE)
    size, B = w * h * 3, 4
    inq, outq = queue.Queue(maxsize=16), queue.Queue(maxsize=16)

    def reader():  # decoding runs beside the GPU work
        while True:
            buf = rd.stdout.read(size)
            if len(buf) < size:
                inq.put(None)
                return
            inq.put(buf)

    def writer():  # encoding runs beside the GPU work too
        while True:
            y = outq.get()
            if y is None:
                return
            try:
                wr.stdin.write(y)
            except BrokenPipeError:
                return

    threading.Thread(target=reader, daemon=True).start()
    wt = threading.Thread(target=writer, daemon=True)
    wt.start()
    n, last, done_reading, too_slow = 0, 0.0, False, False
    with torch.no_grad():
        while not done_reading:
            batch = []
            while len(batch) < B:
                buf = inq.get()
                if buf is None:
                    done_reading = True
                    break
                batch.append(np.frombuffer(buf, np.uint8).reshape(h, w, 3))
            if not batch:
                break
            x = torch.from_numpy(np.stack(batch)).to(dev, non_blocking=True).permute(0, 3, 1, 2).half().div(255.0)
            x = x.contiguous(memory_format=torch.channels_last)
            y = model(x).clamp(0, 1).mul(255).round().byte().permute(0, 2, 3, 1).cpu().numpy()
            for f in y:
                outq.put(f.tobytes())
            n += len(batch)
            spent = time.time() - t0
            left = spent / max(1, n) * max(0, total - n)
            if time.time() - last > 30:
                print(f"PROGRESS {n} {total} {left:.0f}", flush=True)
                last = time.time()
            if n >= 120 and spent + left > limit_s:  # ⏱️ would take too long: finish by the fast way
                too_slow = True
                break
    outq.put(None)
    wt.join()
    try:
        wr.stdin.close()
    except BrokenPipeError:
        pass
    wr.wait()
    rd.kill()
    if too_slow:
        print(f"TOO_SLOW {n} {total}", flush=True)
        fast_4k(dst)
        print(f"UPSCALED {dst} {total} {time.time() - t0:.0f} fast", flush=True)
    else:
        if wr.returncode:
            fast_4k(dst)  # the GPU encoder failed half-way: the fast way still gives a 4K video
            print(f"UPSCALED {dst} {n} {time.time() - t0:.0f} fast", flush=True)
        else:
            print(f"UPSCALED {dst} {n} {time.time() - t0:.0f}", flush=True)
