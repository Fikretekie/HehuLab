"""🎵 Music "hearing" (Dec 17, 2026 — Fik: "I need the AI to select soft music, and for action, action music or drums").

The Studio's music picker only knew folder names, so a rocky song in 📣 Ads could land under a soft store ad. This
listens to each song once (ffmpeg → numbers; no extra libraries) and saves on the song:
  feel  = "soft" | "medium" | "energetic"
  drums = True when the song has a strong steady beat (kicks/snares)
  bpm, energy (0–100) — shown to the owner
The owner can correct feel / drums with one click on the Music tab (then `feel_by` = "owner" and we never overwrite it).

Used by: the GPU worker (new songs, at start) and deploy/music_feel.sh (all songs, from CloudShell).
"""
import subprocess

import numpy as np

SR = 11025          # enough for loudness, beat and brightness
SECONDS = 75        # listen to 75 s from 20 s in (skips quiet intros)


def _pcm(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "20", "-t", str(SECONDS), "-i", str(path),
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    y = np.frombuffer(raw, dtype=np.float32)
    if len(y) < SR * 10:  # a short song: listen from the start
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-t", str(SECONDS), "-i", str(path), "-ac", "1",
                              "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
        y = np.frombuffer(raw, dtype=np.float32)
    return y


def listen(path):
    """-> {"feel", "drums", "bpm", "energy"} for one audio file."""
    y = _pcm(path)
    if len(y) < SR * 3:
        return {"feel": "medium", "drums": False, "bpm": 0, "energy": 50}
    n, hop = 1024, 256
    frames = np.lib.stride_tricks.sliding_window_view(y, n)[::hop] * np.hanning(n)
    spec = np.abs(np.fft.rfft(frames, axis=1))
    freqs = np.fft.rfftfreq(n, 1 / SR)
    rms = np.sqrt((y.reshape(-1)[: len(y) // hop * hop].reshape(-1, hop) ** 2).mean(1)) + 1e-9
    loud_db = 20 * np.log10(np.percentile(rms, 90))                      # how loud the busy parts are
    dyn = 20 * np.log10(np.percentile(rms, 90) / np.percentile(rms, 20))  # soft songs breathe; rock stays flat-loud
    # beat: rises in the low (kick, < 150 Hz) and the snare/hat band (2–5 kHz)
    low = spec[:, freqs < 150].sum(1)
    mid = spec[:, (freqs > 2000) & (freqs < 5000)].sum(1)
    flux = np.maximum(0, np.diff(np.log1p(low))) + np.maximum(0, np.diff(np.log1p(mid)))
    flux = flux - flux.mean()
    fps = SR / hop
    ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
    lo, hi = int(fps * 60 / 180), int(fps * 60 / 70)                     # 70–180 BPM
    k = lo + int(np.argmax(ac[lo:hi]))
    bpm = round(60 * fps / k)
    beat = float(ac[k] / (ac[0] + 1e-9))                                  # how regular the beat is (0–1)
    punch = float(np.percentile(flux, 95) / (np.std(flux) + 1e-9))        # how hard the hits are
    bright = float((spec[:, freqs > 3000].sum() / (spec.sum() + 1e-9)))  # cymbals, distorted guitars
    drums = beat > 0.25 and punch > 2.2
    # one 0–100 score: loud + fast + drums + bright + little breathing room
    energy = (np.clip((loud_db + 30) / 22, 0, 1) * 30 + np.clip((bpm - 70) / 90, 0, 1) * 15
              + np.clip(beat / 0.5, 0, 1) * 20 + np.clip(bright / 0.25, 0, 1) * 20 + np.clip((14 - dyn) / 12, 0, 1) * 15)
    energy = int(round(float(energy)))
    feel = "soft" if energy < 45 else "energetic" if energy >= 65 else "medium"
    return {"feel": feel, "drums": bool(drums), "bpm": int(bpm), "energy": energy}


def tag_index(idx, get_file):
    """Adds feel/drums to every song that has none (owner's own choice is never changed).
    get_file(track) -> local path. Returns how many songs were measured."""
    n = 0
    for t in idx.get("tracks", []):
        if t.get("feel") and t.get("energy") is not None:
            continue
        try:
            got = listen(get_file(t))
        except Exception as e:  # a broken file: leave it untagged
            print("   ⚠️ could not listen to", t.get("title"), str(e)[:120])
            continue
        if t.get("feel_by") == "owner":
            got.pop("feel", None)
            got.pop("drums", None)
        t.update(got)
        n += 1
    relabel(idx)
    return n


def relabel(idx):
    """🌸 / 🙂 / 🔥 by comparing the songs with each other: the softest third of the library = soft, the most
    energetic third = energetic (works whatever the songs' overall volume). The owner's own labels stay."""
    tr = [t for t in idx.get("tracks", []) if t.get("energy") is not None]
    if len(tr) < 6:
        return
    e = sorted(t["energy"] for t in tr)
    lo, hi = e[len(e) // 3], e[(2 * len(e)) // 3]
    for t in tr:
        if t.get("feel_by") == "owner":
            continue
        t["feel"] = "soft" if t["energy"] < lo else "energetic" if t["energy"] >= hi else "medium"
