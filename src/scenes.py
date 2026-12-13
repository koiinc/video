import math, random
from clay import *

GRASS = (118, 196, 96)
ROAD = (96, 102, 122)
WHITE = (250, 248, 240)
EVENTS = []  # (time_sec, sfx) – filled while rendering, used by audio

def sfx(name, t_global):
    EVENTS.append((round(t_global, 3), name))

def grass_deco(cv, spots):
    for i, (x, y, r) in enumerate(spots):
        tree(cv, x, y, r, key=i)

# ------------------------------------------------------------ TITLE (3s)
def title(cv, t):
    cv.col.paste((255, 196, 90), (0, 0, W, H))
    # clay stripes background
    for i in range(-2, 12):
        x = i * 150 + (t * 20) % 150
        cv.poly([(x, 0), (x + 70, 0), (x - 130, H), (x - 200, H)], (255, 180, 75), 45)
    k = ease_out(seg(t, 0.0, 0.5))
    y1 = lerp(-120, 210, k) + 6 * math.sin(t * 6)
    cv.rect((W / 2 - 170, y1 - 58, W / 2 + 170, y1 + 58), (225, 40, 50), 170, r=40)
    cv.text((W / 2, y1 + 4), "AWAS!", 84, WHITE, 230)
    k2 = ease_out(seg(t, 0.35, 0.9))
    y2 = lerp(900, 375, k2)
    cv.rect((170, y2 - 75, W - 170, y2 + 75), (255, 248, 235), 150, r=50)
    cv.text((W / 2, y2 - 22), "3 Tabiat Memandu", 58, (60, 50, 75), 210)
    cv.text((W / 2, y2 + 38), "BERBAHAYA", 58, (225, 40, 50), 215)
    # cars driving across the bottom
    for i, c in enumerate([(230, 60, 60), (70, 150, 230), (160, 90, 220)]):
        x = (t * 260 + i * 430) % (W + 300) - 150
        car(cv, x, 610 + 5 * math.sin(t * 9 + i), 90, c, "normal", key=i, scale=0.9)

# ------------------------------------------------------------ SCENE 1: orange light (8s)
def traffic_light(cv, x, y, state):
    jx, jy = cv.jit("tl", 0.8)
    x += jx; y += jy
    cv.rect((x - 9, y + 80, x + 9, y + 190), (70, 70, 80), 150, r=6)
    cv.rect((x - 46, y - 110, x + 46, y + 110), (45, 45, 55), 170, r=22)
    for i, (name, on, off) in enumerate([("red", (255, 50, 45), (95, 40, 40)),
                                          ("orange", (255, 160, 20), (100, 70, 30)),
                                          ("green", (60, 230, 90), (35, 85, 45))]):
        cy = y - 68 + i * 68
        lit = state == name
        cv.circle(x, cy, 26, on if lit else off, 200 if lit else 185)
        if lit:
            cv.glow(x, cy, 70, on, 0.55)

