"""Sky, moonlight, soft pools of light and shadow, and rippling water."""
import math
import random
import numpy as np
from pix import Canvas, GW, BAYER, rgb


def _bayer(h, w):
    return np.tile(BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]


def night_sky(cv, mx, my, horizon, bottom):
    """One continuous sky: near black overhead, misty blue at the horizon, and a moon glow with no edge."""
    yy, xx = np.mgrid[0:bottom, 0:GW].astype(float)
    top, low, glow = (np.array(rgb(c), float) for c in ('#06060a', '#1a1d2a', '#3a4058'))
    t = np.clip(yy / horizon, 0, 1) ** 1.5
    col = top + (low - top) * t[..., None]
    d2 = (xx - mx) ** 2 + ((yy - my) * 1.15) ** 2
    g = .42 * np.exp(-d2 / 34 ** 2) + .30 * np.exp(-np.sqrt(d2) / 70)
    # long thin clouds catch the light and break up the glow
    rnd = random.Random(8)
    streak = np.zeros((bottom, GW))
    for _ in range(15):
        cx, cy = rnd.uniform(0, GW), rnd.uniform(34, horizon - 8)
        streak += rnd.uniform(.4, 1) * np.exp(-((xx - cx) / rnd.uniform(28, 75)) ** 2
                                              - ((yy - cy - 1.5 * np.sin(xx / 19 + cx)) / rnd.uniform(1.3, 3)) ** 2)
    g = g * (1 + .55 * np.minimum(streak, 1)) + .07 * np.minimum(streak, 1) * t
    col = col + (glow - col) * np.clip(g, 0, .8)[..., None]
    step = 4
    cv.a[:bottom, :, :3] = np.clip(np.floor(col / step + _bayer(bottom, GW)[..., None]) * step, 0, 255)
    cv.a[:bottom, :, 3] = 255


def moon(cv, mx, my, r=14):
    """Full moon with soft seas and a rim that darkens gently instead of a hard crescent."""
    ramp = ['#7f7e7c', '#9a9890', '#b2afa3', '#c6c2b4', '#d6d2c3']
    seas = ((-6, -4, 4.5, .34), (-3, -8, 3, .26), (5, -4, 4, .3), (7, 3, 3.6, .34), (-6, 4, 3, .24), (4, 9, 2.6, .24), (10, -2, 1.8, .2))
    for y in range(my - r, my + r + 1):
        for x in range(mx - r, mx + r + 1):
            d = math.hypot(x - mx, y - my) / (r + .3)
            if d > 1:
                continue
            v = .97 - .34 * d ** 3
            for (sx, sy, sr, k) in seas:
                e = math.hypot(x - mx - sx, y - my - sy) / sr
                v -= k * max(0, min(1, 1.35 - e))
            cv.px(x, y, ramp[max(0, min(4, int(v * 5 + (BAYER[y % 4, x % 4] - .5) * .35)))])


def ridges(cv, base, floor):
    """Distant mountain ranges across the whole width, paler the further away they are."""
    for seed, y0, amp, col in ((3, base - 13, 9, '#181b27'), (9, base - 5, 7, '#12141d')):
        rnd = random.Random(seed)
        ph = [rnd.uniform(0, 6.28) for _ in range(4)]
        for x in range(GW):
            v = sum(math.asin(math.sin(x / s + p)) * k for s, p, k in zip((23, 11.5, 5.3, 2.4), ph, (.42, .24, .12, .05)))
            y = int(round(y0 - amp * v))
            cv.rect(x, y, 1, floor - y, col)


def layers(v, color, alpha, levels=3):
    """Turn a brightness map into a few stacked, dithered, see-through layers."""
    h, w = v.shape
    by = _bayer(h, w)
    out = ''
    for k in range(levels):
        c = Canvas(w, h)
        c.a[v * levels > k + .15 + by * .7] = (*rgb(color), 255)
        out += f'<g opacity="{alpha}">{c.paths()}</g>'
    return out


