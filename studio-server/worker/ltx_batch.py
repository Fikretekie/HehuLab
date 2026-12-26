"""HehuLab Studio worker — video part (runs inside the LTX-2 project with `uv run python ltx_batch.py clips.json`).

Loads LTX-2.5 ONCE and makes many clips, instead of reloading the 66 GB model for every clip (the Dec 7 test
reloaded each time: ~3.5 minutes a clip). It follows ltx_pipelines.distilled.main() step by step.

clips.json = {"base": [model flags...], "clips": [{"args": ["--prompt", "...", "--num-frames", "121",
              "--output-path", "/x/clip.mp4", ("--image", "/x/pic.jpg", "0", "1.0")], "out": "/x/clip.mp4"}, ...]}
Prints "CLIP_DONE <out>" or "CLIP_FAIL <out> <reason>" per clip; worker.py falls back to the plain CLI if
this whole program fails to start.
"""
import gc
import json
import logging
import sys
import time

import torch
import ltx_pipelines.distilled as D

logging.basicConfig(level=logging.WARNING)
spec = json.load(open(sys.argv[1]))
base, clips = spec["base"], spec["clips"]
if not clips:
    sys.exit(0)

# the parser reads the checkpoint named on the command line, so give it the first clip's full command line
sys.argv = ["ltx_batch"] + base + clips[0]["args"]
params = D.resolve_cli_params(distilled=True)
parser = D.add_chunk_layout_args(D.add_keyframe_decode_arg(D.add_generated_keyframes_arg(
    D.default_2_stage_distilled_arg_parser(params=params, supports_auto_duration=True))))

# 🧊 Dec 12: LTX's own main() runs under @torch.inference_mode(). Without it, with --offload cpu the streamed weights
# (made in inference mode) meet autograd and every clip failed: "Inference tensors cannot be saved for backward".
torch.set_grad_enabled(False)
_infer = torch.inference_mode()
_infer.__enter__()

pipe = None


def out_of_memory(e):
    return isinstance(e, torch.cuda.OutOfMemoryError) or "out of memory" in str(e).lower()


def make(clip):
    global pipe
    args = parser.parse_args(base + clip["args"])
    hdr = D.resolve_hdr_color_space(images=args.images, hdr=args.hdr)
    video_marker, audio_marker = D.markers_from_args(args, device=D.get_device(), color_space=hdr)
    if pipe is None:
        pipe = D.DistilledPipeline(
            model_paths=args.model_paths,
            spatial_upsampler_path=args.spatial_upsampler_path,
            loras=tuple(args.lora) if args.lora else (),
            quantization=args.quantization,
            compilation_config=args.compile,
            offload_mode=args.offload_mode,
            prompt_enhancer_gemma_root=args.prompt_enhancer_gemma_root,
            diffvae_optimization=args.diffvae_optimization,
        )
    chunks, _, _ = pipe.stream_chunks(
        prompt=args.prompt, seed=args.seed, height=args.height, width=args.width,
        num_frames=args.num_frames, frame_rate=args.frame_rate, images=args.images,
        vae_dtype=D.vae_dtype_for_hdr(hdr, torch.bfloat16), color_space=hdr,
        enhance_prompt=args.enhance_prompt, enhance_static_cache=args.enhance_static_cache,
        tiling_config=D.AUTO_TILING, generated_keyframes=args.num_generated_keyframes,
        decode_with_keyframes=args.decode_with_keyframes, chunk_config=D.chunk_config_from_args(args),
    )
    D.encode_media_segments(chunks, fps=args.frame_rate, output_path=args.output_path, video_chunks_number=None,
                            color_space=hdr, video_marker=video_marker, audio_marker=audio_marker)


for clip in clips:
    out = clip["out"]
    if spec.get("ask"):  # 👥 Dec 25: another GPU machine may have taken this clip already
        print(f"CLIP_ASK {out}", flush=True)
        a = sys.stdin.readline().strip()
        if a == "stop":
            break
        if a != "yes":
            continue
    try:
        t0, again = time.time(), False
        try:
            make(clip)
        except Exception as e:
            if not out_of_memory(e) or base[-2:] == ["--offload", "cpu"]:
                raise
            again = True  # (made again outside this block: the error itself keeps the GPU memory busy)
        if again:  # 💰 Dec 26: too big for the GPU at full speed → the old, slower way for this clip and all the next ones
            print("⚠️ the AI video model does not fit on the GPU at full speed — using the slower way", flush=True)
            pipe, base = None, base[:-1] + ["cpu"]
            gc.collect()
            torch.cuda.empty_cache()
            make(clip)
        print(f"CLIP_TIME {time.time() - t0:.0f} s ({base[-1]})", flush=True)
        print(f"CLIP_DONE {out}", flush=True)
    except Exception as e:  # one bad clip never stops the others
        import traceback
        where = " | ".join(traceback.format_exc().strip().splitlines()[-4:])[-300:]
        print(f"CLIP_FAIL {out} {type(e).__name__}: {str(e)[:200]} @ {where}", flush=True)
        if pipe is None:
            raise  # the model itself did not load: let worker.py use the plain CLI instead
