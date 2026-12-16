import random
import pix
from pix import Canvas, Sprite, Anim, text_svg, GW, BAYER, rgb, flipped
from scene_lib import (flames, ferris, embers, stars, knight, bat, JACQUARD, SILK, FERRIS)

H = 130
pix.GH = H  # wrap() reads this


def C():
    return Canvas(GW, H)


def sky(cv, bands, y0, y1):
    cols = [rgb(c) for c in bands]
    n = len(cols) - 1
    for y in range(y0, y1):
        t = (y - y0) / max(1, (y1 - y0 - 1)) * n
        i = min(int(t), n - 1)
        f = max(0.0, (t - i - .7) / .3)
        for x in range(GW):
            cv.a[y, x] = (*(cols[i + 1] if f > BAYER[y % 4, x % 4] else cols[i]), 255)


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


def branch(cv, x, y, ang, length, w, depth, rnd, col, tips):
    import math
    x2 = x + math.cos(ang) * length
    y2 = y - math.sin(ang) * length
    line(cv, x, y, x2, y2, col, w)
    if depth == 0 or length < 4:
        tips.append((int(x2), int(y2)))
        return
    for _ in range(2 if rnd.random() < .8 else 3):
        branch(cv, x2, y2, ang + rnd.uniform(-.9, .9), length * rnd.uniform(.55, .78), max(1, w - 1), depth - 1, rnd, col, tips)


def glow(an, cx, cy, r, color, period=2.2, lo=.35, hi=.9):
    ov = C()
    for y in range(max(0, int(cy - r)), min(H, int(cy + r) + 1)):
        for x in range(max(0, int(cx - r)), min(GW, int(cx + r) + 1)):
            d = ((x - cx) ** 2 + ((y - cy) * 1.5) ** 2) ** .5 / r
            if (1 - d) > BAYER[y % 4, x % 4] + .55:
                ov.px(x, y, color)
    name = an.uid('g')
    an.css.append(f'@keyframes {name}{{0%,100%{{opacity:{lo}}}40%{{opacity:{hi}}}70%{{opacity:{(lo + hi) / 2:.2f}}}}}'
                  f'.{name}{{animation:{name} {period}s steps(4) infinite}}')
    return f'<g class="{name}">{ov.paths()}</g>'


def drifting(an, cv_wide, period, opacity, reverse=False):
    name = an.uid('f')
    a, b = (0, -GW) if not reverse else (-GW, 0)
    an.css.append(f'@keyframes {name}{{from{{transform:translateX({a}px)}}to{{transform:translateX({b}px)}}}}'
                  f'.{name}{{animation:{name} {period}s steps({GW}) infinite}}')
    return f'<g opacity="{opacity}"><g class="{name}">{cv_wide.paths()}</g></g>'


def chain(cv, x, y0, length, c1='#4a4752', c2='#25232b'):
    for i, y in enumerate(range(y0, y0 + length, 3)):
        if i % 2 == 0:
            cv.rect(x, y, 2, 3, c1); cv.px(x, y + 1, c2)
        else:
            cv.rect(x, y, 1, 3, c1); cv.px(x + 1, y + 1, c2)


CROW = [Sprite(['....kk..', '...kekkg', '..kkkk..', '.kkkkk..', 'kkkkk...', '..k.k...'],
               {'k': '#050507', 'e': '#7a1d1d', 'g': '#3a3a40'}),
        Sprite(['........', '....kk.g', '...kekg.', '.kkkkk..', 'kkkkk...', '..k.k...'],
               {'k': '#050507', 'e': '#7a1d1d', 'g': '#3a3a40'})]
CAGE = Sprite([
    '....kkk....',
    '...kbbbk...',
    '..kb.b.bk..',
    '.kkkkkkkkk.',
    '.k.b.b.b.k.',
    '.k.b.b.b.k.',
    '.k.bsss.bk.',
    '.k.sesesbk.',
    '.k.bsssbbk.',
    '.k.b.s.b.k.',
    '.k.b.b.b.k.',
    '.k.b.b.b.k.',
    '.kkkkkkkkk.',
    '..k.....k..',
], {'k': '#2c2b33', 'b': '#3f3e48', 's': '#cfc8b8', 'e': '#14121a'})