def pool(h, cx, cy, rx, ry, clip=None, power=1.5):
    """Soft elliptical patch of light (or of shadow) that fades to nothing."""
    yy, xx = np.mgrid[0:h, 0:GW]
    v = np.clip(1 - np.hypot((xx - cx) / rx, (yy - cy) / ry), 0, 1) ** power
    return v if clip is None else v * clip


def ground_shadow(h, G, foot, reach=0, dark=1.0, depth=5):
    """Shadow lying on uneven ground: darkest where the thing touches it, then fading as it
    stretches away from the light. `foot` is (x0, x1); a negative `reach` stretches it left."""
    v = np.zeros((h, GW))
    x0, x1 = foot
    for x in range(GW):
        gap = max(x0 - x, x - x1, 0)
        side = -1 if x < x0 else 1
        s = max(0.0, 1 - gap / 4)  # contact
        if reach and gap and side * reach > 0:
            s = max(s, .8 * max(0.0, 1 - gap / abs(reach)))
        if s <= 0:
            continue
        thick = depth * (.55 + .45 * min(1, gap / 14)) if gap else depth * .7
        for y in range(G[x], min(h, G[x] + int(depth) + 3)):
            v[y, x] = dark * s * math.exp(-((y - G[x]) / thick) ** 2)
    return v


def shimmer(an, versions, period, lo=.25):
    """Cross-fade between versions of the same light, so the shafts drift instead of blinking."""
    out = ''
    for k, svg in enumerate(versions):
        n = an.uid('sh')
        a, b = (1, lo) if k % 2 == 0 else (lo, 1)
        an.css.append(f'@keyframes {n}{{0%,100%{{opacity:{a}}}50%{{opacity:{b}}}}}.{n}{{animation:{n} {period}s steps(8) infinite}}')
        out += f'<g class="{n}">{svg}</g>'
    return out


def water(an, cv, inside, wl, mx, glass=(), period=2.4, frames=4, squash=3.3):
    """Mirror the scene above the waterline in the lake; ripples bend each row by a different amount."""
    h = cv.h
    base = np.array(rgb('#0b0d16'), float)
    rows = [y for y in range(wl, h) if inside[y].any()]
    scene = cv.a[..., :3].astype(float)
    for x, y in glass:
        scene[y, x] = rgb('#a87440')
    out = []
    for f in range(frames):
        ph = f * 2 * math.pi / frames
        rnd = random.Random(40 + f)
        w = Canvas(GW, h)
        for y in rows:
            depth = y - wl
            sy = max(0, wl - 1 - int((depth + .5) * squash))
            for x in np.nonzero(inside[y])[0]:
                bend = (.6 + depth / 9) * math.sin(y * 1.9 + ph + math.sin(x / 11 + ph) * .9)
                sx = min(GW - 1, max(0, int(round(x + bend * 1.6))))
                col = scene[sy, sx] * .5 + base * .55
                w.a[y, x] = (*np.clip(col // 6 * 6, 0, 255).astype(int), 255)
                if y == wl and (x * 7 + f * 3) % 11 < 7:
                    w.px(x, y, '#232637')  # thin bright line where water meets stone
            # broken path of moonlight, wider as it gets closer
            half = 4 + depth * .75
            x = mx - half
            while x < mx + half:
                n = rnd.randint(1, 5)
                if rnd.random() < .5 - .3 * abs(x - mx) / half:
                    for i in range(n):
                        xx = int(x) + i
                        if 0 <= xx < GW and inside[y, xx]:
                            w.px(xx, y, '#666b80' if abs(xx - mx) < half * .45 else '#34384a')
                x += n + rnd.randint(1, 3)
        out.append(w)
    n = an.uid('wt')
    an.css.append(f'@keyframes {n}{{0%{{opacity:1}}{100 / frames:.3f}%{{opacity:0}}100%{{opacity:0}}}}')
    return ''.join(f'<g style="animation:{n} {period}s steps(1,end) infinite;animation-delay:-{k * period / frames:.2f}s">{w.paths()}</g>'
                   for k, w in enumerate(out))
