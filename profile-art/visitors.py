"""The two visitors who come through the portal in turns: Ferris the crab and the Go gopher.

Both are original pixel drawings. Ferris follows Karen Rustad Tölva's design (public domain, rustacean.net);
the gopher is based on the Go gopher designed by Renée French (CC BY 4.0)."""
import math
from pix import Canvas, rgb

INK = '#16303f'
FUR = ['#34799a', '#4d9dbd', '#6cb9d6']
TAN, TAN2 = '#d6bd94', '#9c805d'
EYE = ['..www..', '.wwwww.', 'swwwwww', 'swwwwww', 'sswwwww', '.sswww.', '..sss..']


def _gopher(step=0, bob=0, lean=0, blink=False, warm=False):
    """One pose, facing left. `step` lifts a foot, `lean` tips him sideways over his feet, `warm` reaches for the fire."""
    W, H = 30, 29
    c = Canvas(W, H)
    top = 3 - bob
    # little feet peeking out from under the belly, toes turned outwards; walking shuffles them
    for x, toe, s in ((7, -1, step), (19, 1, -step)):
        x, y = x - s, H - 4 - (s > 0)
        c.rect(x, y, 4, 3, TAN); c.px(x + (3 if toe < 0 else 0), y + 2, TAN2)
        c.rect(x + toe, y + 1, 4, 1, TAN); c.rect(x + (toe > 0), y + 2, 3, 1, TAN2)
    c.rect(24 + lean, top + 18, 3, 2, FUR[1]); c.px(27 + lean, top + 17, FUR[1])  # stubby tail

    half = [6, 7.5, 8, 8.5] + [9] * 9 + [9.5] * 5 + [9, 9, 8, 7, 5]
    for y, hw in enumerate(half):  # plump barrel, lit from the upper left
        for x in range(int(round(15 - hw)), int(round(15 + hw))):
            u, v = (x - 13) / 9, (y - 9) / 14
            col = FUR[2 if u * u + v * v < .55 else 1 if u < .72 and y < 20 else 0]
            c.px(x + lean, top + y, col)
    for x in (6, 20):  # round ears
        for y, (a, b) in enumerate(((1, 2), (0, 4), (0, 4))):
            c.rect(x + a + lean, top - 2 + y, b, 1, FUR[1])
        c.px(x + 1 + (x < 15) + lean, top - 1, INK)
    # big eyes set wide apart; the near one pokes past the outline
    for x in (4, 14):
        for y, row in enumerate(EYE):
            for k, ch in enumerate(row):
                if ch != '.':
                    c.px(x + k + lean, top + 2 + y, '#e8e8e2' if ch == 'w' else '#b9c4ca')
        if blink:
            c.rect(x + 1 + lean, top + 5, 4, 1, INK)
        else:
            c.rect(x + 1 + lean, top + 4, 2, 3, INK); c.px(x + 2 + lean, top + 4, '#ffffff')
    # snout: nose, two soft lobes, two teeth
    c.rect(10 + lean, top + 8, 5, 2, TAN); c.rect(11 + lean, top + 9, 3, 1, TAN2)
    c.rect(11 + lean, top + 7, 3, 1, INK)
    c.rect(11 + lean, top + 10, 3, 2, '#e8e8e2'); c.rect(12 + lean, top + 10, 1, 2, '#b9c4ca')
    if warm:  # stubby paws, both towards the fire
        for x, y in ((3 + lean, 13), (4 + lean, 16)):
            c.rect(x, top + y, 4, 2, TAN); c.rect(x + 1, top + y + 1, 3, 1, TAN2); c.rect(x + 4, top + y, 1, 2, FUR[0])
    else:
        for x, s in ((5 + lean, step), (17 + lean, -step)):
            c.rect(x - 1, top + 12, 4, 1, FUR[0])
            c.rect(x - (s > 0), top + 13, 2, 2, TAN); c.rect(x, top + 15, 2, 1, TAN2)
    return _outlined(c)


