"""Pixel-art header banners for the top of the profile README."""
import math
import random
import numpy as np
import pix
from pix import Canvas, Sprite, Anim, text_svg, GW, BAYER, rgb
from scene_lib import JACQUARD, SILK, FERRIS, embers, flames

H = 92


def C():
    return Canvas(GW, H)


def ragged(seed, top=(1, 5), bot=(1, 6), side=(2, 8), corner=12):
    er = random.Random(seed)

    def walk(n, lo, hi, step=.9):
        v, out = (lo + hi) / 2, []
        for _ in range(n):
            v = min(hi, max(lo, v + er.uniform(-step, step)))
            out.append(v)
        return [sum(out[max(0, i - 3):i + 4]) / len(out[max(0, i - 3):i + 4]) for i in range(n)]
    t, b = walk(GW, *top), walk(GW, *bot)
    l, r = walk(H, *side), walk(H, *side)
    holes = C()
    for y in range(H):
        for x in range(GW):
            d = min(y - t[x], (H - 1 - y) - b[x], x - l[y], (GW - 1 - x) - r[y])
            cd = min(((x - cx) ** 2 + (y - cy) ** 2) ** .5 for cx, cy in ((0, 0), (GW, 0), (0, H), (GW, H)))
            d = min(d, cd - corner)
            if d < 0 or (d < 5 and d / 5 < BAYER[y % 4, x % 4] * .9 + er.uniform(-.15, .15)):
                holes.px(x, y, '#000000')
    p = holes.paths()
    d = p.split('d="')[1].split('"')[0] if p else ''
    return (f'<defs><mask id="edge" maskUnits="userSpaceOnUse" x="0" y="0" width="{GW}" height="{H}">'
            f'<rect width="{GW}" height="{H}" fill="#fff"/><path d="{d}" fill="#000"/></mask></defs>')


def silk(text, baseline, fill, cx=GW / 2, shadow='#000000'):
    return text_svg(text, SILK, 125, baseline, fill, shadow, cx=cx)


def big_blackletter(text, baseline, fill, shadow, cx=GW / 2, scale=2):
    # Jacquard 12 is drawn on a 60-unit pixel grid; unit 60/scale doubles every pixel
    return text_svg(text, JACQUARD, 60 / scale, baseline, fill, shadow, cx=cx)


def ash(an, n, seed, color='#8a8590', fall=H):
    rnd = random.Random(seed)
    an.css.append(f'@keyframes ash{seed}{{0%{{transform:translate(0,0);opacity:0}}10%{{opacity:.9}}'
                  f'100%{{transform:translate(var(--dx),{fall}px);opacity:0}}}}')
    out = []
    for _ in range(n):
        dur = rnd.uniform(6, 11)
        out.append(f'<rect x="{rnd.randint(0, GW)}" y="{rnd.randint(-10, 20)}" width="1" height="1" fill="{color}" '
                   f'style="--dx:{rnd.randint(-20, 20)}px;animation:ash{seed} {dur:.1f}s steps({fall}) infinite;'
                   f'animation-delay:-{rnd.uniform(0, dur):.1f}s"/>')
    return ''.join(out)