def scene1(cv, t, T0):
    cv.col.paste(GRASS, (0, 0, W, H))
    # roads: vertical x 470..810, horizontal y 230..450
    cv.rect((470, -10, 810, H + 10), ROAD, 20)
    cv.rect((-10, 230, W + 10, 450), ROAD, 20)
    # centre lines & zebra stop lines
    for yy in list(range(-20, 200, 70)) + list(range(480, 760, 70)):
        cv.rect((636, yy, 644, yy + 38), WHITE, 38)
    for xx in list(range(-20, 440, 70)) + list(range(840, 1300, 70)):
        cv.rect((xx, 336, xx + 38, 344), WHITE, 38)
    for i in range(6):
        cv.rect((478 + i * 56, 465, 518 + i * 56, 490), WHITE, 36, r=4)
        cv.rect((478 + i * 56, 190, 518 + i * 56, 215), WHITE, 36, r=4)
    grass_deco(cv, [(90, 110, 40), (300, 90, 32), (1050, 120, 44), (1210, 90, 30), (120, 560, 36), (330, 620, 40)])
    for i, (x, y) in enumerate([(230, 520), (370, 540), (980, 610), (1200, 560), (1100, 660)]):
        flower(cv, x, y, [(255, 120, 170), (255, 255, 255), (180, 120, 255)][i % 3], key=i)

    state = "green" if t < 1.6 else ("orange" if t < 3.0 else "red")
    if abs(t - 1.6) < 1 / 24: sfx("ding", T0 + t)
    traffic_light(cv, 900, 560, state)

    # red car: approaches, then speeds up on orange
    if t < 1.6:
        y = lerp(860, 640, ease_out(seg(t, 0, 1.6)))
    else:
        u = t - 1.6
        y = 640 - 30 * u - 96 * u * u
    if abs(t - 1.65) < 1 / 24: sfx("vroom", T0 + t)
    eyes = "angry" if t >= 1.6 else "normal"
    if 1.7 < t < 4.4:
        for i in range(4):  # speed lines
            lx = 540 + (i - 1.5) * 18
            cv.rect((lx - 3, y + 70 + i * 10, lx + 3, y + 150 + i * 14), WHITE, 60, r=3)
    # blue cross car (eastbound, north half) starts on its green at 3.1, brakes hard
    bx = -120
    if t > 3.0:
        bx = lerp(-120, 330, ease_out(seg(t, 3.0, 3.7)))
    if t > 3.45:  # skid marks
        cv.rect((max(-10, bx - 200), 284, bx - 50, 292), (55, 55, 65), 25)
        cv.rect((max(-10, bx - 200), 328, bx - 50, 336), (55, 55, 65), 25)
    car(cv, bx, 310, 90, (70, 150, 235), "scared" if t > 3.4 else "normal", key=2)
    if abs(t - 3.45) < 1 / 24: sfx("screech", T0 + t)
    car(cv, 555, y, 0, (235, 60, 55), eyes, key=1)
    if 3.5 < t < 6.5:
        bubble(cv, 260, 200, "!!!", 40, key=3, tail=(1, 1))
    if 1.8 < t < 3.2:
        bubble(cv, 720, max(120, y - 70), "Sempat lagi!", 30, key=4, tail=(-1, 1))
    title_tag(cv, 1, "Pecut ketika lampu OREN", (255, 150, 20))
    if t > 4.2:
        stamp(cv, "BAHAYA!", t - 4.2, x=W / 2 + 150, y=150, size=80)
        if abs(t - 4.2) < 1 / 24: sfx("stamp", T0 + t)
    if t > 4.9:
        caption(cv, "Lampu oren = BERSEDIA UNTUK BERHENTI, bukan pecut!")

