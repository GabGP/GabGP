import random
from pix import Sprite, ferris_frames, GW

import os
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
JACQUARD = os.path.join(ASSETS, 'fonts', 'jacquard-12-latin-400-normal.woff')
SILK = os.path.join(ASSETS, 'fonts', 'silkscreen-latin-400-normal.woff')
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


BAT = [Sprite(['k.......k', 'kk.krk.kk', '.kkkkkkk.', '...k.k...'], {'k': '#06050b', 'r': '#8a1d1d'}),
       Sprite(['...krk...', '.kkkkkkk.', 'kk.....kk', 'k.......k'], {'k': '#06050b', 'r': '#8a1d1d'})]


def bat(an, y, dur, delay, bob):
    name = an.uid('b')
    an.css.append(f'@keyframes {name}{{0%{{transform:translate(-12px,0)}}25%{{transform:translate(100px,-{bob}px)}}'
                  f'50%{{transform:translate(210px,0)}}75%{{transform:translate(320px,-{bob}px)}}100%{{transform:translate(432px,0)}}}}'
                  f'.{name}{{animation:{name} {dur}s steps(110) infinite;animation-delay:-{delay}s}}')
    return f'<g class="{name}">{an.frames(BAT, 0, y, .16)}</g>'


