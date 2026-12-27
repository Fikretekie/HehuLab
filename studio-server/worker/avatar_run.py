"""🧑‍💼 One talking avatar on the GPU (Dec 27, ads only). Runs INSIDE the program's own folder and Python:
  python avatar_run.py longcat <job.json>     LongCat-Video-Avatar 1.6 (MIT), its small INT8 version, 8 steps
  python avatar_run.py echo    <job.json>     EchoMimic V3 Flash (Apache 2.0), 8 steps
job.json: {"photo", "prompt", "items": [{"wav", "out"}], "weights", "size": "480p"}
The programs' own files are not changed; what does not fit our machine is replaced here while it runs:
  · flash_attn (needs a long build on the machine) → the same attention built into PyTorch
  · LongCat's voice cleaner → left out, our AI voice is already clean (and its license is not clear)
  · LongCat's loading: the big empty model took ~54 GB of normal memory (we have 64) → the big empty parts take none
  · the text reader and the listening part leave the graphics memory when they are done
Prints: TOOK <seconds of drawing> <out> · MEMORY <peak GB>
"""
import json
import os
import sys
import time
import types


def attention_from_torch():
    """`import flash_attn` finds this: the same two functions, made with PyTorch's own fast attention."""
    import importlib.machinery
    import torch
    import torch.nn.functional as F
    import diffusers  # noqa: F401  (they look for the real flash_attn when they start: they must not find ours)
    import transformers  # noqa: F401

    def one(q, k, v, scale=None):  # [B, S, H, D]
        return F.scaled_dot_product_attention(q.transpose(1, 2), k.transpose(1, 2), v.transpose(1, 2), scale=scale).transpose(1, 2).contiguous()

    def flash_attn_func(q, k, v, dropout_p=0.0, softmax_scale=None, **_):
        return one(q, k, v, softmax_scale)

    def flash_attn_varlen_func(q, k, v, cu_seqlens_q, cu_seqlens_k, max_seqlen_q=None, max_seqlen_k=None, dropout_p=0.0, softmax_scale=None, **_):
        a, b = cu_seqlens_q.tolist(), cu_seqlens_k.tolist()
        return torch.cat([one(q[a[i]:a[i + 1]][None], k[b[i]:b[i + 1]][None], v[b[i]:b[i + 1]][None], softmax_scale)[0] for i in range(len(a) - 1)])
    m = types.ModuleType("flash_attn")
    m.__spec__ = importlib.machinery.ModuleSpec("flash_attn", None)
    m.flash_attn_func, m.flash_attn_varlen_func = flash_attn_func, flash_attn_varlen_func
    sys.modules["flash_attn"] = m


def no_voice_cleaner():
    """LongCat asks for audio_separator (takes the singer out of a song). Our voice has no music: it is read as it is."""
    class Separator:
        onnx_execution_provider = []

        def __init__(self, *a, **k):
            pass

        def load_model(self, *a, **k):
            pass
    names = ["audio_separator", "audio_separator.separator", "audio_separator.separator.uvr_lib_v5"]
    mods = [types.ModuleType(n) for n in names]
    for n, m in zip(names, mods):
        m.__path__ = []
        sys.modules[n] = m
    mods[1].Separator = Separator
    mods[2].spec_utils = types.ModuleType("spec_utils")


def light_loading():
    """The empty model is made without its big empty tables (they are thrown away a moment later for the small INT8 ones)."""
    import torch
    from longcat_video.modules import quantization
    real_load, Linear = quantization.load_quantized_dit, torch.nn.Linear
    real_init = Linear.__init__

    def init(self, in_features, out_features, bias=True, device=None, dtype=None):
        if device is None and in_features * out_features > 1_000_000:  # (the small last layer stays a real one)
            device = "meta"
        real_init(self, in_features, out_features, bias=bias, device=device, dtype=dtype)

    def load(*a, **k):
        Linear.__init__ = init
        try:
            dit = real_load(*a, **k)
        finally:
            Linear.__init__ = real_init
        left = [n for n, p in list(dit.named_parameters()) + list(dit.named_buffers()) if p.is_meta]
        assert not left, f"parts without weights: {left[:5]}"
        return dit
    return load


def longer_than_the_film(wav, out, seconds):
    """(first real run, Dec 27: the sound was 1.5 s shorter than the film LongCat drew, its saving stopped and a finished film was lost)"""
    import wave
    with wave.open(wav) as r, wave.open(out, "wb") as w:
        w.setparams(r.getparams())
        data, size = r.readframes(r.getnframes()), r.getsampwidth() * r.getnchannels()
        w.writeframes(data + b"\0" * (size * max(0, int((seconds + 1) * r.getframerate()) - r.getnframes())))


def memory(torch):
    print(f"MEMORY {torch.cuda.max_memory_reserved() / 2**30:.1f}", flush=True)