def finish_sprite(layer, rim='#c86a2c', outline='#0b0a0f', rim_skip=()):
    """Add a fire-side rim light (right edges) and a dark outline around a layer."""
    a = layer.a
    h, w = a.shape[:2]
    out = Canvas(w, h)
    out.a = a.copy()
    for y in range(h):
        for x in range(w):
            if a[y, x, 3] and (x + 1 >= w or not a[y, x + 1, 3]) and tuple(a[y, x, :3]) not in rim_skip:
                out.a[y, x, :3] = rgb(rim)
    for y in range(h):
        for x in range(w):
            if a[y, x, 3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                xx, yy = x + dx, y + dy
                if 0 <= xx < w and 0 <= yy < h and a[yy, xx, 3]:
                    out.a[y, x] = (*rgb(outline), 255)
                    break
    return out


def thick(cv, pts, c, w):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        for k in range(w):
            line(cv, x0, y0 + k, x1, y1 + k, c)


def warrior(an, x, ground):
    """Original heavy knight resting by the fire, greatsword strapped across his back."""
    W_, H_ = 32, 34
    M, L, D = '#3a3d48', '#5d6170', '#25272f'
    body = Canvas(W_, H_)
    # greatsword behind him
    body.rect(26, 12, 1, 22, '#c2c6cf'); body.rect(27, 12, 1, 22, '#8f949f')
    body.rect(23, 11, 8, 1, '#7a5a2a'); body.rect(26, 6, 2, 5, '#3a2414'); body.rect(26, 5, 2, 1, '#b0883e')
    # cape
    body.poly_fill([(5, 12), (12, 11), (11, 34), (0, 34), (1, 28), (3, 31), (2, 24)], '#4a1414')
    for (xx, yy) in ((1, 33), (4, 33), (7, 33), (2, 30)):
        body.px(xx, yy, '#2a0b0b')
    # legs (thigh to knee, shin to foot)
    thick(body, [(10, 25), (22, 21)], M, 4)
    thick(body, [(21, 22), (23, 31)], D, 3)
    body.rect(21, 31, 6, 2, D); body.rect(21, 31, 6, 1, M)
    # torso
    body.rect(8, 13, 10, 12, M); body.rect(9, 14, 2, 9, L); body.rect(8, 21, 10, 2, '#4a3420')
    # arm resting on the knee
    thick(body, [(15, 14), (21, 20)], L, 2); body.rect(20, 19, 3, 3, D)
    body = finish_sprite(body, rim_skip=(rgb('#8f949f'), rgb('#c2c6cf'), rgb('#7a5a2a'), rgb('#3a2414'), rgb('#b0883e')))
    head = Canvas(W_, H_)
    head.rect(9, 3, 9, 10, M); head.rect(9, 3, 9, 1, L); head.rect(10, 4, 2, 8, L)
    head.rect(12, 7, 6, 1, '#0b0a0f'); head.px(16, 9, '#0b0a0f'); head.px(16, 10, '#0b0a0f')
    head.rect(12, 2, 4, 1, '#7a1e1e'); head.rect(11, 1, 3, 1, '#7a1e1e')
    head = finish_sprite(head, rim_skip=(rgb('#0b0a0f'), rgb('#7a1e1e')))
    n = an.uid('dz')
    an.css.append(f'@keyframes {n}{{0%,55%{{transform:translateY(0)}}62%,88%{{transform:translateY(1px)}}100%{{transform:translateY(0)}}}}'
                  f'.{n}{{animation:{n} 6s steps(1,end) infinite}}')
    y0 = ground - H_ + 1
    return (f'<g transform="translate({x} {y0})">{body.paths()}'
            f'<g class="{n}">{head.paths()}</g></g>')


def wanderer(an, x, ground):
    """Original hooded wanderer hugging his knees, spear planted beside him."""
    W_, H_ = 28, 32
    CL, CD, CL2 = '#2b2d2a', '#1c1e1b', '#3b3e39'
    body = Canvas(W_, H_)
    # spear
    line(body, 24, 0, 24, 31, '#5a4a36'); body.px(24, 0, '#c2c6cf'); body.rect(23, 1, 3, 2, '#8f949f'); body.px(24, 3, '#8f949f')
    body.rect(22, 6, 5, 1, '#6b1c1c'); body.px(22, 7, '#6b1c1c'); body.px(26, 7, '#6b1c1c')
    # cloak: a hunched triangle with ragged hem
    body.poly_fill([(9, 8), (17, 8), (22, 30), (2, 30)], CL)
    for xx in range(2, 22, 3):
        body.px(xx, 30, CD); body.px(xx + 1, 31, CL)
    thick(body, [(6, 14), (9, 28)], CD, 1); thick(body, [(13, 12), (14, 28)], CD, 1)
    # knees and wrapped arms
    body.poly_fill([(13, 18), (21, 16), (22, 24), (14, 26)], CL2)
    body.rect(15, 19, 6, 2, '#4a3c2c')
    body = finish_sprite(body, rim_skip=(rgb('#5a4a36'), rgb('#c2c6cf'), rgb('#8f949f'), rgb('#6b1c1c')))
    head = Canvas(W_, H_)
    head.poly_fill([(8, 2), (14, 0), (19, 4), (19, 12), (9, 12)], CL)
    head.rect(13, 5, 5, 5, '#050506')
    head = finish_sprite(head, rim_skip=(rgb('#050506'),))
    eyes = Canvas(W_, H_)
    eyes.px(15, 7, '#d98a3a'); eyes.px(17, 7, '#d98a3a')
    n = an.uid('dz')
    an.css.append(f'@keyframes {n}{{0%,55%{{transform:translateY(0)}}62%,88%{{transform:translateY(1px)}}100%{{transform:translateY(0)}}}}'
                  f'.{n}{{animation:{n} 7s steps(1,end) infinite}}')
    b = an.uid('bl')
    an.css.append(f'@keyframes {b}{{0%,46%,50%,100%{{opacity:1}}47%,49%{{opacity:0}}}}.{b}{{animation:{b} 5s steps(1,end) infinite}}')
    y0 = ground - H_ + 1
    return (f'<g transform="translate({x} {y0})">{body.paths()}'
            f'<g class="{n}">{head.paths()}<g class="{b}">{eyes.paths()}</g></g></g>')


SAMPLE = {'total': 1922, 'week': 23, 'days30': [0, 3, 5, 0, 1, 8, 2, 0, 0, 4, 6, 1, 0, 2, 7, 3, 0, 1, 0, 5, 9, 2, 0, 0, 3, 4, 1, 6, 2, 3]}


def fire_tier(week):
    return 0 if week == 0 else 1 if week < 5 else 2 if week < 15 else 3


def hud_text(text, x_left=None, x_right=None, baseline=0, fill='#cfc8b8', shadow='#000000'):
    _, _, w = text_svg(text, SILK, 125, baseline, fill, shadow)
    cx = (x_left + w / 2) if x_left is not None else (x_right - w / 2)
    t, x0, w = text_svg(text, SILK, 125, baseline, fill, shadow, cx=cx)
    return t, x0, w


def scene_d(variant='base', stats=None, hero='knight'):
    st = dict(SAMPLE, **(stats or {}))
    V = set(variant.split(','))
    tier = fire_tier(st['week']) if 'fire' in V else 2
    light = {0: .35, 1: .7, 2: 1.0, 3: 1.1}[tier]
    an = Anim()
    cv = C()
    ground = 112
    rnd = random.Random(21)

    # sky, moon, distant land
    sky(cv, ['#060609', '#0b0b11', '#111118', '#17161e'], 0, ground + 8)
    mx, my = 300, 44
    cv.tint_dither(mx, my, 40, '#1c1c26', .9, mask=lambda x, y: y < ground)
    cv.disc(mx, my, 14, '#d9d5c9')
    for y in range(my - 14, my + 15):
        for x in range(mx - 14, mx + 15):
            if ((x - mx) ** 2 + (y - my) ** 2) ** .5 <= 14 and ((x - mx - 6) ** 2 + (y - my + 1) ** 2) ** .5 > 14:
                cv.px(x, y, '#a9a598')
    for (x, y, r) in ((3, -4, 2.2), (6, 4, 1.6), (-2, 6, 1.2), (8, -1, 1.0)):
        cv.disc(mx + x, my + y, r, '#bdb8aa')
    cv.poly_fill([(0, 96), (50, 84), (95, 92), (150, 80), (205, 90), (260, 78), (320, 88), (370, 80), (420, 90),
                  (420, ground + 8), (0, ground + 8)], '#111118')
    cv.poly_fill([(84, 104), (136, 68), (148, 68), (204, 104)], '#131118')
    cv.rect(137, 68, 11, 1, '#2a0f0c')
    for (x, y) in ((141, 69), (140, 70), (140, 71), (139, 72), (139, 73), (138, 75), (137, 76), (136, 78)):
        cv.px(x, y, '#6a1a10')
    # castle with spires, the moon behind it
    K = '#09090d'
    cv.rect(248, 74, 92, ground + 8 - 74, K)
    for x in range(248, 340, 5):
        cv.rect(x, 71, 3, 3, K)
    for (tx, tw, top) in ((242, 12, 58), (268, 14, 44), (296, 10, 52), (318, 16, 40), (338, 10, 62)):
        cv.rect(tx, top, tw, ground + 8 - top, K)
        cv.poly_fill([(tx - 1, top), (tx + tw / 2, top - tw * 1.8), (tx + tw + 1, top)], K)
    cv.rect(325, 6, 1, 8, K); cv.rect(275, 14, 1, 7, K)
    import numpy as np
    for x in range(236, 352):
        col = cv.a[:, x]
        for y in range(1, ground):
            if tuple(col[y, :3]) == rgb(K) and tuple(col[y - 1, :3]) != rgb(K):
                cv.px(x, y, '#1d1d26'); break

    # dead tree (left) with a hanging cage
    tips = []
    trunk = '#060608'
    for k in range(5):
        line(cv, 46 + k, ground, 44 + k, 70, trunk)
    branch(cv, 47, 70, 2.0, 22, 3, 4, rnd, trunk, tips)
    branch(cv, 47, 74, 0.9, 26, 3, 4, rnd, trunk, tips)
    branch(cv, 46, 62, 1.5, 18, 2, 3, rnd, trunk, tips)
    line(cv, 49, 80, 84, 70, trunk, 2)  # the branch that holds the cage
    for (x, y) in ((40, 112), (54, 112), (36, 111), (58, 111)):
        line(cv, 47, 108, x, y, trunk)

    # graveyard (right): stones, crosses, swords in the ground
    def stone(x, w, h):
        cv.rect(x, ground - h, w, h, '#26252d'); cv.rect(x + 1, ground - h - 1, w - 2, 1, '#26252d')
        cv.rect(x, ground - h, 1, h, '#34333d'); cv.rect(x + 2, ground - h + 3, w - 4, 1, '#1a1920')

    def cross(x, h):
        cv.rect(x, ground - h, 2, h, '#22212a'); cv.rect(x - 3, ground - h + 3, 8, 2, '#22212a')
        cv.px(x, ground - h, '#30303a')

    def sword(x, h, lean=0, base=None):
        base = ground if base is None else base
        for i in range(h):
            cv.px(x + (lean * i) // h, base - i, '#7d808a')
        top = base - h
        tx = x + (lean * (h - 1)) // h  # hilt sits right on top of the blade
        cv.rect(tx - 2, top, 5, 1, '#5a4528'); cv.rect(tx, top - 3, 1, 3, '#3a2414')
        cv.px(tx, top - 4, '#8a6a34')


    # ground: uneven, layered, Noita-like
    import math
    r2 = random.Random(77)
    hgt, h = [], 0.0
    for x in range(GW):
        h += r2.uniform(-1.1, 1.1); h *= .9
        hgt.append(h)
    sm = [sum(hgt[max(0, x - 2):x + 3]) / len(hgt[max(0, x - 2):x + 3]) for x in range(GW)]
    zones = ((144, 216), (222, 400))
    def wflat(x):
        d = min([0 if a <= x <= b else min(abs(x - a), abs(x - b)) for a, b in zones])
        return max(0.0, 1 - d / 10)
    raw = [sm[x] * 3.2 + 3.5 * math.sin(x / 21.0) + 2.0 * math.sin(x / 7.3 + 1.7) for x in range(GW)]
    G = [int(round(ground + raw[x] * (1 - wflat(x)))) for x in range(GW)]
    for x in range(1, GW - 1):
        if (1 - wflat(x)) > .9 and r2.random() < .12:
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
    for (x, h, lean) in ((104, 9, 0), (118, 12, 1), (236, 8, -1), (406, 10, 1)):
        sword(x, h, lean, G[x] + 1)
    fx = 200
    cv.tint_dither(fx, ground, 120 * light, '#1e1614', .9, mask=lambda x, y: y >= G[x])
    cv.tint_dither(fx, ground, 64 * light, '#33221a', 1.0, mask=lambda x, y: y >= G[x])
    cv.tint_dither(fx, ground - 10, 80, '#1a1316', .7, mask=lambda x, y: y < G[x] and cv.a[y, x, 3] and tuple(cv.a[y, x, :3]) != rgb(K))
    for i in range(16):
        cv.px(fx - 9 + i, ground - 1 - i // 5, '#3d2617'); cv.px(fx - 9 + i, ground - i // 5, '#21140c')
        cv.px(fx + 9 - i, ground - 1 - i // 5, '#4a2e1b'); cv.px(fx + 9 - i, ground - i // 5, '#21140c')
    for sx in (-12, -7, 7, 12):
        cv.rect(fx + sx - 1, ground - 1, 3, 2, '#3f3c44'); cv.px(fx + sx - 1, ground - 1, '#5a5662')

    # chains from the top edge

    # title with thorny rules
    t, tx, tw = text_svg('Thanks for stopping by, traveler', JACQUARD, 60, 22, '#ddd6c6', '#3a0b0b')
    for (a, b) in ((int(tx - 36), int(tx - 10)), (int(tx + tw + 10), int(tx + tw + 36))):
        for x in range(a, b):
            cv.px(x, 17, '#5a5560')
            if (x - a) % 6 == 0:
                cv.px(x, 16, '#5a5560'); cv.px(x + 3, 18, '#5a5560')

    # fog: two wide, repeating, dithered layers
    def fog(seed, y0, y1, density):
        w = C(); w.w = GW * 2
        import numpy as np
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

    # clouds crossing the moon
    clouds = fog(5, 34, 52, .55)

    body = cv.paths()
    body += stars(an, 40, 4, 64, 13, colors=('#8f8b9c', '#d6d1c4', '#5d5a6b'))
    # castle windows (dim red)
    win = C()
    for (x, y) in ((272, 60), (300, 64), (322, 52), (258, 86), (284, 92), (330, 82), (310, 96)):
        win.rect(x, y, 1, 2, '#b8402a')
    n = an.uid('win')
    an.css.append(f'@keyframes {n}{{0%,100%{{opacity:.9}}40%{{opacity:.5}}43%{{opacity:1}}70%{{opacity:.7}}}}.{n}{{animation:{n} 3s steps(1,end) infinite}}')
    body += f'<g class="{n}">{win.paths()}</g>'
    body += drifting(an, clouds, 70, .25)
    # distant lightning: a rare flash over the sky
    n = an.uid('l')
    an.css.append(f'@keyframes {n}{{0%,90%,93%,95%,100%{{opacity:0}}91%{{opacity:.22}}94%{{opacity:.12}}}}.{n}{{animation:{n} 11s steps(1,end) infinite}}')
    body += f'<rect class="{n}" width="{GW}" height="{ground}" fill="#9aa3c0"/>'
    body += bat(an, 34, 16, 0, 6) + bat(an, 50, 21, 9, 4)
    # swaying chains from the top edge
    for i, (x, ln) in enumerate(((6, 30), (20, 18), (398, 24), (412, 36))):
        ch = C(); chain(ch, x, 0, ln)
        if ln == 36:
            ch.rect(x - 1, ln, 4, 2, '#4a4752'); ch.px(x + 2, ln + 2, '#4a4752')
        n = an.uid('ch')
        an.css.append(f'@keyframes {n}{{0%,100%{{transform:translateX(0)}}25%{{transform:translateX(1px)}}75%{{transform:translateX(-1px)}}}}'
                      f'.{n}{{animation:{n} {3 + i * .7:.1f}s steps(1,end) infinite;animation-delay:-{i * .9:.1f}s}}')
        body += f'<g class="{n}">{ch.paths()}</g>'
    # volcano crater glow
    vg = C()
    vg.rect(138, 67, 9, 1, '#c2401a'); vg.rect(140, 66, 5, 1, '#e0702a')
    for (x, y) in ((141, 69), (140, 71), (139, 73), (137, 76)):
        vg.px(x, y, '#d2541f')
    n = an.uid('vo')
    an.css.append(f'@keyframes {n}{{0%,100%{{opacity:.55}}50%{{opacity:1}}}}.{n}{{animation:{n} 3.2s steps(3) infinite}}')
    body += f'<g class="{n}">{vg.paths()}</g>'
    # tattered banner on the tallest spire
    BAN = {'r': '#5e1414', 'd': '#3a0c0c'}
    banner = [Sprite(['rrrrrr', 'rrrrr.', 'rdrrrr', 'rrdr..', 'r.r...'], BAN),
              Sprite(['rrrrr.', 'rrrrrr', 'rrdrr.', 'rdrr.r', '.r.r..'], BAN)]
    body += an.frames(banner, 326, 6, .45)
    # a dragon crossing the sky now and then
    DR = {'k': '#050508', 'e': '#a8321c'}
    dragon = [Sprite(['......k...........', '.....kk...........', '....kkk.......kk..', 'kkkkkkkkkkkkkkkke.',
                      '..k.kkkkkkk...k...', '.......kk.........'], DR),
              Sprite(['..................', '..................', '..............kk..', 'kkkkkkkkkkkkkkkke.',
                      '..k.kkkkkkk...k...', '....kkk...........', '.....kk...........', '......k...........'], DR)]
    dragon = [flipped(d) for d in dragon]
    n = an.uid('dr')
    an.css.append(f'@keyframes {n}{{0%{{transform:translate(440px,0)}}35%{{transform:translate(-30px,6px)}}100%{{transform:translate(-30px,6px)}}}}'
                  f'.{n}{{animation:{n} 30s steps(235) infinite;animation-delay:-4s}}')
    body += f'<g class="{n}">{an.frames(dragon, 0, 28, .3)}</g>'
    # crow on the tree and swaying cage
    body += an.frames(CROW + [CROW[0]] * 6, 26, 44, .5)
    n = an.uid('sw')
    an.css.append(f'@keyframes {n}{{0%,100%{{transform:translateX(0)}}50%{{transform:translateX(2px)}}}}.{n}{{animation:{n} 4s steps(2) infinite}}')
    lan = C()
    chain(lan, 80, 71, 10)
    LANT = Sprite(['..kkk..', '.kmmmk.', 'kkkkkkk', 'kbyyybk', 'kbywybk', 'kbyyybk', 'kbyyybk', 'kkkkkkk', '..kkk..'],
                  {'k': '#1d1c22', 'm': '#3b3a44', 'b': '#3b3a44', 'y': '#e9a23b', 'w': '#fff0b0'})
    lan.stamp(LANT, 77, 81)
    halo = C()
    for y in range(72, 100):
        for x in range(64, 98):
            d = ((x - 80.5) ** 2 + ((y - 85) * 1.3) ** 2) ** .5 / 16
            if (1 - d) > BAYER[y % 4, x % 4] + .45 and not (77 <= x <= 83 and 81 <= y <= 89):
                halo.px(x, y, '#3a2a18')
    g2 = an.uid('lg')
    an.css.append(f'@keyframes {g2}{{0%,100%{{opacity:.5}}35%{{opacity:.85}}60%{{opacity:.65}}}}.{g2}{{animation:{g2} 1.7s steps(3) infinite}}')
    body += f'<g class="{n}"><g class="{g2}">{halo.paths()}</g>{lan.paths()}</g>'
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
    rn = C()
    for (x0, y0) in (() if 'runes' in V else ((132, 0), (262, 0))):
        gy = ground - 1
        for (dx, dy) in ((0, 0), (1, 0), (3, 0), (5, 0), (6, 0), (8, 0), (2, -1), (6, -1)):
            rn.px(x0 + dx, gy + dy + 1, '#d9822b')
    n2 = an.uid('rn')
    an.css.append(f'@keyframes {n2}{{0%,100%{{opacity:.25}}50%{{opacity:1}}}}.{n2}{{animation:{n2} 2.8s steps(4) infinite}}')
    body += f'<g class="{n2}">{rn.paths()}</g>'
    # a glowing flask beside the knight
    FL = Sprite(['.c.', '.n.', 'ooo', 'oyo', 'ooo'], {'c': '#6b4a2a', 'n': '#5d6070', 'o': '#d96a22', 'y': '#ffd27a'})
    body += FL.svg(146 if hero != 'knight' else 150, ground - 5)
    # Ferris arrives through a portal that only exists while he uses it
    import math
    T, D = 40, 140
    PX, PY, RX, RY = 382, ground - 15, 9, 14
    n_fe, n_fl, n_po = an.uid('fe'), an.uid('fl'), an.uid('po')
    an.css.append(
        f'@keyframes {n_fe}{{0%,8%{{transform:translateX(0);opacity:0}}8.5%{{opacity:.5}}9%{{transform:translateX(0);opacity:1}}'
        f'12%{{transform:translateX(0)}}34%{{transform:translateX(-{D}px)}}60%{{transform:translateX(-{D}px)}}'
        f'80%{{transform:translateX(0);opacity:1}}81%{{opacity:.5}}81.5%,100%{{transform:translateX(0);opacity:0}}}}'
        f'.{n_fe}{{animation:{n_fe} {T}s steps({D}) infinite}}'
        f'@keyframes {n_fl}{{0%,7%{{opacity:0}}8%{{opacity:1}}10%,79.5%{{opacity:0}}81%{{opacity:1}}83%,100%{{opacity:0}}}}'
        f'.{n_fl}{{animation:{n_fl} {T}s steps(1,end) infinite}}'
        f'@keyframes {n_po}{{0%,4%{{transform:scale(.05);opacity:0}}4.1%{{transform:scale(.05);opacity:1}}7%,84%{{transform:scale(1);opacity:1}}'
        f'87%{{transform:scale(.05);opacity:1}}87.1%,100%{{transform:scale(.05);opacity:0}}}}'
        f'.{n_po}{{transform-box:fill-box;transform-origin:50% 50%;animation:{n_po} {T}s steps(5) infinite}}')
    fl = C()
    for y in range(PY - RY, PY + RY + 1):
        for x in range(PX - RX, PX + RX + 1):
            e = ((x - PX) / RX) ** 2 + ((y - PY) / RY) ** 2
            if e <= 1.0 and (e > .55 or (1 - e) > BAYER[y % 4, x % 4] + .3):
                fl.px(x, y, '#e8fbff' if e > .55 else '#7fd4ff')
    pf = []
    for f in range(6):
        sp = C()
        for y in range(PY - RY - 1, PY + RY + 2):
            for x in range(PX - RX - 1, PX + RX + 2):
                e = ((x - PX) / RX) ** 2 + ((y - PY) / RY) ** 2
                ang = (math.atan2(y - PY, x - PX) + f * math.pi / 3) % (2 * math.pi)
                if .62 <= e <= 1.0:
                    sp.px(x, y, ['#9fe6ff', '#4fb6e8', '#2a6fb0', '#4fb6e8'][int(ang / (math.pi / 2)) % 4])
                elif e < .62:
                    v = (ang * 3 + e * 6) % 1
                    sp.px(x, y, '#0d1f3a' if v > .25 else '#173a66')
        pf.append(sp)
    an.css.append('@keyframes pfr{0%{opacity:1}16.667%{opacity:0}100%{opacity:0}}')
    portal = glow(an, PX, PY, 30, '#12304f', period=2.6)
    for k, sp in enumerate(pf):
        portal += f'<g style="animation:pfr .9s steps(1,end) infinite;animation-delay:-{k * .15:.2f}s">{sp.paths()}</g>'
    portal += f'<g class="{n_fl}">{fl.paths()}</g>'
    body += f'<g class="{n_po}">{portal}</g>'
    body += f'<g transform="translate(366 {ground - 24})"><g class="{n_fe}">{an.frames(FERRIS, 0, 0, .18)}</g></g>'
    # fire, knight, embers
    fw, fh, ne, gr = {0: (0, 0, 0, 22), 1: (9, 12, 6, 32), 2: (15, 20, 14, 48), 3: (21, 30, 26, 64)}[tier]
    body += glow(an, fx, ground - 4, gr, '#3a2214' if tier else '#2a1210')
    if tier == 0:
        coals = C()
        for (dx, dy) in ((-3, -2), (-1, -3), (0, -2), (2, -3), (3, -2), (1, -2)):
            coals.px(fx + dx, ground + dy, '#b8321c')
        nn = an.uid('co')
        an.css.append(f'@keyframes {nn}{{0%,100%{{opacity:.4}}50%{{opacity:1}}}}.{nn}{{animation:{nn} 2.4s steps(3) infinite}}')
        body += f'<g class="{nn}">{coals.paths()}</g>'
        body += embers(an, fx, ground - 4, 8, 40, 31, colors=('#4a4652', '#3a3640'))
    else:
        body += an.frames(flames(4, fw, fh, 5), fx - fw // 2, ground - fh - 1, .14)
        body += embers(an, fx, ground - fh + 2, ne, 40 + fh, 22)
    if hero == 'warrior':
        body += warrior(an, 152, ground)
    elif hero == 'wanderer':
        body += wanderer(an, 154, ground)
    else:
        body += knight(an, 156, ground)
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
        t1, x0, w = hud_text(num, x_left=bx + 12, baseline=124, fill='#e9e4d6')
        bw = int(12 + w + 6)
        box = C()
        box.rect(bx, 114, bw, 13, '#0b0a0e')
        box.rect(bx, 114, bw, 1, '#4a4652'); box.rect(bx, 126, bw, 1, '#26242c')
        box.rect(bx, 114, 1, 13, '#4a4652'); box.rect(bx + bw - 1, 114, 1, 13, '#26242c')
        wisp = Sprite(['..w..', '.wbw.', '.bwb.', 'bwwwb', '.bbb.'], {'w': '#f4f6ff', 'b': '#8fb4ff'})
        box.stamp(wisp, bx + 4, 117)
        hud += f'<g opacity=".92">{box.paths()}</g>' + t1
        # "+N" for this week's contributions, rising now and then
        t2, _, _ = hud_text(f"+{st['week']}", x_left=bx + 12, baseline=111, fill='#b9d0ff')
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
            t1, _, _ = hud_text(text, x_right=404, baseline=124, fill='#c98a4a')
        else:
            t1, _, _ = hud_text(text, x_left=16, baseline=124, fill='#c98a4a')
        hud += t1
    return pix.wrap(defs + f'<g mask="url(#edge)">{body}</g>' + hud, an.style(), 'Thanks for stopping by, traveler')


if __name__ == '__main__':
    import argparse, json
    ap = argparse.ArgumentParser(description='Render the pixel-art README footer')
    ap.add_argument('--variant', default='base', help='base, or any of souls,fire,runes joined by commas')
    ap.add_argument('--stats', help='JSON file with total, week, days30')
    ap.add_argument('--hero', default='knight', choices=['knight', 'warrior', 'wanderer'])
    ap.add_argument('-o', '--out', default='footer.svg')
    a = ap.parse_args()
    stats = json.load(open(a.stats)) if a.stats else None
    s = scene_d(a.variant, stats, a.hero)
    open(a.out, 'w').write(s)
    print(len(s))
