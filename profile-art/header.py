"""Pixel-art header for the top of the profile README (Path of Exile style HUD)."""
import math
import random
import pix
from pix import Canvas, Sprite, Anim, text_svg, GW, BAYER, rgb
from scene_lib import JACQUARD, SILK

H = 92


def C():
    return Canvas(GW, H)


def night(seed=8):
    """A patch of night in GitHub's dark page colour: invisible there, and on the light theme it
    keeps the pale text readable, crumbling at the edges like the footer does."""
    er = random.Random(seed)

    def walk(n, hi, step=.9):
        v, out = hi / 2, []
        for _ in range(n):
            v = min(hi, max(0, v + er.uniform(-step, step)))
            out.append(v)
        return [sum(out[max(0, i - 3):i + 4]) / len(out[max(0, i - 3):i + 4]) for i in range(n)]
    t, b, l, r = walk(GW, 3), walk(GW, 4), walk(H, 3), walk(H, 3)
    cv = C()
    for y in range(H):
        for x in range(GW):
            d = min(y - t[x], (H - 1 - y) - b[x], x - l[y], (GW - 1 - x) - r[y])
            cd = min(((x - cx) ** 2 + (y - cy) ** 2) ** .5 for cx, cy in ((0, 0), (GW, 0), (0, H), (GW, H)))
            d = min(d, cd - 10)
            if d >= 5 or (d >= 0 and d / 5 >= BAYER[y % 4, x % 4] * .9 + er.uniform(-.15, .15)):
                cv.px(x, y, '#0d1117')
    return cv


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
def orb(an, cx, cy, r, level, tones, frame, label_parts):
    """A glass globe lit from the top left, in a bevelled metal ring, filled to `level` (0..1)
    with liquid in three flat, dithered `tones`: dark, middle and light."""
    surf = cy + r - 2 * r * level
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
            if r - .2 < d <= r + 4:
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
    # four small studs set flush into the ring, mirrored so they sit evenly
    a = round((r + 1.5) * math.sqrt(.5))
    for sx in (cx - a - 1, cx + a):
        for sy in (cy - a - 1, cy + a):
            base.rect(sx, sy, 2, 2, '#f2d98a'); base.px(sx + 1, sy + 1, '#6b5530')
    # empty glass: faint inner glow toward the light
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if ((x - cx) ** 2 + (y - cy) ** 2) ** .5 <= r - .2:
                sh, _ = shade(x, y)
                base.px(x, y, '#1d1517' if sh > .75 + (BAYER[y % 4, x % 4] - .5) * .3 else '#0c0809')
    body += base.paths()

    # liquid: flat shading like the ring, with slow currents that push the dithered edges around
    dark, mid, light = tones
    top = '#%02x%02x%02x' % tuple((p + q) // 2 for p, q in zip(rgb(dark), rgb(mid)))
    half = math.sqrt(max(0.0, r * r - (surf - cy) ** 2))
    tilt = half * .11  # we look slightly down on the surface, so it shows as a thin ellipse
    n, frames = 16, []
    for f in range(n if level > 0 else 0):
        lq, t = C(), 2 * math.pi * f / n
        for y in range(cy - r, cy + r + 1):
            for x in range(cx - r, cx + r + 1):
                if math.hypot(x - cx, y - cy) > r - .2:
                    continue
                u, v, dith = (x - cx) / r, (y - cy) / r, BAYER[y % 4, x % 4] - .5
                e = math.sqrt(max(0, 1 - ((x - cx) / max(half, 1)) ** 2))
                lip = surf + tilt * e + 1.1 * math.sin(x / 3.6 + t)  # near edge of the surface
                back = surf - tilt * e + .7 * math.sin(x / 4.6 - t)  # far edge
                if level >= 1:
                    lip = back = surf - 2  # full to the brim: no surface to see
                if y < back:
                    continue
                if y < lip:
                    c = mid if y < back + 1 or (1 - (u + .35) ** 2 * 1.6) * .9 > dith + .5 else top
                elif y < lip + 1:
                    c = light
                else:
                    # two slow, warped waves; each one comes and goes along its length
                    wu, wv = u + .2 * math.sin(3 * v + t), v + .17 * math.sin(3.4 * u - t + 2)
                    w1 = 1 - abs(math.sin(3.4 * wu + 2 * wv + .5 * math.sin(t)))
                    w2 = 1 - abs(math.sin(2.6 * wv - 3.1 * wu + 1 + .5 * math.cos(t)))
                    fade = .5 + .5 * math.sin(2.6 * u + 3.3 * v + 2 + t)
                    drift = fade * w1 ** 1.6 + (1 - fade) * w2 ** 1.6
                    k = shade(x, y)[0] + dith * .24
                    far = u * .68 + v * .74 > .84 + dith * .14  # steady light on the side facing away from the lamp
                    c = light if k + .12 * drift > .78 else mid if k + .52 * drift > .56 or far else dark
                lq.px(x, y, c)
        # drop stray pixels: a middle tone with almost no neighbours of its own reads as dirt
        is_mid = (lq.a[..., :3] == rgb(mid)).all(-1) & (lq.a[..., 3] > 0)
        for y in range(max(int(surf + tilt) + 4, cy - r + 3), cy + r - 1):
            for x in range(cx - r + 3, cx + r - 2):
                if is_mid[y, x] and is_mid[y - 1:y + 2, x - 1:x + 2].sum() < 4:
                    lq.px(x, y, dark)
        frames.append(lq)
    an.css.append(f'@keyframes orbw{{0%{{opacity:1}}{100 / n:.3f}%{{opacity:0}}100%{{opacity:0}}}}')
    for k, lq in enumerate(frames):
        body += f'<g style="animation:orbw 4.8s steps(1,end) infinite;animation-delay:-{k * 4.8 / n:.2f}s">{lq.paths()}</g>'

    # glass reflections: a small bright spot that follows the curve, and a thin sheen
    gl = C()
    hx, hy = cx - r * .43, cy - r * .45
    for y in range(cy - r, cy + r + 1):
        for x in range(cx - r, cx + r + 1):
            if ((x - cx) ** 2 + (y - cy) ** 2) ** .5 > r - 1:
                continue
            along, across = ((x - hx) - (y - hy)) * .707, ((x - hx) + (y - hy)) * .707
            e = (along / (r * .135)) ** 2 + (across / (r * .07)) ** 2
            if e < 1:
                gl.px(x, y, '#ffffff')
    # a thin curved sheen along the upper-left edge
    for k in range(40):
        ang = math.pi + .35 + k * (1.2 / 40)
        x = int(round(cx + math.cos(ang) * (r - 3)))
        y = int(round(cy + math.sin(ang) * (r - 3)))
        gl.px(x, y, '#e8e0d6')
    body += f'<g opacity=".72">{gl.paths()}</g>'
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


def slot(cv, x, y, w, h=15):
    """Recessed slot with a bronze edge, lit from the top left."""
    cv.rect(x, y, w, h, '#3a2e1c')
    cv.rect(x, y, w - 1, 1, '#6b5530'); cv.rect(x, y, 1, h - 1, '#6b5530')
    cv.rect(x + 1, y + 1, w - 2, h - 2, '#0b0908')


def tint(c, k):
    """Brighten (k > 0) or darken (k < 0) a colour without washing it out."""
    return '#%02x%02x%02x' % tuple(min(255, round(v * (1 + k) + max(0, k) * 24)) for v in rgb(c))


def bottle(c, rows, colour, x0, y0):
    """Pixel bottle with light from the top left, like the orbs: `colour(ch, x, y)` gives the flat colour.
    Cork and glass outline (c, k, g) keep their own colours; only what is inside gets shaded."""
    def inside(x, y):
        return 0 <= y < len(rows) and 0 <= x < len(rows[y]) and rows[y][x] not in '.ckgw'
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == '.':
                continue
            col = colour(ch, x, y)
            if inside(x, y):
                if not inside(x + 1, y) or not inside(x, y + 1):
                    col = tint(col, -.32)
                elif not inside(x - 1, y) or not inside(x, y - 1):
                    col = tint(col, .3)
            elif ch == 'c':
                col = tint(col, .22 if row[x - 1] != 'c' else -.25 if row[x + 1] != 'c' else 0)
            c.px(x0 + x, y0 + y, col)


def header_poe(stats):
    global H
    H = 110
    an = Anim()
    rnd = random.Random(2)
    total, week = stats['total'], stats['week']
    active = sum(1 for c in stats['days30'] if c > 0)
    commits = stats.get('commits', week)
    unit = 'COMMIT' if 'commits' in stats else 'CONTRIB'
    # level curve: 1 contribution a day for a year ~ level 32, 10 a day ~ level 100
    lv = 100 * math.sqrt(max(total, 0) / 3650)
    level = max(1, min(100, int(lv)))
    xp = 1.0 if level == 100 else lv - int(lv)

    # action bar: worn stone between the two orbs, with a chipped top edge; the bottom crumbles into the page
    BX0, BX1, BY0, BY1 = 44, 376, 48, 87
    bar = C()
    er = random.Random(8)
    for x in range(BX0, BX1):
        for y in range(BY0, BY1):
            left = BY1 - 1 - y
            if left < 6 and left / 6 < BAYER[y % 4, x % 4] * .8 + er.uniform(-.1, .2):
                continue
            n = rnd.random()
            bar.px(x, y, '#171412' if n < .45 else '#1b1815' if n < .8 else '#211d19' if n < .95 else '#0f0d0b')
        if er.random() < .9:
            bar.px(x, BY0, '#2e2822' if er.random() < .8 else '#3a332b')
        else:
            bar.a[BY0, x] = 0
    body = ash(an, 14, 3, '#6a5f55') + bar.paths()  # the ash drifts behind everything

    # orbs: dithered shadow that fades into the page, bronze ring, label above and value below
    def poe_orb(cx, cy, r, lvl, tones, label, value):
        out = ''
        sh = C()
        for y in range(cy - r - 12, cy + r + 13):
            for x in range(cx - r - 12, cx + r + 13):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
                if r + 4 < d < r + 12 and (1 - (d - r - 4) / 8) * .8 > BAYER[y % 4, x % 4]:
                    sh.px(x, y, '#000000')
        out += f'<g opacity=".7">{sh.paths()}</g>'
        out += orb(an, cx, cy, r, lvl, tones, ('#5e4a2a', '#a8874a'), '')
        t1, _, _ = silk(label, 9, '#cdbf9b', cx=cx)
        t2, _, _ = silk(value, cy + r + 18, '#e9dcb8', cx=cx)
        return out + t1 + t2

    # full at 20 active days (about every workday of the month) and at 40 commits (a busy week)
    body += poe_orb(44, 46, 30, min(1.0, active / 20), ('#330608', '#7c1210', '#bf3a2a'), 'ACTIVITY', f'{active} DAY' + 'S' * (active != 1))
    body += poe_orb(376, 46, 30, min(1.0, commits / 40), ('#08133c', '#1b3a86', '#4a78c0'), 'THIS WEEK', f'{commits} {unit}' + 'S' * (commits != 1))

    t, _, _ = big_blackletter('Gabriel García', 29, '#e6d2a4', '#2a0d08')
    body += t
    t, _, _ = silk('SOFTWARE ENGINEER - FULL STACK, BACKEND & DATA', 42, '#9c927c')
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
    fx0 = 115
    belt = C()
    for i in range(5):
        slot(belt, fx0 - 2 + i * 14, 51, 13)
    for i, (_, rows, pal) in enumerate(flasks):
        bottle(belt, rows, lambda ch, x, y, pal=pal: pal[ch], fx0 + i * 14, 64 - len(rows))
    body += belt.paths()
    # bismuth flask: rainbow liquid that keeps shifting
    RB = ['#e0403a', '#f0a030', '#f2e04a', '#5ac85a', '#3aa0e0', '#9a5ae0']
    shape = ['...ccc...', '...kkk...', '..kbbbk..', '.kbbbbbk.', 'kbbbbbbbk', 'kbbbbbbbk', 'kbbbbbbbk',
             'kbbbbbbbk', '.kbbbbbk.', '..kkkkk..']
    bis = []
    for f in range(6):
        cvb = C()
        bottle(cvb, shape, lambda ch, x, y, f=f: {'c': '#6b4a2a', 'k': FK}.get(ch) or RB[(x + y + f) % 6],
               fx0 + 4 * 14, 64 - len(shape))
        bis.append(cvb)
    an.css.append('@keyframes bif{0%{opacity:1}16.667%{opacity:0}100%{opacity:0}}')
    for k, cvb in enumerate(bis):
        body += f'<g style="animation:bif 1.2s steps(1,end) infinite;animation-delay:-{k * .2:.2f}s">{cvb.paths()}</g>'
    # Wine of the Prophet glows when it procs
    wg = C()
    for (xx, yy) in ((-1, 3), (9, 3), (-1, 7), (9, 7), (4, -1), (-1, 10), (9, 10)):
        wg.px(fx0 + xx, 52 + yy, '#ffe28a')
    n = an.uid('wn')
    an.css.append(f'@keyframes {n}{{0%,60%,100%{{opacity:0}}70%,85%{{opacity:1}}}}.{n}{{animation:{n} 4s steps(1,end) infinite}}')
    body += f'<g class="{n}">{wg.paths()}</g>'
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
    MOUSE = {'L': ['.ldk.', 'lldkk', 'lldkk', 'kkkkk', 'kkkkk', '.kkk.'], 'R': ['.kdl.', 'kkdll', 'kkdll', 'kkkkk', 'kkkkk', '.kkk.']}
    sx0 = 196
    bar = C()
    for i, (key, gc, g) in enumerate(GEMS):
        x = sx0 + i * 16
        slot(bar, x, 51, 15)
        # square tile that fills the slot, as on the skill bar in the game: a glow behind the symbol, dark corners
        for gy in range(-6, 7):
            for gx in range(-6, 7):
                d = math.hypot(gx, gy) + (BAYER[(58 + gy) % 4, (x + 7 + gx) % 4] - .5) * 1.1
                bar.px(x + 7 + gx, 58 + gy, tint(gc, .3 if d < 2.6 else 0 if d < 4.6 else -.35 if d < 6.3 else -.62))
        bar.stamp(Sprite(GLY[g], GPAL_D if g == 'despair' else GPAL), x + 4, 55)
        if i < 2:
            bar.stamp(Sprite(MOUSE[key], {'l': '#d9c79a', 'k': '#6f664f', 'd': '#1a1612'}), x + 5, 67)
    body += bar.paths()
    for i in range(5):
        t, _, _ = silk(str(i + 1), 73, '#7d735e', cx=fx0 + i * 14 + 4.5)
        body += t
    for i, (key, _, _) in enumerate(GEMS[2:], 2):
        t, _, _ = silk(key, 73, '#7d735e', cx=sx0 + i * 16 + 7.5)
        body += t
    n = an.uid('cd')
    an.css.append(f'@keyframes {n}{{0%{{transform:scaleY(1)}}75%,100%{{transform:scaleY(0)}}}}'
                  f'.{n}{{transform-box:fill-box;transform-origin:50% 100%;animation:{n} 3.5s steps(13) infinite;animation-delay:-1s}}')
    body += f'<rect class="{n}" x="{sx0 + 4 * 16 + 1}" y="52" width="13" height="13" fill="#000" opacity=".65"/>'

    # experience bar, set into the stone under the slots
    X0, X1 = 86, 334
    xb = C()
    xb.rect(X0, 76, X1 - X0, 4, '#0b0908'); xb.rect(X0, 76, X1 - X0, 1, '#050403'); xb.rect(X0, 79, X1 - X0, 1, '#2a241e')
    fill = int((X1 - X0 - 2) * xp)
    xb.rect(X0 + 1, 77, fill, 2, '#c9a24a'); xb.rect(X0 + 1, 77, fill, 1, '#f2d98a')
    for k in range(1, 10):
        xb.rect(X0 + k * (X1 - X0) // 10, 77, 1, 2, '#3a2e1c')
    body += xb.paths()
    t, _, _ = silk(f'LEVEL {level}', 94, '#9c927c')
    body += t

    pix.GH = H
    return pix.wrap(night().paths() + f'<g transform="translate(0 6)">{body}</g>', an.style(), 'Gabriel García')


if __name__ == '__main__':
    import argparse, json
    from footer import SAMPLE
    ap = argparse.ArgumentParser(description='Render the pixel-art README header')
    ap.add_argument('--stats', help='JSON file with total, week, days30')
    ap.add_argument('-o', '--out', default='header.svg')
    a = ap.parse_args()
    st = dict(SAMPLE, **(json.load(open(a.stats)) if a.stats else {}))
    open(a.out, 'w', encoding='utf-8', newline='').write(header_poe(st))
