import random
import numpy as np
from pix import Canvas, Sprite, Anim, ferris_frames, text_svg, wrap, GW, GH, BAYER, rgb, hx

import os
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
JACQUARD = os.path.join(ASSETS, 'fonts', 'jacquard-12-latin-400-normal.woff')
SILK = os.path.join(ASSETS, 'fonts', 'silkscreen-latin-400-normal.woff')
PRESS = os.path.join(ASSETS, 'fonts', 'press-start-2p-latin-400-normal.woff')
FERRIS = ferris_frames(os.path.join(ASSETS, 'ferris_64.gif'))

FLAME_PAL = {'r': '#b8321c', 'o': '#f07a22', 'y': '#ffc94a', 'w': '#fff3c4'}


def flames(n, w, h, seed):
    rnd = random.Random(seed)
    out = []
    for f in range(n):
        rows = [['.'] * w for _ in range(h)]
        mid = (w - 1) / 2
        for x in range(w):
            d = abs(x - mid) / (mid + .5)
            top = h * (1 - d ** 1.3) * rnd.uniform(.72, 1.0)
            if d < .2:
                top = max(top, h * rnd.uniform(.85, 1.0))
            for y in range(h):
                t = (h - 1 - y)
                if t < top:
                    frac = t / max(top, 1)
                    if d < .35 and frac < .45:
                        ch = 'w' if frac < .2 and d < .2 else 'y'
                    elif d < .65 and frac < .75:
                        ch = 'o'
                    else:
                        ch = 'r'
                    rows[y][x] = ch
        # stray tongues
        for _ in range(2):
            x = rnd.randint(int(mid - 2), int(mid + 2))
            y = rnd.randint(0, 3)
            if 0 <= x < w:
                rows[y][x] = 'r'
        out.append(Sprite([''.join(r) for r in rows], FLAME_PAL))
    return out


def patrol(anim, inner, x, y, dist, dur=16):
    name = anim.uid('w')
    anim.css.append(
        f'@keyframes {name}{{0%{{transform:translateX(0)}}45%{{transform:translateX({dist}px)}}'
        f'50%{{transform:translateX({dist}px)}}95%{{transform:translateX(0)}}100%{{transform:translateX(0)}}}}'
        f'.{name}{{animation:{name} {dur}s steps({dist}) infinite}}')
    return f'<g transform="translate({x} {y})"><g class="{name}">{inner}</g></g>'


def ferris(anim, x, y, dist):
    inner = anim.frames(FERRIS, 0, 0, .18)
    return patrol(anim, inner, x, y, dist)


def embers(anim, cx, top, n, rise, seed, colors=('#ffb347', '#ff7a2a')):
    rnd = random.Random(seed)
    anim.css.append(f'@keyframes rise{seed}{{0%{{transform:translate(0,0);opacity:0}}10%{{opacity:1}}'
                    f'100%{{transform:translate(var(--dx),-{rise}px);opacity:0}}}}')
    out = []
    for i in range(n):
        x = cx + rnd.randint(-4, 4)
        dur = rnd.uniform(2.4, 4.4)
        out.append(f'<rect x="{x}" y="{top}" width="1" height="1" fill="{rnd.choice(colors)}" '
                   f'style="--dx:{rnd.randint(-14, 14)}px;animation:rise{seed} {dur:.2f}s steps({rise}) infinite;'
                   f'animation-delay:-{rnd.uniform(0, dur):.2f}s"/>')
    return ''.join(out)


def stars(anim, n, y0, y1, seed, colors=('#9c8f7a', '#d8ccb0', '#6f6a80')):
    rnd = random.Random(seed)
    anim.css.append('@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}')
    out = []
    for i in range(n):
        x, y = rnd.randint(4, GW - 5), rnd.randint(y0, y1)
        d = rnd.uniform(2.5, 6)
        out.append(f'<rect x="{x}" y="{y}" width="1" height="1" fill="{rnd.choice(colors)}" '
                   f'style="animation:tw {d:.1f}s steps(3) infinite;animation-delay:-{rnd.uniform(0, d):.1f}s"/>')
    return ''.join(out)


def sky(cv, bands, y0=0, y1=GH):
    """Vertical gradient between band colours with ordered dithering."""
    cols = [rgb(c) for c in bands]
    n = len(cols) - 1
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0 - 1)) * n
        i = min(int(t), n - 1)
        f = max(0.0, (t - i - .7) / .3)
        for x in range(GW):
            c = cols[i + 1] if f > BAYER[y % 4, x % 4] else cols[i]
            cv.a[y, x] = (*c, 255)


