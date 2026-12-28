"""The things in the foreground: the knight, the bonfire and the dead tree."""
import math
import random
import numpy as np
from pix import Canvas, Sprite, BAYER


def finish(layer, keep=()):
    """Fire-side rim light on right edges (skipping colours in `keep`) and a dark outline."""
    on = layer.a[..., 3] > 0
    out = Canvas(layer.w, layer.h)
    for y in range(layer.h):
        for x in range(layer.w):
            if on[y, x]:
                c = '#%02x%02x%02x' % tuple(int(v) for v in layer.a[y, x, :3])
                edge = x + 1 >= layer.w or not on[y, x + 1]
                out.px(x, y, '#c86a2c' if edge and c not in keep else c)
            elif any(0 <= x + dx < layer.w and 0 <= y + dy < layer.h and on[y + dy, x + dx]
                     for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.px(x, y, '#0b0a0f')
    return out


def strip(c, x0, y0, x1, y1, w, col):
    """Slanted bar, `w` pixels tall, between two points."""
    n = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n + 1):
        c.rect(round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n), 1, w, col)


def knight(an, x, ground):
    """Heavy knight in a great helm and red cape, resting by the fire with his greatsword in front."""
    W, H = 36, 36
    M, L, D = '#3a3d48', '#5d6170', '#25272f'
    RED, FOLD, LIT = '#4a1414', '#2f0c0c', '#641c1a'
    sword = Canvas(W, H)  # blade, guard and grip share one centre line
    sword.rect(29, 14, 1, 21, '#c2c6cf'); sword.rect(30, 14, 1, 21, '#8f949f')
    sword.rect(26, 13, 8, 1, '#7a5a2a'); sword.rect(29, 8, 2, 5, '#3a2414'); sword.rect(29, 7, 2, 1, '#b0883e')

    b = Canvas(W, H)
    b.rect(9, 30, 9, 5, '#201e23'); b.rect(9, 30, 9, 1, '#312e34')  # the stone he sits on
    # cape, with two folds and a lit edge
    b.poly_fill([(5, 14), (12, 13), (12, 35), (0, 35), (1, 29), (3, 21)], RED)
    strip(b, 6, 18, 3, 34, 1, FOLD); strip(b, 9, 20, 7, 34, 1, FOLD); strip(b, 7, 17, 5, 34, 1, LIT)
    # legs: thigh to knee, shin to boot
    for i in range(12):
        b.rect(10 + i, 27 - i // 4, 1, 4, M)
        b.px(10 + i, 27 - i // 4, L)
    b.rect(20, 24, 4, 4, M); b.rect(20, 24, 4, 1, L)  # knee
    b.rect(20, 28, 3, 5, D); b.rect(20, 28, 1, 5, M)
    b.rect(20, 33, 6, 2, D); b.rect(20, 33, 6, 1, M)
    # torso and belt
    b.rect(8, 15, 10, 12, M); b.rect(9, 16, 2, 8, L); b.rect(8, 24, 10, 2, '#4a3420'); b.rect(14, 24, 2, 2, '#8a6a34')
    # shoulder, and the arm resting on the knee
    strip(b, 14, 17, 20, 22, 3, D); strip(b, 14, 17, 20, 22, 2, L); b.rect(20, 21, 3, 3, D); b.rect(20, 21, 3, 1, M)
    b.rect(10, 15, 6, 5, M); b.rect(10, 15, 6, 1, L); b.rect(10, 20, 6, 1, D)
    b = finish(b, (RED, FOLD, LIT, '#201e23', '#312e34'))

    h = Canvas(W, H)
    h.rect(9, 5, 9, 10, M); h.rect(10, 4, 7, 1, L); h.rect(10, 6, 2, 8, L)
    h.rect(12, 8, 6, 1, L); h.rect(12, 9, 6, 1, '#0b0a0f')  # brow and eye slit
    for (xx, yy) in ((14, 11), (16, 11), (15, 13)):
        h.px(xx, yy, '#0b0a0f')
    h.rect(11, 3, 5, 1, '#7a1e1e'); h.rect(9, 2, 5, 1, '#7a1e1e'); h.rect(8, 3, 3, 2, '#7a1e1e'); h.px(7, 5, '#7a1e1e')
    h = finish(h, ('#7a1e1e',))
    n = an.uid('dz')
    an.css.append(f'@keyframes {n}{{0%,55%{{transform:translateY(0)}}62%,88%{{transform:translateY(1px)}}100%{{transform:translateY(0)}}}}'
                  f'.{n}{{animation:{n} 6s steps(1,end) infinite}}')
    return (f'<g transform="translate({x} {ground - 34})">{sword.paths()}{b.paths()}'
            f'<g class="{n}">{h.paths()}</g></g>')


def planted_sword(c, x, base, blade, cloth=False, light='#c79a72'):
    """Old sword standing straight in the earth. `light` tints the edge facing the nearest light."""
    top = base - blade
    c.rect(x, top, 1, blade + 1, '#4b4f5b'); c.rect(x + 1, top, 1, blade + 1, light)
    c.rect(x - 2, top - 1, 6, 1, '#8a6a3a')
    c.rect(x, top - 4, 2, 3, '#3a281c'); c.rect(x, top - 5, 2, 1, '#8a6a3a')
    if cloth:
        c.rect(x - 1, top, 4, 1, '#5c181a'); c.rect(x - 1, top + 1, 1, 4, '#5c181a'); c.px(x - 2, top + 4, '#5c181a')


def lantern(standing=False):
    """Iron lantern with glass panes; returns the frame and three candle flames."""
    if standing:
        rows = ['..kk..', '.k..k.', '.kmmk.', 'kmmmmk', 'kaaaak', 'kaaaak', 'kaaaak', 'kmmmmk']
        cx, cy = 2, 6
    else:
        rows = ['....k....', '...k.k...', '...kkk...', '..kmmmk..', '.kmmmmmk.', 'kkkkkkkkk', '.kaakaak.', '.kaakaak.', '.kaakaak.',
                '.kaakaak.', '.kaakaak.', 'kkkkkkkkk', '..kmmmk..', '....k....']
        cx, cy = 3, 10
    frame = Sprite(rows, {'k': '#15161c', 'm': '#33353f', 'a': '#8a4e1c'})
    flames = []
    for tall, dx in ((3, 0), (2, 1), (3, 1), (2, 0)):
        c = [['.'] * frame.w for _ in range(frame.h)]
        for dy in range(tall):
            for i in range(2 if standing else 3):
                c[cy - dy][cx + i] = 'o'
        for dy in range(tall - 1):
            c[cy - dy][cx + (dx if standing else 1)] = 'w'
        c[cy - tall][cx + dx] = 'y'
        flames.append(Sprite([''.join(q) for q in c], {'o': '#e8932f', 'y': '#ffc55a', 'w': '#fff0bd'}))
    return frame, flames


DRAGON = ['..h..h..............................',
          '..kkkk..............................',
          'kkekkkk.............................',
          'kkkk.kkk............................',
          '......kkk....kkkkkk.................',
          '.......kkkkkkkkkkkkkkk..............',
          '........kkkkkkkkkkkkkkkkk........k..',
          '..........kkkkkkkkk..kkkkkkk....kkk.',
          '............kk..kk.......kkkkkkkkk..',
          '...........k...k............kkkk....']


def dragon(n=8):
    """Far-off dragon flying left, beating two webbed wings; the wing tips trail behind the wrists."""
    body, far = '#07070b', '#171a27'
    out = []
    for f in range(n):
        t = 2 * math.pi * f / n
        c = Canvas(38, 40)
        y0 = 17 - round(1.2 * math.sin(t - .6))

        def wing(ox, scale, web, bone):
            def at(span, chord):
                lift = .25 + .8 * math.sin(t - .055 * span)  # outer parts lag, so the wing curls
                return ox + chord + span * .12, y0 + 5 - span * scale * lift
            # shoulder, wrist, then three finger tips with the web cut deep between them
            edge = [at(0, 0), at(8, -1), at(19, 6), at(10.5, 5), at(12, 13), at(6, 7), at(4.5, 14), at(1, 8), at(0, 7)]
            c.poly_fill(edge, web)
            for a, b in ((0, 1), (1, 2), (1, 4), (1, 6)):  # arm and finger bones
                (xa, ya), (xb, yb) = edge[a], edge[b]
                for i in range(21):
                    c.px(round(xa + (xb - xa) * i / 20), round(ya + (yb - ya) * i / 20), bone)
        wing(8, .75, far, '#11131d')
        c.stamp(Sprite(DRAGON, {'k': body, 'h': body, 'e': '#b8391a'}), 1, y0)
        wing(13, 1, '#1d2030', body)
        out.append(c)
    return out


def bonfire(n, w, h, seed):
    """Looping flame frames: noise that scrolls upward eats into a teardrop of heat."""
    rnd = random.Random(seed)
    period = 24
    grid = [[rnd.random() for _ in range(8)] for _ in range(period // 3)]

    def noise(x, y):
        gx, gy = (x / 2.6) % 8, (y / 3) % len(grid)
        x0, y0 = int(gx), int(gy)
        fx, fy = gx - x0, gy - y0
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        x1, y1 = (x0 + 1) % 8, (y0 + 1) % len(grid)
        return ((grid[y0][x0] * (1 - fx) + grid[y0][x1] * fx) * (1 - fy)
                + (grid[y1][x0] * (1 - fx) + grid[y1][x1] * fx) * fy)
    pal = {'r': '#b8391a', 'o': '#e8701f', 'y': '#ffbe4a', 'w': '#fff1c4'}
    out = []
    for f in range(n):
        rows = []
        for y in range(h):
            t = (h - 1 - y) / (h - 1)  # 0 at the embers, 1 at the tip
            half = (w / 2) * (.86 + .22 * math.sin(min(1, t * 3 + .2) * math.pi / 2) - 1.02 * t ** .95)
            sway = math.sin(t * 4.2 - f * 2 * math.pi / n) * 1.6 * t
            row = ''
            for x in range(w):
                d = abs(x - (w - 1) / 2 - sway) / max(.6, half)
                heat = (1 - d ** 1.7) * (1.18 - .62 * t) - (noise(x, y + f * period / n) - .32) * (.35 + 1.25 * t)
                row += '.' if heat < .08 else 'r' if heat < .3 else 'o' if heat < .55 else 'y' if heat < .85 else 'w'
            rows.append(row)
        out.append(Sprite(rows, pal))
    return out


def logs(c, x, ground, r):
    """Charred logs and a ring of stones, lit from the middle."""
    for i in range(2 * r):
        c.rect(x - r + i, ground - 1 - i // 5, 1, 2, '#2a1a12' if i % 5 else '#4a2a18')
        c.rect(x + r - i, ground - 1 - i // 5, 1, 2, '#352015' if i % 4 else '#5a321b')
    for k, dx in enumerate((-r - 6, -r - 2, r + 1, r + 5)):
        s = 1 if dx < 0 else -1
        c.rect(x + dx, ground - 1 - k % 2, 4, 3, '#2b292e'); c.rect(x + dx + 1, ground - 2 - k % 2, 2, 1, '#3a363a')
        c.px(x + dx + (3 if s > 0 else 0), ground - 1, '#8a5530')


def dead_tree(c, x, ground, seed=4):
    """Gnarled trunk with roots, tapering branches and a cold edge of moonlight on the right."""
    rnd = random.Random(seed)
    t = Canvas(c.w, c.h)

    def grow(px, py, ang, length, w, depth, curl=0.0):
        n = max(2, int(length))
        for i in range(n):
            f = i / n
            ang += curl / n + rnd.uniform(-.11, .11)
            px += math.cos(ang); py -= math.sin(ang)
            r = max(.5, (w * (1 - f) + w * .55 * f) / 2)
            t.disc(px, py, r, '#07070a') if r > .9 else t.rect(round(px), round(py), 1 if r < .75 else 2, 1, '#07070a')
            if depth and i > n * .35 and rnd.random() < .09:
                grow(px, py, ang + rnd.choice((-1, 1)) * rnd.uniform(.6, 1.2), length * rnd.uniform(.3, .5), w * .4, depth - 1, rnd.uniform(-.6, .6))
        if depth:
            for s in (-1, 1):
                grow(px, py, ang + s * rnd.uniform(.25, .7), length * rnd.uniform(.55, .72), w * .55, depth - 1, s * rnd.uniform(-.5, .7))
    # trunk with a bend, flared at the foot
    for y in range(ground - 44, ground + 1):
        f = (ground - y) / 44
        cx = x + 2.2 * math.sin(f * 3.4) - 1.5 * f
        half = 3.1 - .9 * f + 4.5 * max(0, .16 - f) / .16
        t.rect(round(cx - half), y, round(2 * half), 1, '#07070a')
    for dx, ln in ((-1, 12), (1, 11), (-1, 6), (1, 7)):  # roots
        for i in range(ln):
            t.rect(x + dx * (4 + i), ground - 3 + min(4, i // 2), 1, 2, '#07070a')
    top = ground - 43
    grow(x - 2, top + 3, 2.15, 21, 5, 3, .35)
    grow(x, top + 1, 1.35, 20, 4.4, 3, -.3)
    grow(x + 1, top + 8, .75, 19, 4, 3, .5)
    # the limb that holds the lantern, and the crow's perch
    for i in range(38):
        t.rect(x + i, round(ground - 30 - i * .3 - 1.5 * math.sin(i / 6)), 1, 3 if i < 12 else 2, '#07070a')
    for i in range(20):
        t.rect(x - 3 - i, round(ground - 48 - i * .75 + i * i * .012), 1, 2 if i < 12 else 1, '#07070a')
    on = t.a[..., 3] > 0
    for y, xx in zip(*np.nonzero(on)):
        lit = xx + 1 < c.w and not on[y, xx + 1] and on[y, xx - 1]
        if lit and ground - 46 < y < ground - 6 and xx > x - 6 and BAYER[y % 4, xx % 4] < .7:
            c.px(xx, y, '#4a3018')  # the lantern warms this side
            continue
        c.px(xx, y, '#20232f' if lit and BAYER[y % 4, xx % 4] < .8 else '#14151c' if lit else '#07070a')


def portal(cx, cy, rx, ry, w, h, n=8):
    """Town portal: a torn, burning rim around a dark, murky well.
    Returns looping frames for the rim and for the well (meant to run slower), plus the flash
    for when something steps through."""
    rim = ['#1b4a94', '#2f7fd0', '#7cc8f5', '#e4f8ff']
    murk = ['#050a1c', '#0a1a3c', '#13336a', '#2060a8']
    rims, wells, flash = [], [], Canvas(w, h)
    for f in range(n):
        c, b, t = Canvas(w, h), Canvas(w, h), 2 * math.pi * f / n
        for y in range(h):
            for x in range(w):
                u, v = (x - cx) / rx, (y - cy) / ry
                r, a = math.hypot(u, v), math.atan2(v, u)
                # tongues of flame running around the edge, longer near the top
                lick = max(0, math.sin(5 * a - t)) ** 2 * .6 + max(0, math.sin(8 * a - 2 * t + 1)) ** 3 * .4
                edge = 1 + lick * (.2 - .12 * v)
                if r > edge:
                    continue
                if r > .79:
                    k = (edge - r) / (edge - .79)  # 0 at the tips, 1 at the inside of the rim
                    k -= .3 * (.5 + .5 * math.sin(3 * a - t)) + .16 * (.5 + .5 * math.sin(7 * a + t))  # the white heat travels around, it is never a full ring
                    c.px(x, y, rim[0 if k < .25 else 1 if k < .52 else 2 if k < .76 else 3])
                else:
                    # uneven smoke that churns in place: it curls a little but never spins
                    wu, wv = u + .22 * math.sin(3.1 * v + t), v + .18 * math.sin(4.3 * u - t + 2)
                    m = (math.sin(4.2 * wu + 2.6 * wv + 1.3 * math.sin(t)) + .8 * math.sin(6.1 * wv - 3.4 * wu + 1.7)
                         + .5 * math.sin(9 * wu + 4 + math.cos(t)))
                    q = m * .8 + 2.3 * r + .45  # lighter towards the rim, near black in the middle
                    b.px(x, y, murk[max(0, min(3, int(math.floor(q))))])
                if f == 0 and r <= 1:
                    flash.px(x, y, '#ffffff' if r < .55 else '#c4ecff')
        rims.append(c)
        wells.append(b)
    return rims, wells, flash
