"""💰 Dec 26: moving scenes at full GPU speed with the old way as the back-up · the film written by the GPU · No hurry videos last."""
import json
import subprocess
import sys
import textwrap
from pathlib import Path

import pytest

import worker

HERE = Path(__file__).parent


def fake_ltx(tmp_path, breaks):
    """A pretend AI video program: with offload none it runs out of memory from clip `breaks` on."""
    (tmp_path / "ltx_pipelines").mkdir()
    (tmp_path / "ltx_pipelines/__init__.py").write_text("")
    (tmp_path / "torch.py").write_text(textwrap.dedent("""
        class _C:
            class OutOfMemoryError(RuntimeError): pass
            @staticmethod
            def empty_cache(): pass
        cuda = _C; bfloat16 = 1
        def set_grad_enabled(x): pass
        class inference_mode:
            def __enter__(self): return self
            def __exit__(self, *a): return False
    """))
    (tmp_path / "ltx_pipelines/distilled.py").write_text(textwrap.dedent(f"""
        import argparse, torch
        AUTO_TILING = None
        N = [0]
        def resolve_cli_params(distilled): return None
        def default_2_stage_distilled_arg_parser(**k):
            p = argparse.ArgumentParser(); p.add_argument("--offload", dest="offload_mode"); p.add_argument("--output-path"); p.add_argument("--prompt")
            return p
        add_generated_keyframes_arg = add_keyframe_decode_arg = add_chunk_layout_args = lambda p: p
        class A(dict):
            def __getattr__(self, k): return None
        import types
        _parse = argparse.ArgumentParser.parse_args
        def parse(self, a):
            n = _parse(self, a)
            class M:
                def __getattr__(s, k): return getattr(n, k, None)
            return M()
        argparse.ArgumentParser.parse_args = parse
        def resolve_hdr_color_space(**k): return None
        def markers_from_args(*a, **k): return None, None
        def get_device(): return 0
        def vae_dtype_for_hdr(*a): return 0
        def chunk_config_from_args(a): return None
        class DistilledPipeline:
            def __init__(self, **k): self.mode = k["offload_mode"]; print("LOAD", self.mode, flush=True)
            def stream_chunks(self, **k):
                N[0] += 1
                if self.mode == "none" and N[0] >= {breaks}: raise torch.cuda.OutOfMemoryError("CUDA out of memory. Tried to allocate")
                return self.mode, 0, 0
        def encode_media_segments(chunks, **k): open(k["output_path"], "w").write(chunks)
    """))
    clips = [{"args": ["--prompt", "x", "--output-path", str(tmp_path / f"{i}.mp4")], "out": str(tmp_path / f"{i}.mp4")} for i in range(3)]
    f = tmp_path / "clips.json"
    f.write_text(json.dumps({"base": ["--offload", "none"], "clips": clips}))
    r = subprocess.run([sys.executable, str(HERE / "ltx_batch.py"), str(f)], capture_output=True, text=True, env={"PYTHONPATH": str(tmp_path), "PATH": "/usr/bin"}, cwd=tmp_path)
    return r.stdout, [(tmp_path / f"{i}.mp4").read_text() if (tmp_path / f"{i}.mp4").exists() else None for i in range(3)], r.stderr


def test_clips_run_at_full_speed(tmp_path):
    out, made, err = fake_ltx(tmp_path, 99)
    assert made == ["none"] * 3, out + err
    assert out.count("LOAD") == 1 and out.count("CLIP_TIME") == 3


def test_a_clip_that_does_not_fit_is_made_the_old_way(tmp_path):
    out, made, err = fake_ltx(tmp_path, 2)
    assert made == ["none", "cpu", "cpu"], out + err  # no clip is lost, and the slower way is kept
    assert out.count("LOAD") == 2 and "CLIP_FAIL" not in out


def test_the_film_falls_back_to_the_processor(monkeypatch, tmp_path):
    monkeypatch.setattr(worker, "_GPU_ENC", {"enc": ["-c:v", "h264_nvenc"]})
    ran = []

    def sh(cmd, **k):
        ran.append(cmd)
        if "h264_nvenc" in cmd:
            raise RuntimeError("no capable devices")
    monkeypatch.setattr(worker, "sh", sh)
    worker.write_film(["ffmpeg"], ["out.mp4"])
    worker.write_film(["ffmpeg"], ["out2.mp4"])
    assert ["h264_nvenc" in c for c in ran] == [True, False, False]


def test_scene_pieces_stay_the_same_kind():
    assert "libx264" in worker.ENC  # pieces are joined without writing them again (old ones in an edit too)
    assert worker.LTX_BASE[-2:] == ["--offload", "none"]


def test_no_hurry_videos_come_last_and_none_is_forgotten(monkeypatch):
    line = {"queue_fast/": [], "queue/": ["normal"], "queue_slow/": ["slow1", "slow2"]}
    made, helped = [], []

    class J:
        p = "studio/"
        def __init__(self, *a): pass
        def get(self, *a): return {}
        def claim(self, lines=("queue_fast/", "queue/")):
            return next((line[q].pop(0) for q in lines if line[q]), None)

    class M:
        now = {}
        def __init__(self, *a): pass
        def start(self): pass
        def say(self, **k): pass
        def bye(self): pass

    def process(jobs, jid, root):
        made.append(jid)
        if jid == "slow1":
            line["queue/"].append("new customer")  # comes while a No hurry video is made
    for name, v in {"Jobs": J, "process": process, "live_for": lambda *a: None, "fresh_helpers": lambda j: None, "safety_off": lambda m: None, "tag_new_music": lambda *a: None,
                    "IDLE_MINUTES": 0.0, "help_film": lambda m, r: "" if helped else helped.append(1) or "worked"}.items():
        monkeypatch.setattr(worker, name, v)
    monkeypatch.setattr(worker.share, "Machines", M)
    monkeypatch.setattr(worker.share, "ON", True)
    monkeypatch.setattr(worker.time, "sleep", lambda s: None)
    real = worker.Path
    monkeypatch.setattr(worker, "Path", lambda *a: real("/tmp/hehu_root") if a == ("/data/studio",) else real(*a))
    worker.main("bkt", "studio/")
    assert made == ["normal", "slow1", "new customer", "slow2"] and helped  # helping another film comes before the No hurry line
