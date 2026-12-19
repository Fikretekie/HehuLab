"""🎼 HehuLab AI music (Dec 13, 2026): a NEW instrumental song for one video, made on our GPU.

Model: ACE-Step 1.5 XL turbo (diffusers AceStepPipeline) — weights MIT, text encoder (Qwen3-Embedding) Apache 2.0,
so the songs may be used in videos we sell. No vocals (instrumental only), so no lyrics problems.
Run by the GPU worker in its own program folder (/opt/music):  python music_job.py job.json
job.json: {"genre": "jazz", "idea": "warm evening in Asmara", "seconds": 95, "out": "/path/music.wav", "seed": 7}
Prints: MUSIC <out> <seconds>
"""
import json
import sys
from pathlib import Path

import soundfile as sf
import torch
from diffusers import AceStepPipeline

GENRES = {  # what the customer picks -> words the music model understands well
    "jazz": "smooth jazz, piano, upright bass, soft brushed drums, saxophone",
    "country": "country, acoustic guitar, banjo, light fiddle, warm and relaxed",
    "slowrock": "slow rock ballad, clean electric guitar, soft drums, emotional",
    "pop": "upbeat pop, bright synths, catchy, modern drums",
    "afrobeat": "afrobeat, African percussion, groovy bass, joyful guitars",
    "reggae": "reggae, offbeat guitar skank, warm bass, relaxed",
    "hiphop": "lo-fi hip hop beat, mellow keys, soft vinyl crackle",
    "classical": "classical orchestra, strings, gentle piano, cinematic",
    "cinematic": "cinematic film score, strings, soft drums, hopeful build",
    "eritrean": "East African traditional, krar lyre, kebero drum, 6/8 rhythm, joyful",
    "kids": "playful children's cartoon music, xylophone, ukulele, happy whistling",
    "calm": "calm ambient, soft piano and pads, peaceful",
    # 🎼 Dec 18
    "biblical": "ancient Middle Eastern, oud, ney flute, frame drum, soft strings, reverent",
    "ethiopian": "Ethiopian traditional, masenqo, kirar, kebero, warm, pentatonic",
    "waltz": "gentle waltz in 3/4, strings and piano, elegant",
    "piano": "solo calm piano, soft and warm, slow",
}

job = json.loads(Path(sys.argv[1]).read_text())
genre = GENRES.get(job.get("genre"), GENRES["calm"])
idea = str(job.get("idea") or "").strip()[:200]
seconds = float(min(240.0, max(10.0, float(job.get("seconds") or 60))))  # longer videos loop the song softly
prompt = f"{genre}{', ' + idea if idea else ''}. Instrumental background music for a video, no vocals, clean mix."

pipe = AceStepPipeline.from_pretrained("ACE-Step/acestep-v15-xl-turbo-diffusers", torch_dtype=torch.bfloat16).to("cuda")
try:
    pipe.vae.enable_tiling()  # keeps memory low for long songs
except Exception:
    pass
gen = torch.Generator("cuda").manual_seed(int(job.get("seed") or 7))
with torch.inference_mode():
    audio = pipe(prompt=prompt, lyrics="[Instrumental]", audio_duration=seconds, generator=gen).audios
wav = audio[0].T.cpu().float().numpy()  # (samples, 2) stereo, 48 kHz
sf.write(job["out"], wav, pipe.sample_rate)
print(f"MUSIC {job['out']} {len(wav) / pipe.sample_rate:.1f}", flush=True)