def longcat(job):
    os.environ.update(RANK="0", WORLD_SIZE="1", LOCAL_RANK="0", MASTER_ADDR="127.0.0.1", MASTER_PORT="29511")
    sys.path.insert(0, os.getcwd())
    attention_from_torch()
    no_voice_cleaner()
    import librosa
    import numpy as np
    import torch
    import run_demo_avatar_single_audio_to_video as demo
    demo.load_quantized_dit = light_loading()

    def as_it_is(_, path, sample_rate=16000, duration=None, **k):
        s, _sr = librosa.load(path, sr=sample_rate, mono=True)
        return (s[:int(duration * sample_rate)] if duration else s).astype(np.float32), sample_rate
    demo.separate_vocals = as_it_is

    Pipe, clock = demo.LongCatVideoAvatarPipeline, {"s": 0.0}
    real_words, real_listen = Pipe.encode_prompt, Pipe.get_audio_embedding
    words = {}

    def encode_prompt(self, *a, **k):
        key = repr((a, sorted((x, str(y)) for x, y in k.items())))
        if key not in words:
            self.text_encoder.to(self.device)
            words[key] = real_words(self, *a, **k)
            self.text_encoder.to("cpu")
            torch.cuda.empty_cache()
        return words[key]

    def listen(self, *a, **k):
        out = real_listen(self, *a, **k)
        self.audio_encoder.to("cpu")
        torch.cuda.empty_cache()
        return out

    def to(self, device):
        """(like theirs, but the text reader waits in normal memory)"""
        self.device = device
        self.dit = self.dit.to(device)
        for net in (getattr(self.dit, "lora_dict", None) or {}).values():
            for lora in net.loras:
                lora.to(device)
        self.vae = self.vae.to(device)
        return self
    Pipe.encode_prompt, Pipe.get_audio_embedding, Pipe.to = encode_prompt, listen, to
    for name in ("generate_ai2v", "generate_avc"):
        def timed(real):
            def run(self, *a, **k):
                t = time.time()
                out = real(self, *a, **k)
                clock["s"] += time.time() - t
                print(f"   part ready in {time.time() - t:.0f} s", flush=True)
                return out
            return run
        setattr(Pipe, name, timed(getattr(Pipe, name)))
    for it in job["items"]:
        sec = librosa.get_duration(path=it["wav"])
        parts = max(1, int(np.ceil((sec * 25 - 93) / 80)) + 1)
        folder = os.path.splitext(it["out"])[0] + "_parts"
        ask, sound = folder + ".json", folder + ".wav"
        longer_than_the_film(it["wav"], sound, (93 + 80 * (parts - 1)) / 25)
        json.dump({"prompt": job["prompt"], "cond_image": job["photo"], "cond_audio": {"person1": sound}}, open(ask, "w"))
        sys.argv = ["avatar", "--context_parallel_size=1", f"--checkpoint_dir={job['weights']}/LongCat-Video-Avatar-1.6", "--stage_1=ai2v",
                    f"--input_json={ask}", f"--num_segments={parts}", "--ref_img_index=10", "--mask_frame_range=0", "--use_distill", "--use_int8",
                    "--lora_path=loraB/lora.safetensors", "--model_type=avatar-v1.6", "--mix_steps=4", "--mix_alpha=1.0",
                    f"--resolution={job.get('size') or '480p'}", f"--output_dir={folder}"]
        demo.generate(demo._parse_args())
        made = os.path.join(folder, "ai2v_demo_1.mp4" if parts == 1 else f"video_continue_{parts}.mp4")
        os.replace(made, it["out"])
        print(f"TOOK {clock['s']:.0f} {it['out']}", flush=True)
    memory(torch)


def echo(job):
    sys.path.insert(0, os.getcwd())
    import torch
    import infer_flash as flash
    Pipe, w = flash.WanFunInpaintAudioPipeline, job["weights"]
    real, clock, kept = Pipe.__call__, {"s": 0.0}, {}

    def run(self, *a, **k):
        t = time.time()
        out = real(self, *a, **k)
        clock["s"] += time.time() - t
        print(f"   part ready in {time.time() - t:.0f} s", flush=True)
        return out
    Pipe.__call__ = run

    class Once:
        """The big parts are read from the disk once, not again for every sentence."""
        def __init__(self, real):
            self.real = real

        def from_pretrained(self, *a, **k):
            key = (self.real.__name__, str(a))
            if key not in kept:
                kept[key] = self.real.from_pretrained(*a, **k)
            return kept[key]
    for name in ("WanT5EncoderModel", "CLIPModel", "AutoencoderKLWan"):
        setattr(flash, name, Once(getattr(flash, name)))
    for it in job["items"]:
        folder = os.path.splitext(it["out"])[0] + "_parts"
        sys.argv = ["avatar", "--config_path", "config/config.yaml", "--model_name", f"{w}/Wan2.1-Fun-V1.1-1.3B-InP",
                    "--transformer_path", f"{w}/EchoMimicV3/echomimicv3-flash-pro/diffusion_pytorch_model.safetensors",
                    "--wav2vec_model_dir", f"{w}/chinese-wav2vec2-base", "--save_path", folder, "--image_path", job["photo"], "--audio_path", it["wav"],
                    "--prompt", job["prompt"], "--video_length", "137", "--num_inference_steps", "8", "--guidance_scale", "4",
                    "--audio_guidance_scale", "2", "--sample_size", "768", "768", "--seed", "43"]
        flash.main()
        name = os.path.basename(job["photo"]).split(".")[0]
        os.replace(os.path.join(folder, f"{name}_output.mp4"), it["out"])
        print(f"TOOK {clock['s']:.0f} {it['out']}", flush=True)
    memory(torch)


if __name__ == "__main__":
    {"longcat": longcat, "echo": echo}[sys.argv[1]](json.load(open(sys.argv[2])))