# ------------------------------------------------------------ SCENE 2: cutting queue (8s)
def scene2(cv, t, T0):
    cv.col.paste(GRASS, (0, 0, W, H))
    cv.rect((400, -10, 880, H + 10), ROAD, 20)
    cv.rect((380, -10, 400, H + 10), (235, 225, 205), 55)  # kerbs
    cv.rect((880, -10, 900, H + 10), (235, 225, 205), 55)
    for yy in range(-20, 760, 80):
        cv.rect((636, yy, 644, yy + 44), WHITE, 38)
    # exit sign
    jx, jy = cv.jit("sign", 0.8)
    cv.rect((120 + jx, 140 + jy, 330 + jx, 240 + jy), (40, 140, 80), 170, r=18)
    cv.text((235 + jx, 175 + jy), "KELUAR", 34, WHITE, 215)
    cv.poly([(170 + jx, 215 + jy), (205 + jx, 200 + jy), (205 + jx, 230 + jy)], WHITE, 215)
    cv.rect((205 + jx, 210 + jy, 290 + jx, 220 + jy), WHITE, 212)
    cv.rect((220, 240, 234, 330), (90, 90, 100), 150, r=6)
    grass_deco(cv, [(110, 450, 42), (260, 520, 36), (1020, 160, 40), (1180, 330, 46), (1060, 560, 38), (150, 650, 30)])
    # queue in the left lane (crawling)
    creep = 6 * math.sin(t * 2)
    qcol = [(255, 150, 60), (40, 185, 175), (255, 120, 170), (110, 170, 240)]
    qy = [100, 290, 450, 610]
    for i, (c, y0) in enumerate(zip(qcol, qy)):
        y = y0 + creep * 0.3
        eyes = "normal"
        if i == 1 and t > 2.9:
            y = y0 + 45 * ease_out(seg(t, 2.9, 3.2))
            eyes = "angry"
        if i > 1 and t > 3.2:
            eyes = "angry"
        car(cv, 520, y, 0, c, eyes, key=10 + i)
    # purple queue-cutter
    if t < 2.3:
        py = lerp(860, 205, ease_out(seg(t, 0.2, 2.3)))
        px, pa = 760, 0
    else:
        u = seg(t, 2.3, 3.2)
        px = lerp(760, 520, ease_in_out(u))
        py = 205 - 10 * math.sin(u * math.pi)
        pa = -32 * math.sin(u * math.pi)
    if abs(t - 0.25) < 1 / 24: sfx("vroom", T0 + t)
    car(cv, px, py, pa, (160, 90, 225), "smug", key=20)
    if 1.0 < t < 2.4:
        bubble(cv, 990, py - 40, "Hehe, potong je!", 28, key=21, tail=(-1, 1))
    if t > 3.0:
        if abs(t - 3.05) < 1 / 24: sfx("honk", T0 + t)
        if abs(t - 3.6) < 1 / 24: sfx("honk", T0 + t)
        bubble(cv, 310, 330, "PON! PON!", 30, key=22, tail=(1, -1))
    title_tag(cv, 2, "Memotong barisan", (160, 90, 225))
    if t > 4.0:
        stamp(cv, "BAHAYA!", t - 4.0, x=W / 2 + 330, y=420, size=70)
        if abs(t - 4.0) < 1 / 24: sfx("stamp", T0 + t)
    if t > 4.7:
        caption(cv, "Beratur dengan sabar. Jangan potong barisan!")