def glow_overlay(anim, cx, cy, r, color, strength, period=2.2, lo=.35, hi=.9):
    ov = Canvas()
    for y in range(max(0, int(cy - r)), min(GH, int(cy + r) + 1)):
        for x in range(max(0, int(cx - r)), min(GW, int(cx + r) + 1)):
            d = ((x - cx) ** 2 + ((y - cy) * 1.5) ** 2) ** .5 / r
            if (1 - d) * strength > BAYER[y % 4, x % 4] + .55:
                ov.px(x, y, color)
    name = anim.uid('g')
    anim.css.append(f'@keyframes {name}{{0%,100%{{opacity:{lo}}}40%{{opacity:{hi}}}70%{{opacity:{(lo + hi) / 2:.2f}}}}}'
                    f'.{name}{{animation:{name} {period}s steps(4) infinite}}')
    return f'<g class="{name}">{ov.paths()}</g>'


def ornament_line(cv, x0, x1, y, col, dia):
    for x in range(x0, x1):
        cv.px(x, y, col)
    for xd in (x0 - 3, x1 + 1):
        for dx, dy in ((1, -1), (0, 0), (1, 0), (2, 0), (1, 1)):
            cv.px(xd + dx, y + dy, dia)


# ---------------------------------------------------------------- knight + props
KPAL = {'k': '#0b0a0f', 'm': '#34363f', 'l': '#5b5e6b', 'r': '#c86a2c', 'p': '#7a1e1e'}
K_HEAD = Sprite([
    '.....pp...........',
    '....pp............',
    '...pp..kkkkk......',
    '...p..kmmmmmk.....',
    '......kmmmmlrk....',
    '.....kmmmmmlrk....',
    '.....kmmkkkkkk....',
    '.....kmmmmmlrk....',
    '.....kmmmmmlrk....',
    '......kmmmmrk.....',
    '.......kkkkk......',
], KPAL)
K_BODY = Sprite([
    '....kkkmmmmmkk....',
    '...kmmmmmmmmmlrk..',
    '..kmmmmmmmmmmlrk..',
    '..kmmmmmmmmmmmlrk.',
    '..kmmmmmmmmkkmmrk.',
    '..kmmmmmmmk..kmlrk',
    '..kmmmmmmmk..kmlrk',
    '..kmmmmmmmmk.kmlrk',
    '.kmmmmmmmmmmkkmlrk',
    '.kmmmmmmmmmmmmmlrk',
    'kmmmmmmmmmmmmmmlrk',
    'kkkkkkkkkkkkkkkkkk',
], KPAL)
SWORD = Sprite(['.y.', '.g.', '.g.', 'ccc', '.b.', '.b.', '.b.', '.b.', '.b.', '.b.', '.b.', '.b.', '.b.', '.b.', '.b.', '.b.'],
               {'y': '#d9a441', 'g': '#4a2d1a', 'c': '#8a6a34', 'b': '#a9acb7'})


def knight(anim, x, ground):
    y0 = ground - 23
    name = anim.uid('d')
    anim.css.append(f'@keyframes {name}{{0%,55%{{transform:translateY(0)}}62%,88%{{transform:translateY(1px)}}100%{{transform:translateY(0)}}}}'
                    f'.{name}{{animation:{name} 6s steps(1,end) infinite}}')
    return (K_BODY.svg(x, y0 + 11) +
            f'<g class="{name}">{K_HEAD.svg(x, y0)}</g>' +
            SWORD.svg(x + 20, ground - 16))



BAT = [Sprite(['k.......k', 'kk.krk.kk', '.kkkkkkk.', '...k.k...'], {'k': '#06050b', 'r': '#8a1d1d'}),
       Sprite(['...krk...', '.kkkkkkk.', 'kk.....kk', 'k.......k'], {'k': '#06050b', 'r': '#8a1d1d'})]


def bat(an, y, dur, delay, bob):
    name = an.uid('b')
    an.css.append(f'@keyframes {name}{{0%{{transform:translate(-12px,0)}}25%{{transform:translate(100px,-{bob}px)}}'
                  f'50%{{transform:translate(210px,0)}}75%{{transform:translate(320px,-{bob}px)}}100%{{transform:translate(432px,0)}}}}'
                  f'.{name}{{animation:{name} {dur}s steps(110) infinite;animation-delay:-{delay}s}}')
    return f'<g class="{name}">{an.frames(BAT, 0, y, .16)}</g>'