def _outlined(c, ink=INK):
    out, on = Canvas(c.w, c.h), c.a[..., 3] > 0
    for y in range(c.h):
        for x in range(c.w):
            if not on[y, x] and any(0 <= x + a < c.w and 0 <= y + b < c.h and on[y + b, x + a] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                out.px(x, y, ink)
    out.a[on] = c.a[on]
    return out


def mirrored(c):
    out = Canvas(c.w, c.h)
    out.a = c.a[:, ::-1].copy()
    return out


def gopher():
    """Frames for walking left, warming up by the fire, and walking right."""
    walk = [_gopher(1, 0, -1), _gopher(0, 1), _gopher(-1, 0, 1), _gopher(0, 1)]
    sway = (0, -1, 0, 1)
    rest = [_gopher(warm=True, lean=sway[k % 4], bob=k % 2, blink=k in (6, 7)) for k in range(12)]
    return walk, rest, [mirrored(c) for c in walk]


SHELL = ['#9c330d', '#d24a13', '#ea6a2b']
DARK, EYES, SHINE = '#2c120b', '#140d0d', '#f4f1e8'
CLAW = ['.b...b', 'bb..bb', 'bb..bb', 'bbbbbb', '.bbbb.', '..bbb.']
SNIP = ['..b.b.', '.bb.bb', '.bb.bb', '.bbbbb', '.bbbb.', '..bbb.']


def _ferris(step=0, bob=0, claws=(0, 0), snip=False, blink=False):
    """One pose, from the front: a spiky half-dome of a shell with the eyes set into it."""
    W, H, cx, cy = 36, 22, 17.5, 13 - bob
    c = Canvas(W, H)
    for side in (0, 1):
        def m(x, w=1):
            return x if not side else W - x - w
        # short legs that only patter up and down, in opposite pairs; they never swing or cross
        for x, col, up in ((10, SHELL[0], step == (-1, 1)[side]), (6, SHELL[1], step == (1, -1)[side])):
            for k in range(16 - bob, H - 1 - up):
                left = H - 2 - up - k  # pixels to go until the tip
                c.rect(m(x - (left < 3), 2 if left else 1), k, 2 if left else 1, 1, col)
        # raised claw on a short arm
        y0 = 2 - bob - claws[side]
        for k in range(5, 13 - y0 - bob):
            c.rect(m(5 + k // 5, 2), y0 + k, 2, 1, SHELL[1])
        for y, row in enumerate(SNIP if snip else CLAW):
            for x, ch in enumerate(row):
                if ch == 'b':
                    c.px(m(x + 1), y0 + y, SHELL[2 if y < 2 else 1])
    for y in range(H):
        for x in range(W):
            u, v = (x - cx) / 11.5, (y - cy) / (10 if y < cy else 4)
            edge = 1.0
            if y < cy:  # a row of short, pointed spikes along the shell
                k = math.atan2(-v, u) / math.pi * 9 % 1
                edge = .86 + .28 * (1 - abs(2 * k - 1))
            if math.hypot(u, v) <= edge:
                glow = (u + .1) ** 2 / .42 + (v + .66) ** 2 / .13 < 1  # rounded highlight on top
                c.px(x, y, SHELL[0 if y > cy + 2 else 2 if glow else 1])
    for y in range(int(cy) - 6, int(cy) + 3):  # close pinholes where the arms meet the shell
        for x in range(1, W - 1):
            if not c.a[y, x, 3] and c.a[y, x - 1, 3] and c.a[y, x + 1, 3] and c.a[y + 1, x, 3]:
                c.px(x, y, SHELL[1])
    for x in (12, 20):  # big glossy eyes
        if blink:
            c.rect(x, 11 - bob, 4, 1, EYES)
            continue
        c.rect(x, 9 - bob, 4, 4, EYES); c.rect(x + 1, 8 - bob, 2, 6, EYES)
        c.rect(x + 1, 9 - bob, 1, 2, SHINE); c.px(x + 2, 9 - bob, SHINE)
    c.rect(16, 14 - bob, 4, 1, EYES); c.rect(17, 15 - bob, 2, 1, EYES)
    return _outlined(c, DARK)


def ferris():
    """Frames for scuttling, and for enjoying the fire with a wave and a snip of the claws."""
    walk = [_ferris(1, 0, (1, 0)), _ferris(0, 1), _ferris(-1, 0, (0, 1)), _ferris(0, 1)]
    rest = [_ferris(claws=((0, 0), (1, 0), (0, 0), (0, 1))[k % 4], snip=k in (3, 5, 11), blink=k == 8) for k in range(12)]
    return walk, rest


def lit_from(c, side, edge, near):
    """Coloured light from one side (-1 left, 1 right): a bright edge with a softer pixel behind it."""
    keep = {rgb(v) for v in (INK, DARK, EYES, SHINE, '#e8e8e2', '#b9c4ca', '#ffffff')}
    out = Canvas(c.w, c.h)
    skin = [[c.a[y, x, 3] > 0 and tuple(int(v) for v in c.a[y, x, :3]) not in keep for x in range(c.w)] for y in range(c.h)]
    solid = c.a[..., 3] > 0
    for y in range(c.h):
        for x in range(c.w):
            if not skin[y][x]:
                continue
            # how many skin pixels lie between this one and the open air on the lit side
            k, xx = 0, x + side
            while 0 <= xx < c.w and skin[y][xx]:
                k, xx = k + 1, xx + side
            open_air = not any(solid[y, q] for q in ((range(0, xx - 1)) if side < 0 else range(xx + 2, c.w)))
            if open_air and k < 3:
                w = (.8, .45, .2)[k]
                col, n = c.a[y, x, :3], rgb(edge if k == 0 else near)
                out.px(x, y, '#%02x%02x%02x' % tuple(int(int(o) * (1 - w) + m * w) for o, m in zip(col, n)))
    return out