# ------------------------------------------------------------ SCENE 3: slow in fast lane (8s)
def scene3(cv, t, T0):
    cv.col.paste(GRASS, (0, 0, W, H))
    cv.rect((330, -10, 950, H + 10), ROAD, 20)
    cv.rect((312, -10, 330, H + 10), (235, 225, 205), 55)
    cv.rect((950, -10, 968, H + 10), (235, 225, 205), 55)
    scroll = (t * 90) % 120
    for lx in (537, 743):
        for k in range(-1, 8):
            yy = k * 120 + scroll
            cv.rect((lx - 4, yy, lx + 4, yy + 60), WHITE, 38)
    # scrolling trees on both sides
    for k in range(-1, 5):
        yy = k * 200 + (t * 90) % 200
        tree(cv, 170 + 50 * (k % 2), yy, 38, key=100 + k)
        tree(cv, 1110 - 40 * (k % 2), yy + 90, 42, key=200 + k)
    # lane label for fast lane
    cv.rect((1000, 300, 1250, 380), (255, 247, 228), 150, r=24)
    cv.text((1125, 328), "Lorong kanan", 26, (55, 45, 60), 205)
    cv.text((1125, 360), "= MEMOTONG", 24, (225, 40, 50), 210)
    cv.poly([(990, 340), (1005, 325), (1005, 355)], (255, 247, 228), 150)
    LX = [433, 640, 847]
    # left & middle lane traffic flowing past (faster than slow car)
    for i in range(5):
        y = 900 - ((t * 230 + i * 260) % 1150)
        car(cv, LX[0], y, 0, [(255, 120, 170), (90, 200, 120), (255, 150, 60), (120, 160, 240), (240, 90, 80)][i], "normal", key=30 + i)
    ym = 760 - t * 260
    car(cv, LX[1], ym, 0, (40, 185, 175), "normal", key=40)
    # slow yellow car in the fast (right) lane
    car(cv, LX[2], 300, 0, (250, 215, 60), "scared" if 4.3 < t < 5.6 else "sleepy", key=41)
    if 0.4 < t < 3.6:
        bubble(cv, 1010, 200, "Zzz... 40 km/j", 26, key=42, tail=(-1, 1))
    # blue car stuck behind, then dangerous left-side overtake
    if t < 3.4:
        by = lerp(860, 470, ease_out(seg(t, 0, 1.8)))
        bx, ba = LX[2], 0
    else:
        u = seg(t, 3.4, 5.0)
        bx = LX[2] - (LX[2] - LX[1]) * math.sin(u * math.pi) ** 0.8
        by = 470 - 330 * ease_in_out(u)
        ba = -28 * math.cos(u * math.pi) * math.sin(u * math.pi) * 2
    car(cv, bx, by, ba, (70, 150, 235), "angry" if t > 1.2 else "normal", key=43)
    if 2.0 < t < 3.4:
        bubble(cv, 650, 550, "Cepatlah!", 30, key=44, tail=(1, -1))
        if abs(t - 2.0) < 1 / 24: sfx("honk", T0 + t)
    if abs(t - 3.45) < 1 / 24: sfx("vroom", T0 + t)
    if abs(t - 4.4) < 1 / 24: sfx("screech", T0 + t)
    # green car also queues behind
    gy = lerp(900, 620, ease_out(seg(t, 1.0, 2.8)))
    car(cv, LX[2], gy, 0, (90, 200, 120), "angry" if t > 2.6 else "normal", key=45)
    title_tag(cv, 3, "Memandu perlahan di lorong laju", (250, 190, 40))
    if t > 5.2:
        stamp(cv, "BAHAYA!", t - 5.2, x=W / 2, y=200, size=80)
        if abs(t - 5.2) < 1 / 24: sfx("stamp", T0 + t)
    if t > 5.8:
        caption(cv, "Guna lorong kanan untuk memotong sahaja. Beri laluan!")

# ------------------------------------------------------------ ENDING (4s)
def ending(cv, t, T0):
    cv.col.paste((120, 200, 245), (0, 0, W, H))
    cv.rect((-10, 560, W + 10, H + 10), GRASS, 60)
    for i, cx in enumerate([180, 560, 980]):
        cv.ellipse((cx - 90 + 15 * math.sin(t + i), 70 + i * 15, cx + 90 + 15 * math.sin(t + i), 130 + i * 15), (255, 255, 255), 120)
    k = ease_out(seg(t, 0, 0.5))
    y = lerp(-150, 190, k)
    cv.rect((W / 2 - 400, y - 70, W / 2 + 400, y + 70), (255, 248, 235), 160, r=50)
    cv.text((W / 2, y + 4), "Pandu Cermat, Jiwa Selamat", 54, (40, 140, 80), 220)
    items = ["Berhenti bila lampu oren", "Beratur dengan sabar", "Lorong kanan untuk memotong"]
    for i, s in enumerate(items):
        kk = ease_out(seg(t, 0.5 + i * 0.35, 0.9 + i * 0.35))
        if kk <= 0: continue
        x0 = lerp(-500, 330, kk)
        yy = 330 + i * 70
        cv.circle(x0, yy, 24, (60, 190, 100), 190)
        cv.line([(x0 - 11, yy), (x0 - 3, yy + 9), (x0 + 12, yy - 9)], WHITE, 225, 7)
        cv.text((x0 + 42, yy + 2), s, 36, (50, 50, 70), 200, anchor="lm")
        if abs(t - (0.5 + i * 0.35)) < 1 / 24: sfx("pop", T0 + t)
    for i, c in enumerate([(235, 60, 55), (160, 90, 225), (250, 215, 60)]):
        x = (t * 160 + i * 300) % (W + 300) - 150
        car(cv, x, 630, 90, c, "normal", key=60 + i, scale=0.85)
