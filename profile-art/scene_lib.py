import random
from pix import Sprite, GW

import os
ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets')
JACQUARD = os.path.join(ASSETS, 'fonts', 'jacquard-12-latin-400-normal.woff')
SILK = os.path.join(ASSETS, 'fonts', 'silkscreen-latin-400-normal.woff')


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


def stars(anim, n, y0, y1, seed, colors=('#9c8f7a', '#d8ccb0', '#6f6a80'), hidden=None):
    rnd = random.Random(seed)
    anim.css.append('@keyframes tw{0%,100%{opacity:.15}50%{opacity:1}}')
    out = []
    for i in range(n):
        x, y = rnd.randint(4, GW - 5), rnd.randint(y0, y1)
        d = rnd.uniform(2.5, 6)
        if hidden is not None and hidden[y, x]:
            continue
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