# ------------------------------------------------------------------ 1. Path of Exile style HUD
def orb(an, cx, cy, r, level, liquid, dark, light, frame, label_parts):
    """A glass globe lit from the top left, in a bevelled metal ring, filled to `level` (0..1)."""
    L = (-.55, -.6, .58)
    ln = math.sqrt(sum(c * c for c in L))
    L = tuple(c / ln for c in L)

    def shade(x, y):
        dx, dy = (x - cx) / r, (y - cy) / r
        d2 = dx * dx + dy * dy
        nz = math.sqrt(max(0.0, 1 - d2))
        return max(0.0, dx * L[0] + dy * L[1] + nz * L[2]), d2

    body = ''
    base = C()
    # bevelled ring: lit on the top left, in shadow on the bottom right
    for y in range(cy - r - 5, cy + r + 6):
        for x in range(cx - r - 5, cx + r + 6):
            d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
            if r < d <= r + 4:
                ang = math.atan2(y - cy, x - cx)
                lit = math.cos(ang - math.atan2(-.6, -.55))  # 1 facing the light
                v = lit * .5 + .5
                band = d - r
                if band <= 1 or band > 3.5:
                    c = '#1a130a'
                elif v > .8 + (BAYER[y % 4, x % 4] - .5) * .15:
                    c = '#e0c27a'
                elif v > .5:
                    c = frame[1]
                elif v > .22:
                    c = frame[0]
                else:
                    c = '#3a2c18'
                base.px(x, y, c)
            elif r + 4 < d <= r + 5:
                base.px(x, y, '#0d0a06')
    # four small studs on the ring
    for k in range(4):
        ang = math.pi / 4 + k * math.pi / 2
        sx, sy = int(round(cx + math.cos(ang) * (r + 2.5))), int(round(cy + math.sin(ang) * (r + 2.5)))
        base.rect(sx - 1, sy - 1, 2, 2, '#f2d98a'); base.px(sx, sy, '#6b5530')
    # empty glass: faint inner glow toward the light
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if ((x - cx) ** 2 + (y - cy) ** 2) ** .5 <= r:
                sh, _ = shade(x, y)
                base.px(x, y, '#1d1517' if sh > .75 + (BAYER[y % 4, x % 4] - .5) * .3 else '#0c0809')
    body += base.paths()

    surf = int(round(cy + r - 2 * r * level))
    frames = []
    for f in range(4):
        lq = C()
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if ((x - cx) ** 2 + (y - cy) ** 2) ** .5 > r:
                    continue
                wave = surf + round(1.2 * math.sin(x / 3.0 + f * math.pi / 2))
                if y < wave:
                    continue
                sh, d2 = shade(x, y)
                t = sh + (BAYER[y % 4, x % 4] - .5) * .22
                c = dark if t < .38 else liquid if t < .72 else light
                if y == wave:
                    c = light
                lq.px(x, y, c)
        br = random.Random(cx)
        for b in range(7):
            bx = cx + br.randint(-r // 2, r // 2)
            by = cy + r - 3 - ((br.randint(0, 2 * r) + f * 4) % max(1, (cy + r - surf - 4)))
            if lq.a[by, bx, 3]:
                lq.px(bx, by, light)
        frames.append(lq)
    an.css.append('@keyframes orbw{0%{opacity:1}25%{opacity:0}100%{opacity:0}}')
    for k, lq in enumerate(frames):
        body += f'<g style="animation:orbw .9s steps(1,end) infinite;animation-delay:-{k * .225:.3f}s">{lq.paths()}</g>'

    # glass reflections: a bright specular spot, a soft sheen around it and a faint window bounce
    gl = C()
    hx, hy = cx - r * .42, cy - r * .45
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if ((x - cx) ** 2 + (y - cy) ** 2) ** .5 > r - 1:
                continue
            e = ((x - hx) / (r * .26)) ** 2 + ((y - hy) / (r * .17)) ** 2
            if e < .35:
                gl.px(x, y, '#ffffff')
            elif e < 1.0 and (1 - e) > BAYER[y % 4, x % 4] * .9:
                gl.px(x, y, '#f4ecdf')
    # a thin curved sheen along the upper-left edge
    for k in range(40):
        ang = math.pi + .35 + k * (1.2 / 40)
        x = int(round(cx + math.cos(ang) * (r - 3)))
        y = int(round(cy + math.sin(ang) * (r - 3)))
        gl.px(x, y, '#e8e0d6')
    body += f'<g opacity=".85">{gl.paths()}</g>'
    if not label_parts:
        return body
    t, _, _ = silk(label_parts, cy + r + 14, '#cdbf9b', cx=cx)
    return body + t


SLOT_ICONS = {
    'sword': ['......w', '.....wl', '....wl.', '.g.wl..', '..gl...', '..bg...', '.b..g..'],
    'shield': ['.mmmmm.', 'mrrrrrm', 'mrryrrm', 'mryyyrm', '.mrrrm.', '..mrm..', '...m...'],
    'scroll': ['.ppppp.', 'pcccccp', '.ckkkc.', '.ccccc.', '.ckkkc.', 'pcccccp', '.ppppp.'],
    'flask': ['..ggg..', '...n...', '..ooo..', '.ooyoo.', '.ooooo.', '.ooooo.', '..ooo..'],
    'gear': ['..s.s..', '.sssss.', 'sss.sss', '.s...s.', 'sss.sss', '.sssss.', '..s.s..'],
    'rune': ['..aaa..', '.a...a.', 'a..a..a', 'a.aaa.a', 'a..a..a', '.a...a.', '..aaa..'],
}
SLOT_PAL = {'w': '#e6e8ef', 'l': '#9aa0ad', 'g': '#b0883e', 'b': '#5a3a1e', 'm': '#8a6a34', 'r': '#7a1e1e', 'y': '#d9a441',
            'p': '#8a6a40', 'c': '#d9c79a', 'k': '#6b5a3a', 'n': '#5d6070', 'o': '#c2401a', 's': '#8f96a3', 'a': '#58b6e8'}


def header_poe(stats):
    global H
    H = 100
    an = Anim()
    rnd = random.Random(2)
    total, week = stats['total'], stats['week']
    active = sum(1 for c in stats['days30'] if c > 0)
    # level curve: 1 contribution a day for a year ~ level 32, 10 a day ~ level 100
    lv = 100 * math.sqrt(max(total, 0) / 3650)
    level = max(1, min(100, int(lv)))
    xp = 1.0 if level == 100 else lv - int(lv)

    # carved stone panel with its own crumbling edges; everything else stays transparent
    PX0, PX1, PY0, PY1 = 82, 338, 3, 97
    panel = C()
    er = random.Random(8)
    edge_l = [er.randint(0, 3) for _ in range(H)]
    edge_r = [er.randint(0, 3) for _ in range(H)]
    edge_t = [er.randint(0, 2) for _ in range(GW)]
    edge_b = [er.randint(0, 3) for _ in range(GW)]
    for y in range(PY0, PY1):
        for x in range(PX0, PX1):
            if x < PX0 + edge_l[y] or x > PX1 - 1 - edge_r[y] or y < PY0 + edge_t[x] or y > PY1 - 1 - edge_b[x]:
                continue
            n = rnd.random()
            panel.px(x, y, '#171412' if n < .45 else '#1b1815' if n < .8 else '#211d19' if n < .95 else '#0f0d0b')
    for x in range(PX0 + 4, PX1 - 4):
        panel.px(x, 46, '#0d0b09'); panel.px(x, 47, '#2a241e')
    for (x, y) in ((PX0 + 5, 7), (PX1 - 7, 7), (PX0 + 5, PY1 - 9), (PX1 - 7, PY1 - 9)):
        panel.rect(x, y, 2, 2, '#5a4a30'); panel.px(x, y, '#8a7448')
    body = panel.paths()

    # orbs: dithered shadow that fades into the page, bronze ring, stone cradle underneath
    def poe_orb(cx, cy, r, lvl, liquid, dark, light, label, value):
        out = ''
        sh = C()
        for y in range(cy - r - 12, cy + r + 13):
            for x in range(cx - r - 12, cx + r + 13):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
                if r + 4 < d < r + 12 and (1 - (d - r - 4) / 8) * .8 > BAYER[y % 4, x % 4]:
                    sh.px(x, y, '#000000')
        out += f'<g opacity=".7">{sh.paths()}</g>'
        cr = C()
        cr.poly_fill([(cx - r + 4, cy + r - 6), (cx + r - 4, cy + r - 6), (cx + r - 10, cy + r + 8), (cx - r + 10, cy + r + 8)], '#1f1b17')
        for x in range(cx - r + 10, cx + r - 9):
            cr.px(x, cy + r + 8, '#0d0b09')
        out += cr.paths()
        out += orb(an, cx, cy, r, lvl, liquid, dark, light, ('#5e4a2a', '#a8874a'), '')
        t1, _, _ = silk(label, 9, '#cdbf9b', cx=cx)
        t2, _, _ = silk(value, cy + r + 17, '#e9dcb8', cx=cx)
        return out + t1 + t2

    body += poe_orb(40, 46, 30, active / 30, '#a01c16', '#4a0808', '#e2503a', 'ACTIVITY', f'{active}/30 DAYS')
    body += poe_orb(380, 46, 30, min(1.0, week / 20), '#2552c2', '#0b1c5a', '#5f9cf2', 'WEEKLY COMMITS', f'{week}')

    t, _, _ = big_blackletter('Gabriel García', 29, '#e6d2a4', '#2a0d08')
    body += t
    t, _, _ = silk('SOFTWARE ENGINEER - FULL STACK, BACKEND & DATA', 41, '#9c927c')
    body += t

    # flask belt (1-5): his flasks from Skelmir_MRG and Eirdottir_MRG, drawn as original pixel bottles
    FK = '#2a2622'
    flasks = [
        ('wine', ['...ccc...', '...ggg...', '....k....', '...gkg...', '..gooog..', '.gooyoog.', 'gooooooog',
                  'goyoooyog', 'gooooooog', 'gooyoooog', '.gooooog.', '..ggggg..'],
         {'c': '#6b4a2a', 'g': '#c9a24a', 'k': FK, 'o': '#d9822b', 'y': '#ffe28a'}),
        ('progenesis', ['...ccc...', '...kkk...', '...kpk...', '..kpppk..', '.kpprppk.', 'kpppprppk', 'kprpppppk',
                        'kpprpprpk', 'kppprpppk', 'kpppprppk', '.kpprppk.', '..kpppk..', '...kkk...'],
         {'c': '#6b4a2a', 'k': '#3a2a3a', 'p': '#7b3fa0', 'r': '#c2304a'}),
        ('quicksilver', ['...ccc...', '...kkk...', 'w..kek..w', 'ww.kek.ww', '.wkeeekw.', '..keeek..', '..kesek..',
                         '..keeek..', '..kesek..', '..keeek..', '..keeek..', '..kkkkk..'],
         {'c': '#6b4a2a', 'k': FK, 'e': '#aab6c0', 's': '#ffffff', 'w': '#d9dde4'}),
        ('diamond', ['...ccc...', '...kkk...', '....k....', '...kdk...', '..kdddk..', '.kddsddk.', 'kdddddddk',
                     '.kdddddk.', '..kdsdk..', '...kdk...', '....k....'],
         {'c': '#6b4a2a', 'k': FK, 'd': '#9fe6ff', 's': '#ffffff'}),
    ]
    fx0 = 98
    belt = C()
    belt.rect(fx0 - 4, 69, 5 * 14 + 4, 2, '#3a2a18'); belt.rect(fx0 - 4, 71, 5 * 14 + 4, 1, '#1a120a')
    for i, (_, rows, pal) in enumerate(flasks):
        sp = Sprite(rows, pal)
        belt.stamp(sp, fx0 + i * 14, 69 - sp.h)
    body += belt.paths()
    # bismuth flask: rainbow liquid that keeps shifting
    RB = ['#e0403a', '#f0a030', '#f2e04a', '#5ac85a', '#3aa0e0', '#9a5ae0']
    shape = ['...ccc...', '...kkk...', '..kbbbk..', '.kbbbbbk.', 'kbbbbbbbk', 'kbbbbbbbk', 'kbbbbbbbk',
             'kbbbbbbbk', '.kbbbbbk.', '..kkkkk..']
    bis = []
    for f in range(6):
        cvb = C()
        for yy, row in enumerate(shape):
            for xx, ch in enumerate(row):
                px_, py_ = fx0 + 4 * 14 + xx, 69 - len(shape) + yy
                if ch == 'c':
                    cvb.px(px_, py_, '#6b4a2a')
                elif ch == 'k':
                    cvb.px(px_, py_, FK)
                elif ch == 'b':
                    cvb.px(px_, py_, RB[(xx + yy + f) % 6])
        bis.append(cvb)
    an.css.append('@keyframes bif{0%{opacity:1}16.667%{opacity:0}100%{opacity:0}}')
    for k, cvb in enumerate(bis):
        body += f'<g style="animation:bif 1.2s steps(1,end) infinite;animation-delay:-{k * .2:.2f}s">{cvb.paths()}</g>'
    # Wine of the Prophet glows when it procs
    wg = C()
    for (xx, yy) in ((-1, 3), (9, 3), (-1, 7), (9, 7), (4, -1), (-1, 10), (9, 10)):
        wg.px(fx0 + xx, 57 + yy, '#ffe28a')
    n = an.uid('wn')
    an.css.append(f'@keyframes {n}{{0%,60%,100%{{opacity:0}}70%,85%{{opacity:1}}}}.{n}{{animation:{n} 4s steps(1,end) infinite}}')
    body += f'<g class="{n}">{wg.paths()}</g>'
    for i in range(5):
        t, _, _ = silk(str(i + 1), 79, '#7d735e', cx=fx0 + i * 14 + 4.5)
        body += t

    # skill bar like his: main skills on the mouse, mobility on W and E, then Q R F
    GEMS = [('L', '#2c7a44', 'viper'), ('R', '#2c7a44', 'kinetic'), ('Q', '#8a2a22', 'cyclone'),
            ('W', '#2c7a44', 'blades'), ('E', '#2a4f9e', 'frostblink'), ('R', '#2a4f9e', 'desecrate'), ('F', '#2a4f9e', 'despair')]
    GLY = {
        'viper': ['...ggg.', '..gyggg', '.gg.ww.', 'gg..w..', 'g......', 'gg....p', '.ggg..p'],
        'kinetic': ['.c...c.', '..c.c..', 'c.cwc.c', '..wWw..', 'c.cwc.c', '..c.c..', '.c...c.'],
        'cyclone': ['sssssss', '.sstss.', '..sts..', '..ss...', '...ss..', '..ss...', '...s...'],
        'blades': ['..sss..', '.s...l.', 's..o..l', 's.o.o.s', 'l..o..s', '.l...s.', '..sss..'],
        'frostblink': ['...f...', '.f.f.f.', '..fff..', 'fffwfff', '..fff..', '.f.f.f.', '...f...'],
        'desecrate': ['.b...b.', '..b.b..', '.b..b..', '..b....', 'vvvvvvv', 'v.vv.vv', 'vvvvvvv'],
        'despair': ['..ppp..', '.p...p.', 'p.ddd.p', 'p.d.d.p', 'p..d..p', '.p.d.p.', '..ppp..'],
    }
    GPAL = {'g': '#7fe08a', 'y': '#ffe14a', 'w': '#f3ead8', 'p': '#b6ff5a', 's': '#d9dde4', 'l': '#8fd0ff', 'o': '#ffffff',
            'c': '#7fe8ff', 'W': '#ffffff', 'd': '#e0a0ff', 'f': '#bfe9ff', 't': '#ff9a7a', 'b': '#b9f06a', 'v': '#5a8a3a'}
    GPAL_D = dict(GPAL, p='#c27ad8')
    MOUSE = {'L': ['.ldk.', 'lldkk', 'lldkk', 'kkkkk', 'kkkkk', 'kkkkk', '.kkk.'], 'R': ['.kdl.', 'kkdll', 'kkdll', 'kkkkk', 'kkkkk', 'kkkkk', '.kkk.']}
    sx0 = 214
    bar = C()
    for i, (key, gc, g) in enumerate(GEMS):
        x = sx0 + i * 16
        bar.rect(x, 53, 15, 15, '#0b0908')
        bar.rect(x, 53, 15, 1, '#6b5530'); bar.rect(x, 67, 15, 1, '#3a2e1c')
        bar.rect(x, 53, 1, 15, '#6b5530'); bar.rect(x + 14, 53, 1, 15, '#3a2e1c')
        bar.disc(x + 7, 60, 6.2, '#0b0908')
        bar.disc(x + 7, 60, 5.6, gc)
        bar.stamp(Sprite(GLY[g], GPAL_D if g == 'despair' else GPAL), x + 4, 57)
        if i < 2:
            bar.stamp(Sprite(MOUSE[key], {'l': '#f0e0b0', 'k': '#7d735e', 'd': '#1a1612'}), x + 5, 72)
    body += bar.paths()
    for i, (key, _, _) in enumerate(GEMS):
        if i >= 2:
            t, _, _ = silk(key, 79, '#7d735e', cx=sx0 + i * 16 + 7.5)
            body += t
    n = an.uid('cd')
    an.css.append(f'@keyframes {n}{{0%{{transform:scaleY(1)}}75%,100%{{transform:scaleY(0)}}}}'
                  f'.{n}{{transform-box:fill-box;transform-origin:50% 100%;animation:{n} 3.5s steps(13) infinite;animation-delay:-1s}}')
    body += f'<rect class="{n}" x="{sx0 + 4 * 16 + 1}" y="54" width="13" height="13" fill="#000" opacity=".65"/>'

    # experience bar and level
    xb = C()
    xb.rect(96, 84, 228, 4, '#0b0908'); xb.rect(96, 84, 228, 1, '#3a2e1c')
    fill = int(226 * xp)
    xb.rect(97, 85, fill, 2, '#c9a24a'); xb.rect(97, 85, fill, 1, '#f2d98a')
    for k in range(1, 10):
        xb.px(96 + k * 228 // 10, 85, '#3a2e1c'); xb.px(96 + k * 228 // 10, 86, '#3a2e1c')
    body += xb.paths()
    t, _, _ = silk(f'LEVEL {level}', 95, '#c9b98e')
    body += t

    body += ash(an, 14, 3, '#6a5f55')
    pix.GH = H
    return pix.wrap(body, an.style(), 'Gabriel García')


# ------------------------------------------------------------------ 2. black metal title
def thorn_vine(cv, x0, y0, direction, length, rnd, col, tip):
    x, y = x0, y0
    for i in range(length):
        x += direction
        y += rnd.choice((0, 0, 0, -1, 1)) if i > 3 else 0
        y = max(y0 - 6, min(y0 + 6, y))
        cv.px(x, y, col)
        if i % 5 == 2:
            s = rnd.choice((-1, 1))
            for k in range(1, rnd.randint(3, 6)):
                cv.px(x + direction * k // 2, y + s * k, col)
    for k in range(4):
        cv.px(x + direction * k, y, tip)


def header_metal(stats):
    global H
    H = 92
    an = Anim()
    cv = C()
    for y in range(H):
        for x in range(GW):
            cv.px(x, y, '#050506' if BAYER[y % 4, x % 4] > .1 else '#08080a')
    # faint full moon behind the name
    cv.tint_dither(210, 40, 38, '#141418', .9)
    cv.tint_dither(210, 40, 24, '#1d1d22', .9)
    rnd = random.Random(13)
    t, tx, tw = big_blackletter('Gabriel García', 44, '#e8e4dc', '#3d0a0a')
    # symmetric thorns growing out of the name
    for side, xs in ((-1, int(tx) - 2), (1, int(tx + tw) + 1)):
        for (dy, ln) in ((-8, 60), (0, 78), (8, 52)):
            thorn_vine(cv, xs, 34 + dy, side, ln, random.Random(dy + 40), '#3a3a42', '#7a1e1e')
    # a sword planted under the name
    for i in range(20):
        cv.px(210, 52 + i, '#8a8f9a'); cv.px(211, 52 + i, '#5d626d')
    cv.rect(204, 51, 14, 2, '#5a4528'); cv.rect(210, 45, 2, 6, '#3a2414'); cv.px(210, 44, '#8a6a34'); cv.px(211, 44, '#8a6a34')
    body = cv.paths()
    # crows circling
    crow = [Sprite(['k.....k', '.k...k.', '..kkk..', '...k...'], {'k': '#000000'}),
            Sprite(['.......', 'kk...kk', '..kkk..', '...k...'], {'k': '#000000'})]
    for i, (y, dur, dl) in enumerate(((14, 18, 0), (22, 24, 9), (10, 30, 20))):
        n = an.uid('cr')
        an.css.append(f'@keyframes {n}{{0%{{transform:translate(-10px,0)}}50%{{transform:translate(215px,-4px)}}100%{{transform:translate(430px,0)}}}}'
                      f'.{n}{{animation:{n} {dur}s steps(110) infinite;animation-delay:-{dl}s}}')
        body += f'<g class="{n}">{an.frames(crow, 0, y, .22)}</g>'
    body += t
    t2, _, _ = silk('SOFTWARE ENGINEER - FULL STACK, BACKEND & DATA', 84, '#77727c')
    body += t2
    # candles along the bottom
    for cx_ in (40, 60, 360, 380):
        c = C()
        c.rect(cx_, 74, 3, 8, '#cfc6b0'); c.px(cx_, 74, '#e9e2cf'); c.px(cx_ + 1, 73, '#2a2a2a')
        body += c.paths()
        body += an.frames(flames(3, 3, 5, cx_), cx_, 68, .2)
    body += ash(an, 30, 5, '#5a5560')
    # rare lightning
    n = an.uid('l')
    an.css.append(f'@keyframes {n}{{0%,92%,94%,96%,100%{{opacity:0}}93%{{opacity:.25}}95%{{opacity:.15}}}}.{n}{{animation:{n} 9s steps(1,end) infinite}}')
    body += f'<rect class="{n}" width="{GW}" height="{H}" fill="#c9d0e6"/>'
    pix.GH = H
    return pix.wrap(ragged(12) + f'<g mask="url(#edge)">{body}</g>', an.style(), 'Gabriel García')


# ------------------------------------------------------------------ 3. quest map on parchment
def header_map(stats):
    global H
    H = 92
    an = Anim()
    cv = C()
    rnd = random.Random(4)
    for y in range(H):
        for x in range(GW):
            n = rnd.random()
            cv.px(x, y, '#d8c39a' if n < .6 else '#cfb88c' if n < .9 else '#e2cfa8')
    # burnt darkening toward the edges
    for y in range(H):
        for x in range(GW):
            d = min(x, GW - 1 - x, y * 4, (H - 1 - y) * 3) / 34
            if d < 1 and (1 - d) * .9 > BAYER[y % 4, x % 4] + rnd.uniform(-.1, .1):
                cv.px(x, y, '#a88a5c' if d > .4 else '#7a5a34')
    INK, INK2 = '#4a3320', '#6b4c30'
    # mountains
    for (mx, mh) in ((108, 9), (120, 13), (132, 8), (282, 10), (296, 14), (310, 9)):
        for i in range(mh):
            cv.px(mx - i, 84 - mh + i, INK); cv.px(mx + i, 84 - mh + i, INK)
        for i in range(0, mh, 2):
            cv.px(mx + i // 2 + 1, 84 - mh + i + 2, INK2)
    # forest
    for tx in range(178, 232, 6):
        ty = 72 + (tx % 4)
        cv.px(tx, ty - 4, INK); cv.rect(tx - 1, ty - 3, 3, 1, INK); cv.rect(tx - 2, ty - 1, 5, 1, INK); cv.px(tx, ty, INK2)
    # river
    rx, ry = 250, 30
    for i in range(70):
        rx += 1 if i % 3 else 0
        ry += 1
        if ry > H - 6:
            break
        cv.px(rx + int(2 * math.sin(i / 5)), ry, '#5f7b86')
        cv.px(rx + int(2 * math.sin(i / 5)) + 1, ry, '#7d97a0')
    # route
    pts = [(28, 62), (70, 54), (110, 60), (150, 50), (190, 58), (232, 52), (270, 60), (318, 48), (362, 56), (396, 46)]
    route = []
    for (a, b) in zip(pts, pts[1:]):
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1]))
        for i in range(n):
            route.append((round(a[0] + (b[0] - a[0]) * i / n), round(a[1] + (b[1] - a[1]) * i / n)))
    for i, (x, y) in enumerate(route):
        if i % 4 < 2:
            cv.px(x, y, '#8a2a1a')
    # waypoints with labels
    marks = [(70, 54, "GALILEO"), (150, 50, "UTZ'TUTOR"), (232, 52, 'SEURAT'), (318, 48, 'CASHBOOK')]
    for (x, y, _) in marks:
        cv.rect(x - 2, y - 2, 5, 5, INK); cv.rect(x - 1, y - 1, 3, 3, '#c9a24a')
    # the goal: a banner flag
    gx, gy = 396, 46
    cv.rect(gx, gy - 16, 1, 16, INK)
    cv.rect(gx + 1, gy - 16, 9, 6, '#8a1f1f'); cv.px(gx + 9, gy - 11, '#d8c39a'); cv.px(gx + 8, gy - 11, '#8a1f1f')
    body = cv.paths()
    t, _, _ = big_blackletter('Gabriel García', 31, INK, '#b89c70', cx=120)
    body += t
    t, _, _ = silk('THE ROAD SO FAR', 41, INK2, cx=120, shadow='#e2cfa8')
    body += t
    for (x, y, label) in marks:
        t, _, _ = silk(label, y + 12, INK, cx=x, shadow='#e2cfa8')
        body += t
    t, _, _ = silk('FIRST DEV ROLE', 26, '#8a1f1f', cx=360, shadow='#e2cfa8')
    body += t
    # Ferris walks the route
    step = 3
    kf = []
    n = len(route[::step])
    for i, (x, y) in enumerate(route[::step]):
        kf.append(f'{i / (n - 1) * 85:.2f}%{{transform:translate({x - 16}px,{y - 22}px)}}')
    kf.append(f'100%{{transform:translate({route[-1][0] - 16}px,{route[-1][1] - 22}px)}}')
    mv = an.uid('mv')
    an.css.append(f'@keyframes {mv}{{{"".join(kf)}}}.{mv}{{animation:{mv} 30s steps(1,end) infinite}}')
    body += f'<g class="{mv}">{an.frames(FERRIS, 0, 0, .18)}</g>'
    pix.GH = H
    return pix.wrap(ragged(14) + f'<g mask="url(#edge)">{body}</g>', an.style(), 'Gabriel García: the road so far')


if __name__ == '__main__':
    import argparse, json
    from footer import SAMPLE
    ap = argparse.ArgumentParser(description='Render the pixel-art README header')
    ap.add_argument('--style', default='poe', choices=['poe', 'metal', 'map'])
    ap.add_argument('--stats', help='JSON file with total, week, days30')
    ap.add_argument('-o', '--out', default='header.svg')
    a = ap.parse_args()
    st = dict(SAMPLE, **(json.load(open(a.stats)) if a.stats else {}))
    fn = {'poe': header_poe, 'metal': header_metal, 'map': header_map}[a.style]
    open(a.out, 'w').write(fn(st))
