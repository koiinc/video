import json, sys, wave
import numpy as np
SR = 44100
DUR = 31.0
N = int(SR * DUR)
out = np.zeros(N, np.float32)
rng = np.random.default_rng(1)
def add(sig, t):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: out[i:j] += sig[: j - i]
def env(n, a=0.005, r=None):
    t = np.arange(n) / SR
    e = np.minimum(1, t / a)
    return e * np.exp(-t / r) if r else e
def tone(f, d, kind="sine"):
    t = np.arange(int(d * SR)) / SR
    ph = 2 * np.pi * np.cumsum(np.broadcast_to(f, t.shape)) / SR
    if kind == "sine": return np.sin(ph)
    if kind == "square": return np.sign(np.sin(ph)) * 0.6
    if kind == "saw": return 2 * ((ph / (2 * np.pi)) % 1) - 1
def midi(m): return 440 * 2 ** ((m - 69) / 12)
# --- cheerful marimba/bass loop, 128 bpm ---
bpm = 128; beat = 60 / bpm; e8 = beat / 2
chords = [[60, 64, 67], [67, 71, 74], [69, 72, 76], [65, 69, 72]]  # C G Am F
mus = np.zeros(N, np.float32)
def madd(sig, t):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: mus[i:j] += sig[: j - i]
t = 0.0; bar = 0
pattern = [0, 1, 2, 1, 0, 2, 1, 2]
while t < DUR:
    ch = chords[bar % 4]
    for k, p in enumerate(pattern):
        m = ch[p] + 12
        f = midi(m); d = 0.35
        s = (tone(f, d) + 0.3 * tone(f * 4, d)) * env(int(d * SR), 0.002, 0.09) * 0.16
        madd(s, t + k * e8)
    for k in range(4):  # bass on beats
        f = midi(ch[0] - 24 + (7 if k % 2 else 0)); d = 0.3
        madd((tone(f, d) + 0.2 * tone(2 * f, d)) * env(int(d * SR), 0.004, 0.12) * 0.32, t + k * beat)
        # soft clap-ish tick on 2 and 4
        if k % 2:
            nz = rng.standard_normal(int(0.08 * SR)) * env(int(0.08 * SR), 0.001, 0.02) * 0.08
            madd(nz.astype(np.float32), t + k * beat)
    t += 4 * beat; bar += 1
fade = np.ones(N); fl = int(1.5 * SR); fade[-fl:] = np.linspace(1, 0, fl); fade[: int(0.3 * SR)] = np.linspace(0, 1, int(0.3 * SR))
out += mus * fade
# --- sfx ---
def sfx_vroom():
    d = 1.4; n = int(d * SR); tt = np.arange(n) / SR
    f = 70 + 160 * (tt / d) ** 1.5
    s = tone(f, d, "saw") * 0.5 + tone(f * 0.5, d, "square") * 0.3
    s *= np.minimum(1, tt / 0.1) * np.minimum(1, (d - tt) / 0.3)
    return s * 0.35
def sfx_screech():
    d = 0.8; n = int(d * SR); tt = np.arange(n) / SR
    f = 2300 + 300 * np.sin(tt * 40)
    s = tone(f, d) * 0.5 + tone(f * 1.51, d) * 0.3 + rng.standard_normal(n) * 0.15
    return s * np.minimum(1, tt / 0.02) * np.minimum(1, (d - tt) / 0.2) * 0.25
def sfx_honk():
    d = 0.22; out_ = np.zeros(int(0.5 * SR))
    for k in range(2):
        h = (tone(392, d, "square") + tone(494, d, "square")) * 0.5 * env(int(d * SR), 0.005) * np.minimum(1, (d - np.arange(int(d*SR))/SR)/0.03)
        i = int(k * 0.26 * SR); out_[i:i + len(h)] += h
    return out_ * 0.3
def sfx_ding():
    d = 0.9
    return (tone(1320, d) + 0.5 * tone(1980, d)) * env(int(d * SR), 0.002, 0.25) * 0.25
def sfx_stamp():
    d = 0.45; n = int(d * SR); tt = np.arange(n) / SR
    s = tone(110 * np.exp(-tt * 6), d) * env(n, 0.002, 0.12) + rng.standard_normal(n) * env(n, 0.001, 0.03) * 0.4
    boing = tone(300 + 120 * np.sin(tt * 30) * np.exp(-tt * 5), d) * env(n, 0.01, 0.15) * 0.3
    return (s + boing) * 0.5
def sfx_pop():
    d = 0.15; n = int(d * SR); tt = np.arange(n) / SR
    return tone(600 + 900 * tt / d, d) * env(n, 0.002, 0.04) * 0.3
F = dict(vroom=sfx_vroom, screech=sfx_screech, honk=sfx_honk, ding=sfx_ding, stamp=sfx_stamp, pop=sfx_pop)
seen = set()
for t, name in json.load(open(sys.argv[1])):
    key = (round(t, 1), name)
    if key in seen: continue
    seen.add(key)
    add(F[name]().astype(np.float32), t)
out = np.tanh(out * 1.1) * 0.9
pcm = (out * 32767).astype(np.int16)
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("audio ok")
