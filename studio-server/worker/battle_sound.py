"""🔊 The sounds of the 3D battle scenes (Dec 30), made by our own code: guns, an explosion, a fire, engines, a falling bridge. No recordings, so nothing to license.
make(shot, path) → a mono sound as long as the 3D film (8 seconds), or None when the scene is quiet. The worker plays it softly under the narrator."""
import wave

import numpy as np

SR = 48000
SECONDS = 8.0
HIT = {"strike": 3.1, "falls": 2.5}  # the second of the explosion, the same as HIT_T in scene3d_battle.py


def _low(x, hz):  # a soft filter: only what is below hz stays (in the frequency domain, so nothing extra to install)
    f = np.fft.rfft(x)
    q = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(f / np.sqrt(1 + (q / hz) ** 4), len(x))


def _high(x, hz):
    return x - _low(x, hz)


def _put(bed, sound, at, k=1.0):
    i = int(at * SR)
    if i < 0:
        sound, i = sound[-i:], 0
    n = min(len(sound), len(bed) - i)
    if n > 0:
        bed[i:i + n] += k * sound[:n]


def _shot(rnd, far):  # one round of a heavy gun; far = 0 close … 1 far away (duller, longer)
    n = int(SR * (0.35 + 0.5 * far))
    t = np.arange(n) / SR
    crack = _low(rnd.normal(0, 1, n), 5200 - 4300 * far) * np.exp(-t * (38 - 20 * far))
    thump = np.sin(2 * np.pi * (95 - 25 * far) * t * np.exp(-t * 2)) * np.exp(-t * 26)
    tail = _low(rnd.normal(0, 1, n), 900) * np.exp(-t * 9) * 0.35
    return (crack / (np.abs(crack).max() + 1e-9) + 0.9 * thump + tail) * (1 - 0.72 * far)


def _boom(rnd, seconds=4.5):
    n = int(SR * seconds)
    t = np.arange(n) / SR
    deep = np.sin(2 * np.pi * (30 * t + 26 * (1 - np.exp(-t * 5)) / 5)) * np.exp(-t * 2.1)
    roar = _low(rnd.normal(0, 1, n), 420) * np.exp(-t * 1.5)
    crack = _low(rnd.normal(0, 1, n), 3800) * np.exp(-t * 16)
    return 1.1 * deep + 0.9 * roar / (np.abs(roar).max() + 1e-9) + 0.7 * crack / (np.abs(crack).max() + 1e-9)


def _burn(rnd, n):
    roar = _low(rnd.normal(0, 1, n), 260)
    slow = _low(rnd.normal(0, 1, n), 2.5)
    out = 0.22 * roar / (np.abs(roar).max() + 1e-9) * (0.8 + 0.4 * slow / (np.abs(slow).max() + 1e-9))
    for at in np.cumsum(rnd.exponential(0.09, 200)):  # crackling wood and plastic
        if at * SR > n - 2000:
            break
        m = int(SR * rnd.uniform(0.004, 0.018))
        _put(out, _high(rnd.normal(0, 1, m), 900) * np.exp(-np.arange(m) / m * 5), at, rnd.uniform(0.03, 0.16))
    return out


def _engines(rnd, n):
    t = np.arange(n) / SR
    out = np.zeros(n)
    for _ in range(6):
        hz = rnd.uniform(34, 62)
        w = 2 * np.pi * np.cumsum(hz * (1 + 0.05 * np.sin(2 * np.pi * rnd.uniform(0.1, 0.4) * t + rnd.uniform(0, 6)))) / SR
        out += sum(np.sin(w * k + rnd.uniform(0, 6)) / k for k in (1, 2, 3, 5))
    ground = _low(rnd.normal(0, 1, n), 700)
    return 0.16 * out / np.abs(out).max() + 0.13 * ground / np.abs(ground).max()


def bed(shot):
    act = shot.get("act") if shot.get("id") in ("battle", "bridge") else None
    if act not in ("fire", "burn", "strike", "retreat", "falls", "broken"):
        return None
    rnd = np.random.default_rng(5)
    n = int(SR * SECONDS)
    out = np.zeros(n)
    if act == "fire":
        out += 0.7 * _engines(rnd, n)
        for gun, far in enumerate((0.0, 0.25, 0.45, 0.6, 0.75, 0.9, 1.0)):
            at = rnd.uniform(0, 0.9)
            while at < SECONDS:
                for _ in range(rnd.integers(4, 9)):
                    _put(out, _shot(rnd, far), at, 0.62)
                    at += 0.125 + rnd.uniform(-0.006, 0.006)
                at += rnd.uniform(0.5, 1.7)
        for at in (1.9, 5.3):  # far away
            _put(out, _low(_boom(rnd, 3.0), 260), at, 0.45)
    elif act == "burn":
        out += _burn(rnd, n)
    elif act == "retreat":
        out += _engines(rnd, n) + 0.5 * _burn(rnd, n)
        for at in (1.2, 2.0, 4.6, 6.1):
            _put(out, _shot(rnd, 1.0), at, 0.5)
    elif act == "strike":
        t = np.arange(n) / SR
        hum = sum(np.sin(2 * np.pi * 92 * k * t + k) / k for k in (1, 2, 3, 4))  # the little engine of the drone
        out += 0.05 * hum * (1 if shot.get("cam") == "drone" else 0.35)
        m = int(SR * 1.7)
        hiss = _high(rnd.normal(0, 1, m), 500) * np.linspace(0.15, 1, m) ** 2
        _put(out, hiss / np.abs(hiss).max(), HIT[act] - 1.7, 0.16)
        _put(out, _boom(rnd), HIT[act], 1.0)
        k = int(SR * (HIT[act] + 0.4))
        out[k:] += 0.8 * _burn(rnd, n - k)
    elif act == "falls":
        _put(out, _boom(rnd), HIT[act], 1.0)
        _put(out, _low(_boom(rnd, 4.0), 700), HIT[act] + 1.1, 0.75)  # the spans hit the ground
        for _ in range(40):
            _put(out, _low(_shot(rnd, 0.6), 1400), HIT[act] + 1.0 + rnd.exponential(0.5), rnd.uniform(0.05, 0.3))
    else:
        out += 0.6 * _burn(rnd, n)
    return np.tanh(out * 0.9)


def make(shot, path):
    x = bed(shot)
    if x is None:
        return None
    k = int(SR * 0.05)
    x[:k] *= np.linspace(0, 1, k)
    x[-k * 8:] *= np.linspace(1, 0, k * 8)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32000).astype("<i2").tobytes())
    return path
