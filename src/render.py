import os, sys, subprocess, json
from PIL import Image
import scenes
from clay import Canvas

FPS = 12  # stop-motion "on twos"
SHOTS = [(scenes.title, 3.0), (scenes.scene1, 8.0), (scenes.scene2, 8.0), (scenes.scene3, 8.0), (scenes.ending, 4.0)]
out = sys.argv[1]
only = set(map(float, sys.argv[2:]))  # optional test times
os.makedirs(out, exist_ok=True)
T0, n = 0.0, 0
for fn, dur in SHOTS:
    nf = int(round(dur * FPS))
    for i in range(nf):
        t = i / FPS
        tg = T0 + t
        if only and not any(abs(tg - x) < 0.5 / FPS for x in only):
            n += 1; continue
        cv = Canvas((0, 0, 0), 30, frame=n)
        if fn is scenes.title:
            fn(cv, t)
        else:
            fn(cv, t, T0)
        Image.fromarray(cv.render()).save(f"{out}/f{n:04d}.png")
        n += 1
    T0 += dur
json.dump(scenes.EVENTS, open(f"{out}/events.json", "w"))
print("frames", n, "duration", T0)
