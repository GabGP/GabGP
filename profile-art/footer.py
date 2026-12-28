import math
import random
import numpy as np
import pix
from pix import Canvas, Sprite, Anim, text_svg, GW, BAYER, rgb
from scene_lib import (embers, stars, bat, JACQUARD, SILK)
from castle import castle
from figures import knight, bonfire, logs, dead_tree, planted_sword, lantern, dragon, portal
from visitors import ferris, gopher, lit_from
from light import night_sky, moon, ridges, pool, ground_shadow, layers, shimmer, water

H = 150
pix.GH = H  # wrap() reads this


def C():
    return Canvas(GW, H)


def line(cv, x0, y0, x1, y1, c, w=1):
    x0, y0, x1, y1 = int(round(x0)), int(round(y0)), int(round(x1)), int(round(y1))
    dx, dy = abs(x1 - x0), -abs(y1 - y0)
    sx, sy = (1 if x0 < x1 else -1), (1 if y0 < y1 else -1)
    err = dx + dy
    while True:
        for k in range(w):
            cv.px(x0 + k, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy; x0 += sx
        if e2 <= dx:
            err += dx; y0 += sy


def drifting(an, cv_wide, period, opacity, reverse=False):
    name = an.uid('f')
    a, b = (0, -GW) if not reverse else (-GW, 0)
    an.css.append(f'@keyframes {name}{{from{{transform:translateX({a}px)}}to{{transform:translateX({b}px)}}}}'
                  f'.{name}{{animation:{name} {period}s steps({GW}) infinite}}')
    return f'<g opacity="{opacity}"><g class="{name}">{cv_wide.paths()}</g></g>'


CROW = [Sprite(['....kk..', '...kekkg', '..kkkk..', '.kkkkk..', 'kkkkk...', '..k.k...'],
               {'k': '#050507', 'e': '#7a1d1d', 'g': '#3a3a40'}),
        Sprite(['........', '....kk.g', '...kekg.', '.kkkkk..', 'kkkkk...', '..k.k...'],
               {'k': '#050507', 'e': '#7a1d1d', 'g': '#3a3a40'})]

SAMPLE = {'total': 1922, 'week': 23, 'days30': [0, 3, 5, 0, 1, 8, 2, 0, 0, 4, 6, 1, 0, 2, 7, 3, 0, 1, 0, 5, 9, 2, 0, 0, 3, 4, 1, 6, 2, 3]}


def fire_tier(week):
    return 0 if week == 0 else 1 if week < 5 else 2 if week < 15 else 3


def hud_text(text, x_left=None, x_right=None, baseline=0, fill='#cfc8b8', shadow='#000000'):
    _, _, w = text_svg(text, SILK, 125, baseline, fill, shadow)
    cx = (x_left + w / 2) if x_left is not None else (x_right - w / 2)
    t, x0, w = text_svg(text, SILK, 125, baseline, fill, shadow, cx=cx)
    return t, x0, w


def scene_d(variant='base', stats=None):
    st = dict(SAMPLE, **(stats or {}))
    V = set(variant.split(','))
    tier = fire_tier(st['week']) if 'fire' in V else 2
    light = {0: .35, 1: .7, 2: 1.0, 3: 1.1}[tier]
    an = Anim()
    cv = C()
    ground, shore = 132, 112

    # sky, moon, distant land
    mx, my = 304, 58
    night_sky(cv, mx, my, shore, ground + 8)
    moon(cv, mx, my)
    ridges(cv, shore, ground + 8)
    keep, glass, pole = castle(cv, shore, mx, my)

    # dead tree (left) with a hanging lantern
    dead_tree(cv, 47, ground)

    # ground: uneven, layered, Noita-like
    r2 = random.Random(77)
    hgt, h = [], 0.0
    for x in range(GW):
        h += r2.uniform(-1.1, 1.1); h *= .9
        hgt.append(h)
    sm = [sum(hgt[max(0, x - 2):x + 3]) / len(hgt[max(0, x - 2):x + 3]) for x in range(GW)]
    zones = ((128, 212),)
    def wflat(x):
        d = min([0 if a <= x <= b else min(abs(x - a), abs(x - b)) for a, b in zones])
        return max(0.0, 1 - d / 10)
    raw = [sm[x] * 3.2 + 3.5 * math.sin(x / 21.0) + 2.0 * math.sin(x / 7.3 + 1.7) for x in range(GW)]
    G = [int(round(ground + raw[x] * (1 - wflat(x)))) for x in range(GW)]
    # right bank: only ever rises above the path, so the visitors always have ground under them
    for x in range(213, GW):
        k = min(1.0, (x - 212) / 16)
        G[x] = ground - int(round(k * max(0.0, 2.2 + 2.6 * math.sin(x / 15.0) + 1.7 * math.sin(x / 6.1 + 2) + sm[x] * 1.4)))
    for x in range(1, GW - 1):
        if x < 213 and (1 - wflat(x)) > .9 and r2.random() < .12:
            G[x] += r2.choice((-1, 1))
    vn = [[r2.random() for _ in range(GW // 4 + 2)] for _ in range(H // 2 + 2)]
    def noise(x, y):
        return .65 * vn[y // 2][x // 4] + .35 * r2.random()
    for x in range(GW):
        top = G[x]
        for y in range(top, H):
            d = y - top
            if d == 0:
                c = '#2a2420'
            elif d == 1:
                c = '#1f1a18'
            else:
                n = noise(x, y)
                c = ('#100e10' if n < .3 else '#151215' if n < .55 else '#1a161b' if n < .78 else '#211c21' if n < .92 else '#2a2429')
                if d > 10:
                    c = '#0e0c0e' if n < .6 else c
                if r2.random() < .025:
                    c = r2.choice(['#0a080a', '#2b2529'])
            cv.px(x, y, c)
        # moss / grass bits on the surface
        if r2.random() < .18 and not (186 <= x <= 214):
            cv.px(x, top - 1, r2.choice(['#1c211b', '#232a21', '#181c17']))
    # pebbles
    for _ in range(40):
        x = r2.randint(0, GW - 3); y = G[x] + r2.randint(3, 14)
        cv.rect(x, y, 2, 1, '#2c282e'); cv.px(x, y + 1, '#0e0c0f')
    planted_sword(cv, 100, G[100] + 1, 9)
    planted_sword(cv, 118, min(G[118], G[119]) + 1, 13, cloth=True)
    lone = C()  # stands in front of the lake, lit by the moon
    planted_sword(lone, 402, G[402] + 1, 15, light='#8f97ad')
    fx = 200
    cv.tint_dither(fx, ground, 120 * light, '#1e1614', .9, mask=lambda x, y: y >= G[x])
    cv.tint_dither(fx, ground, 64 * light, '#33221a', 1.0, mask=lambda x, y: y >= G[x])
    lit = np.array([[y >= G[x] for x in range(GW)] for y in range(H)])  # the ground itself
    logs(cv, fx, ground, {0: 7, 1: 7, 2: 9, 3: 11}[tier])

    # title
    t, _, _ = text_svg('Thanks for stopping by', JACQUARD, 60, 22, '#ddd6c6', '#3a0b0b')

    # fog: two wide, repeating, dithered layers
    def fog(seed, y0, y1, density):
        w = C(); w.w = GW * 2
        w.a = np.zeros((H, GW * 2, 4), np.uint8)
        r = random.Random(seed)
        bumps = [(r.uniform(0, GW), r.uniform(18, 50)) for _ in range(7)]
        for y in range(y0, y1):
            for x in range(GW * 2):
                xx = x % GW
                v = max(max(0, 1 - min(abs(xx - bx), GW - abs(xx - bx)) / bw) for bx, bw in bumps)
                v *= density * (1 - abs((y - (y0 + y1) / 2) / ((y1 - y0) / 2)))
                if v > BAYER[y % 4, x % 4]:
                    w.a[y, x] = (*rgb('#2c2c36'), 255)
        return w

    # the lake lies between the far shore and the foreground
    lake = np.zeros((H, GW), bool)
    for y in range(shore, H):
        for x in range(int(232 - (y - shore) * 1.1), GW):
            lake[y, x] = y < G[x]

    body = cv.paths()
    body += water(an, cv, lake, shore, mx, glass)
    body += lone.paths()
    # contact shadows where things meet the ground, plus long soft ones pointing away from the fire
    touch = [ground_shadow(H, G, foot, 0, d) for foot, d in (((150, 180), 1), ((37, 58), 1), ((99, 102), .8), ((117, 120), .8),
                                                              ((401, 404), .9), ((129, 134), .8), ((188, 212), .5))]
    body += layers(np.maximum.reduce(touch), '#000000', .24)
    if tier:
        # firelight spilling over the ground
        body += layers(pool(H, fx, ground, 60 + 50 * light, 13, lit, 1.1), '#c0662a', .07, 4)
        cast = []
        for k in (.85, 1.12):  # two lengths, swapped as the flames move
            long = [ground_shadow(H, G, (x0, x1), reach * light * k, d, dep) for x0, x1, reach, d, dep in
                    ((150, 180, -50, 1, 7), (99, 102, -15, .7, 4), (117, 120, -18, .75, 4), (401, 404, 9, .5, 4))]
            cast.append(layers(np.maximum.reduce(long), '#000000', .24))
        body += shimmer(an, cast, 1.9, .45)
    behind = keep.copy()  # no stars in front of the castle or the moon
    behind[my - 18:my + 19, mx - 18:mx + 19] = True
    body += stars(an, 30, 6, 66, 13, hidden=behind, colors=('#8f8b9c', '#d6d1c4', '#5d5a6b'))
    # castle windows (candlelight)
    win = C()
    for (x, y) in glass:
        win.px(x, y, '#a06a36' if (x + y) % 4 else '#c08a4c')
    n = an.uid('win')
    an.css.append(f'@keyframes {n}{{0%,100%{{opacity:.9}}40%{{opacity:.6}}43%{{opacity:1}}70%{{opacity:.75}}}}.{n}{{animation:{n} 3s steps(1,end) infinite}}')
    body += f'<g class="{n}">{win.paths()}</g>'
    # distant lightning: a rare flash over the sky
    n = an.uid('l')
    an.css.append(f'@keyframes {n}{{0%,90%,93%,95%,100%{{opacity:0}}91%{{opacity:.22}}94%{{opacity:.12}}}}.{n}{{animation:{n} 11s steps(1,end) infinite}}')
    body += f'<rect class="{n}" width="{GW}" height="{ground}" fill="#9aa3c0"/>'
    body += bat(an, 50, 21, 9, 4)
    # tattered banner on the tallest spire
    BAN = {'r': '#4a1a20', 'd': '#331319'}
    banner = [Sprite(['rrrrrr', 'rrrrr.', 'rdrrrr', 'rrdr..', 'r.r...'], BAN),
              Sprite(['rrrrr.', 'rrrrrr', 'rrdrr.', 'rdrr.r', '.r.r..'], BAN)]
    body += an.frames(banner, pole[0] + 1, pole[1], .45)
    # a dragon crossing the sky now and then
    wings = dragon()
    an.css.append(f'@keyframes flap{{0%{{opacity:1}}{100 / len(wings):.4f}%{{opacity:0}}100%{{opacity:0}}}}')
    flap = ''.join(f'<g style="animation:flap 1.6s steps(1,end) infinite;animation-delay:-{k * 1.6 / len(wings):.2f}s">{w.paths()}</g>'
                   for k, w in enumerate(wings))
    n = an.uid('dr')
    an.css.append(f'@keyframes {n}{{0%{{transform:translate(440px,0)}}35%{{transform:translate(-30px,6px)}}100%{{transform:translate(-30px,6px)}}}}'
                  f'.{n}{{animation:{n} 30s steps(235) infinite;animation-delay:-4s}}')
    body += f'<g class="{n}"><g transform="translate(0 19)">{flap}</g></g>'
    above = np.array([[y < G[x] for x in range(GW)] for y in range(H)])
    # crow on the tree, and the lantern
    body += an.frames(CROW + [CROW[0]] * 6, 26, 64, .5)
    lan = C()
    lan.rect(80, 92, 1, 8, '#4a4752')  # chain: hooked over the branch, straight down to the ring
    for y in (94, 96, 98):
        lan.px(80, y, '#25232b')
    g2 = an.uid('lg')
    an.css.append(f'@keyframes {g2}{{0%,100%{{opacity:.7}}35%{{opacity:1}}60%{{opacity:.8}}}}.{g2}{{animation:{g2} 1.7s steps(3) infinite}}')
    # its light: a soft globe in the air and a pool on the ground below
    body += f'<g class="{g2}">{layers(pool(H, 80, G[80] + 1, 30, 9, lit), "#c9752c", .1)}</g>'
    frame, candle = lantern()
    lan.stamp(frame, 76, 99)
    body += (f'<g class="{g2}">{layers(pool(H, 80, 108, 24, 22, above), "#d98634", .075, 4)}</g>'
             f'{lan.paths()}{an.frames(candle, 76, 99, .17)}')
    # glowing messages on the ground (soapstone-style runes)
    if 'runes' in V:
        glyphs = [((0, 0), (1, 0), (2, 0), (1, -1)), ((0, 0), (2, 0), (1, -1), (1, -2)), ((0, 0), (1, 0), (0, -1), (2, -1)),
                  ((0, 0), (2, 0), (0, -1), (1, -2), (2, -1)), ((1, 0), (0, -1), (2, -1), (1, -2))]
        slots = [x for x in range(128, 352, 7) if not (180 <= x <= 220)][:30]
        rr = random.Random(5)
        for i, (x, cnt) in enumerate(zip(slots, st['days30'])):
            if cnt <= 0:
                continue
            col = '#7a4a1e' if cnt < 3 else '#c47426' if cnt < 6 else '#ffb347'
            g = C()
            for (dx, dy) in rr.choice(glyphs):
                g.px(x + dx, ground + dy, col)
            if cnt >= 6:
                g.px(x + 1, ground - 3, '#ffe1a0')
            nn = an.uid('ru')
            dur = rr.uniform(2.2, 3.6)
            an.css.append(f'@keyframes {nn}{{0%,100%{{opacity:.35}}50%{{opacity:1}}}}.{nn}{{animation:{nn} {dur:.1f}s steps(3) infinite;animation-delay:-{rr.uniform(0, dur):.1f}s}}')
            body += f'<g class="{nn}">{g.paths()}</g>'
    # a small lantern on the ground beside the knight
    frame, candle = lantern(standing=True)
    ly = G[131] - 7
    body += f'<g class="{g2}">{layers(pool(H, 131.5, ly + 5, 15, 12), "#d98634", .08, 4)}</g>'
    body += frame.svg(129, ly) + an.frames(candle, 129, ly, .19)
    # Ferris and the gopher take turns: each arrives through a portal that only exists while one of them uses it
    T, D = 40, 140
    PX, RX, RY = 382, 10, 16
    PY = G[PX] - RY
    n_fl, n_po, n_pl = an.uid('fl'), an.uid('po'), an.uid('pl')
    an.css.append(
        f'@keyframes {n_fl}{{0%,7%{{opacity:0}}8%{{opacity:1}}10%,79.5%{{opacity:0}}81%{{opacity:1}}83%,100%{{opacity:0}}}}'
        f'.{n_fl}{{animation:{n_fl} {T}s steps(1,end) infinite}}'
        # it tears open as a thin line, then widens; closing is the reverse
        f'@keyframes {n_po}{{0%,4%{{transform:scale(.1,.05);opacity:0}}4.1%{{transform:scale(.1,.05);opacity:1}}5.2%{{transform:scale(.1,1)}}'
        f'7%,84%{{transform:scale(1);opacity:1}}85.8%{{transform:scale(.1,1)}}87%{{transform:scale(.1,.05);opacity:1}}87.1%,100%{{transform:scale(.1,.05);opacity:0}}}}'
        f'.{n_po}{{transform-box:fill-box;transform-origin:50% 50%;animation:{n_po} {T}s steps(5) infinite}}'
        f'@keyframes {n_pl}{{0%,4.5%{{opacity:0}}7%,84%{{opacity:1}}86.5%,100%{{opacity:0}}}}'
        f'.{n_pl}{{animation:{n_pl} {T}s steps(5) infinite}}')
    pf, wells, fl = portal(PX, PY, RX, RY, GW, H)
    an.css.append(f'@keyframes pfr{{0%{{opacity:1}}{100 / len(pf):.4f}%{{opacity:0}}100%{{opacity:0}}}}')
    # its light: a cold haze in the air, a pool on the ground, and a few drifting motes
    n = an.uid('ph')
    an.css.append(f'@keyframes {n}{{0%,100%{{opacity:.75}}50%{{opacity:1}}}}.{n}{{animation:{n} 2.6s steps(4) infinite}}')
    body += (f'<g class="{n_pl}"><g class="{n}">{layers(pool(H, PX, PY, 30, 30, above), "#2f7fd0", .07, 4)}'
             f'{layers(pool(H, PX, G[PX] + 1, 38, 11, lit, 1.1), "#3f92e0", .13, 4)}</g>'
             f'{embers(an, PX, PY + 6, 7, 30, 41, colors=("#7cc8f5", "#2f7fd0"))}</g>')
    swirl = ''.join(f'<g style="animation:pfr {sec}s steps(1,end) infinite;animation-delay:-{k * sec / len(pf):.2f}s">{c.paths()}</g>'
                    for seq, sec in ((wells, 5.6), (pf, 1.2)) for k, c in enumerate(seq))
    body += f'<g class="{n_po}">{swirl}<g class="{n_fl}">{fl.paths()}</g></g>'
    def turn(k, prop):
        """Keyframes for visitor `k`: their 40 s visit is one half of an 80 s loop."""
        return ''.join(f'{at / 2 + 50 * k:g}%{{{css}}}' for at, css in prop)

    calm = [n_fl, n_po, n_pl]  # with reduced motion, the still picture is taken 16 s in: Ferris at the fire, portal open

    def visitor(k, x, y, parts, shadow, dist):
        """`parts` is (frames, frame time, from, to): which drawing to show during which part of the visit."""
        n, lamp, cold = an.uid('vi'), an.uid('vf'), an.uid('vp')
        calm.extend((n, lamp, cold))
        an.css.append(
            f'@keyframes {n}{{0%{{opacity:0}}'
            + turn(k, ((8, 'transform:translateX(0);opacity:0'), (8.5, 'opacity:.5'), (9, 'opacity:1'), (12, 'transform:translateX(0)'),
                       (34, f'transform:translateX(-{dist}px)'), (60, f'transform:translateX(-{dist}px)'),
                       (80, 'transform:translateX(0);opacity:1'), (81, 'opacity:.5'), (81.5, 'transform:translateX(0);opacity:0')))
            + f'100%{{transform:translateX(0);opacity:0}}}}.{n}{{animation:{n} {2 * T}s steps({dist}) infinite}}'
            # firelight grows on them as they come closer, the portal's as they go back
            f'@keyframes {lamp}{{0%{{opacity:0}}' + turn(k, ((22, 'opacity:0'), (33, 'opacity:1'), (61, 'opacity:1'), (72, 'opacity:0')))
            + f'100%{{opacity:0}}}}.{lamp}{{animation:{lamp} {2 * T}s steps(6) infinite}}'
            f'@keyframes {cold}{{0%{{opacity:0}}' + turn(k, ((8, 'opacity:0'), (9, 'opacity:1'), (13, 'opacity:1'), (20, 'opacity:0'), (73, 'opacity:0'), (79, 'opacity:1'), (82, 'opacity:0')))
            + f'100%{{opacity:0}}}}.{cold}{{animation:{cold} {2 * T}s steps(6) infinite}}')
        out = ''
        for frames, sec, a, b in parts:
            art = (an.frames(frames, 0, 0, sec)
                   + f'<g class="{lamp}">{an.frames([lit_from(c, -1, "#ffd79a", "#ff9a4a") for c in frames], 0, 0, sec)}</g>'
                   + f'<g class="{cold}">{an.frames([lit_from(c, 1, "#bfe8ff", "#3f92e0") for c in frames], 0, 0, sec)}</g>')
            if (a, b) != (0, 100):
                m = an.uid('vs')
                calm.append(m)
                an.css.append(f'@keyframes {m}{{0%{{opacity:0}}{turn(k, ((a, "opacity:1"), (b, "opacity:0")))}100%{{opacity:0}}}}'
                              f'.{m}{{animation:{m} {2 * T}s steps(1,end) infinite}}')
                art = f'<g class="{m}">{art}</g>'
            out += art
        return f'<g transform="translate({x} {y})"><g class="{n}"><g opacity=".4">{shadow.paths()}</g>{out}</g></g>'

    under = Canvas(44, 30)
    for row, (x0, x1) in enumerate(((6, 30), (4, 32), (7, 29))):
        under.rect(x0, 20 + row, x1 - x0, 1, '#000000')
    walk, rest = ferris()
    body += visitor(0, 364, ground - 21, [(walk, .18, 0, 34), (rest, .3, 34, 60), (walk, .18, 60, 100)], under, D)
    under = Canvas(40, 32)
    for row, (x0, x1) in enumerate(((7, 24), (5, 26), (8, 22))):
        under.rect(x0, 27 + row, x1 - x0, 1, '#000000')
    out_, rest, back = gopher()
    body += visitor(1, 367, ground - 28, [(out_, .16, 0, 34), (rest, .4, 34, 60), (back, .16, 60, 100)], under, D)
    an.css.append(f'@media (prefers-reduced-motion:reduce){{{",".join("." + c for c in calm)}{{animation-delay:-16s!important}}}}')
    # fire, warrior, embers
    fw, fh, ne, gr = {0: (0, 0, 0, 22), 1: (11, 14, 6, 32), 2: (17, 24, 14, 48), 3: (23, 34, 26, 64)}[tier]
    # warm air around the fire, breathing with it
    n = an.uid('wa')
    an.css.append(f'@keyframes {n}{{0%,100%{{opacity:.7}}40%{{opacity:1}}70%{{opacity:.8}}}}.{n}{{animation:{n} 2.2s steps(4) infinite}}')
    body += f'<g class="{n}">{layers(pool(H, fx, ground - 6, gr * 1.35, gr, above), "#c0602a", .05, 4)}</g>'
    if tier == 0:
        coals = C()
        for (dx, dy) in ((-3, -2), (-1, -3), (0, -2), (2, -3), (3, -2), (1, -2)):
            coals.px(fx + dx, ground + dy, '#b8321c')
        nn = an.uid('co')
        an.css.append(f'@keyframes {nn}{{0%,100%{{opacity:.4}}50%{{opacity:1}}}}.{nn}{{animation:{nn} 2.4s steps(3) infinite}}')
        body += f'<g class="{nn}">{coals.paths()}</g>'
        body += embers(an, fx, ground - 4, 8, 40, 31, colors=('#4a4652', '#3a3640'))
    else:
        body += an.frames(bonfire(8, fw, fh, 5), fx - fw // 2, ground - fh - 1, .11)
        body += embers(an, fx, ground - fh + 2, ne, 40 + fh, 22)
    body += knight(an, 149, ground)
    # dark foreground ridge: the nearest layer frames the scene and pushes the rest back
    ridge = C()
    r3 = random.Random(12)
    v = 0.0
    for x in range(GW):
        v = v * .86 + r3.uniform(-1.2, 1.2)
        side = abs(x - 205) / 205
        y0 = int(round(144 - 7 * side ** 2 + 1.8 * math.sin(x / 17.0 + 1) + v))
        ridge.rect(x, y0, 1, H - y0, '#070608')
        if r3.random() < .14:
            ridge.rect(x, y0 - r3.randint(1, 3), 1, 3, '#070608')  # dry grass
    body += ridge.paths()
    # low fog in front
    body += drifting(an, fog(9, ground - 4, H, .5), 50, .3, reverse=True)
    body += t
    # ragged, crumbling edges that dissolve into transparency
    er = random.Random(99)
    def walk(n, lo, hi, step=.9):
        v, out = (lo + hi) / 2, []
        for _ in range(n):
            v = min(hi, max(lo, v + er.uniform(-step, step)))
            out.append(v)
        return [sum(out[max(0, i - 3):i + 4]) / len(out[max(0, i - 3):i + 4]) for i in range(n)]
    top, bot = walk(GW, 1, 5), walk(GW, 2, 10, 1.3)
    lef, rig = walk(H, 2, 9), walk(H, 2, 9)
    holes = C()
    for y in range(H):
        for x in range(GW):
            d = min(y - top[x], (H - 1 - y) - bot[x], x - lef[y], (GW - 1 - x) - rig[y])
            # corners crumble more
            cd = min(((x - cx) ** 2 + (y - cy) ** 2) ** .5 for cx, cy in ((0, 0), (GW, 0), (0, H), (GW, H)))
            d = min(d, cd - 14)
            if d < 0 or (d < 5 and d / 5 < BAYER[y % 4, x % 4] * .9 + er.uniform(-.15, .15)):
                holes.px(x, y, '#000000')
    mask_d = holes.paths().split('d="')[1].split('"')[0] if holes.paths() else ''
    defs = (f'<defs><mask id="edge" maskUnits="userSpaceOnUse" x="0" y="0" width="{GW}" height="{H}">'
            f'<rect width="{GW}" height="{H}" fill="#fff"/><path d="{mask_d}" fill="#000"/></mask></defs>')
    hud = ''
    if 'souls' in V:
        num = f"{st['total']:,}"
        bx = 12
        t1, x0, w = hud_text(num, x_left=bx + 12, baseline=144, fill='#e9e4d6')
        bw = int(12 + w + 6)
        box = C()
        box.rect(bx, 134, bw, 13, '#0b0a0e')
        box.rect(bx, 134, bw, 1, '#4a4652'); box.rect(bx, 146, bw, 1, '#26242c')
        box.rect(bx, 134, 1, 13, '#4a4652'); box.rect(bx + bw - 1, 134, 1, 13, '#26242c')
        wisp = Sprite(['..w..', '.wbw.', '.bwb.', 'bwwwb', '.bbb.'], {'w': '#f4f6ff', 'b': '#8fb4ff'})
        box.stamp(wisp, bx + 4, 137)
        hud += f'<g opacity=".92">{box.paths()}</g>' + t1
        # "+N" for this week's contributions, rising now and then
        t2, _, _ = hud_text(f"+{st['week']}", x_left=bx + 12, baseline=131, fill='#b9d0ff')
        nn = an.uid('gain')
        an.css.append(f'@keyframes {nn}{{0%,70%{{opacity:0;transform:translateY(0)}}72%{{opacity:1;transform:translateY(0)}}'
                      f'90%{{opacity:1;transform:translateY(-6px)}}94%,100%{{opacity:0;transform:translateY(-6px)}}}}'
                      f'.{nn}{{animation:{nn} 12s steps(6) infinite}}')
        hud += f'<g class="{nn}">{t2}</g>'
    labels = []
    if 'runes' in V:
        labels.append(f"last 30 days: {sum(1 for c in st['days30'] if c > 0)} active")
    if labels:
        text = '  -  '.join(labels)
        if 'souls' in V:
            t1, _, _ = hud_text(text, x_right=404, baseline=144, fill='#c98a4a')
        else:
            t1, _, _ = hud_text(text, x_left=16, baseline=144, fill='#c98a4a')
        hud += t1
    return pix.wrap(defs + f'<g mask="url(#edge)">{body}</g>' + hud, an.style(), 'Thanks for stopping by')


if __name__ == '__main__':
    import argparse, json
    ap = argparse.ArgumentParser(description='Render the pixel-art README footer')
    ap.add_argument('--variant', default='base', help='base, or any of souls,fire,runes joined by commas')
    ap.add_argument('--stats', help='JSON file with total, week, days30')
    ap.add_argument('-o', '--out', default='footer.svg')
    a = ap.parse_args()
    stats = json.load(open(a.stats)) if a.stats else None
    s = scene_d(a.variant, stats)
    open(a.out, 'w', encoding='utf-8', newline='').write(s)
    print(len(s))
