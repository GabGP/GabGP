"""Gothic castle: needle spires, flying buttresses, lancet windows and a stone viaduct."""
import numpy as np
from pix import Canvas, GW, BAYER, rgb

# distant things are paler and flatter than near ones: nothing here is as dark as the foreground
FAR, MID, NEAR = '#1b1e2c', '#151823', '#0f111a'
RIB = '#151823'
MIST = '#1e2130'


def needle(c, cx, base, top, hw, col, crockets=True):
    """Steep, slightly concave spire with stone hooks along its edges and a cross on top."""
    for y in range(top, base + 1):
        k = int(round(hw * ((y - top) / max(1, base - top)) ** 1.25))
        c.rect(cx - k, y, 2 * k + 1, 1, col)
        if crockets and k and (base - y) % 4 == 2:
            c.px(cx - k - 1, y, col); c.px(cx + k + 1, y, col)
    c.rect(cx, top - 3, 1, 3, col)
    if hw >= 4:
        c.rect(cx - 1, top - 2, 3, 1, col)


def tower(c, cx, base, top, hw, spire, col, tiers=2):
    """Tower that narrows at each tier, with pinnacles standing on every ledge."""
    step = (base - top) / tiers
    for k in range(tiers):
        w = hw + (tiers - 1 - k)
        y1, y0 = int(base - k * step), int(base - (k + 1) * step)
        c.rect(cx - w, y0, 2 * w + 1, y1 - y0 + 1, col)
        c.rect(cx - w - 1, y0, 2 * w + 3, 1, col)
        ph = 5 + hw // 2 + (3 if k == tiers - 1 else 0)
        for s in (-1, 1):
            needle(c, cx + s * w, y0, y0 - ph, 1, col, False)
    needle(c, cx, top, top - spire, hw - 1, col)


def nave(c, x0, x1, base, eave, ridge, col):
    """Long hall with a steep roof, a spiked ridge and a pinnacle on each bay."""
    c.rect(x0, eave, x1 - x0, base - eave, col)
    c.poly_fill([(x0 - 1, eave), (x0 + 3, ridge), (x1 - 3, ridge), (x1 + 1, eave)], col)
    for x in range(x0 + 4, x1 - 3, 3):
        c.px(x, ridge - 1, col)
    for x in range(x0 + 3, x1 - 1, 7):
        needle(c, x, eave, eave - 6, 1, col, False)


def buttress(c, pier, pier_top, wall, wall_y, base, col):
    """Outer pier with a pinnacle, tied to the wall by two thin flying arches."""
    c.rect(pier - 1, pier_top, 3, base - pier_top, col)
    needle(c, pier, pier_top, pier_top - 7, 1, col, False)
    s = 1 if wall > pier else -1
    n = abs(wall - pier)
    for drop in (0, 9):
        for i in range(n + 1):
            t = i / n
            y = wall_y + drop + (pier_top + 2 - wall_y) * (1 - t) ** 1.7
            c.rect(pier + s * i, int(round(y)), 1, 2, col)


def viaduct(c, x0, x1, deck, base, col, bay=11):
    """Bridge on tall pointed arches."""
    c.rect(x0, deck, x1 - x0, 3, col)
    for x in range(x0, x1, 3):
        c.px(x, deck - 1, col)
    for x in range(x0, x1):
        d = abs((x - x0) % bay - bay / 2) / (bay / 2)  # 0 mid-arch, 1 at a pier
        c.rect(x, deck, 1, base - deck if d > .72 else int(3 + 6 * d ** 1.6), col)


def castle(cv, wl, mx, my):
    """Draw the castle on `cv` with its foot at the waterline `wl`, lit by a moon at (mx, my).

    Returns (solid mask, lit window pixels, banner pole top).
    """
    far, mid, near = Canvas(GW, cv.h), Canvas(GW, cv.h), Canvas(GW, cv.h)
    for cx, top, hw, sp in ((256, 80, 2, 14), (268, 72, 3, 18), (294, 82, 2, 13), (341, 60, 3, 20),
                            (353, 68, 3, 20), (384, 74, 3, 17), (398, 84, 2, 13)):
        tower(far, cx, wl, top, hw, sp, FAR)

    tower(mid, 274, wl, 80, 3, 19, MID)
    tower(mid, 348, wl, 72, 4, 24, MID)
    nave(mid, 286, 322, wl, 86, 77, MID)
    nave(mid, 334, 366, wl, 84, 73, MID)
    needle(mid, 304, 78, 50, 2, MID)  # thin spire that cuts the moon

    tower(near, 326, wl, 58, 6, 29, NEAR, 3)
    tower(near, 284, wl, 71, 4, 23, NEAR)
    tower(near, 368, wl, 69, 5, 26, NEAR)
    tower(near, 249, wl, 91, 3, 14, NEAR)
    buttress(near, 306, 90, 318, 77, wl, NEAR)
    buttress(near, 297, 94, 306, 88, wl, NEAR)
    buttress(near, 346, 90, 334, 77, wl, NEAR)
    buttress(near, 268, 93, 278, 83, wl, NEAR)
    buttress(near, 259, 98, 267, 91, wl, NEAR)
    buttress(near, 384, 91, 375, 81, wl, NEAR)
    buttress(near, 394, 97, 385, 90, wl, NEAR)
    # curtain wall in uneven sections, with buttresses that step out of it
    for x0, x1, y in ((262, 290, 105), (290, 318, 102), (318, 335, 98), (335, 358, 104), (358, 379, 101), (379, 393, 106)):
        near.rect(x0, y, x1 - x0, wl - y, NEAR)
        for x in range(x0 + 1, x1 - 1, 4):
            near.rect(x, y - 1, 2, 1, NEAR)
    for x, y in ((262, 101), (290, 97), (358, 97), (379, 100), (392, 103)):
        near.rect(x - 1, y, 4, wl - y, NEAR)
        needle(near, x, y, y - 5, 1, NEAR, False)
    viaduct(near, 212, 247, 101, wl, NEAR)
    viaduct(near, 392, GW, 101, wl, NEAR)
    # the rock it stands on
    for x in range(240, 400):
        k = min(x - 240, 400 - x)
        near.rect(x, wl - min(3, k // 5) - (x * 7 % 5 == 0) + (x * 11 % 7 > 4), 1, 6, NEAR)

    solid = np.zeros((cv.h, GW), bool)
    for layer, rim in ((far, '#262a3b'), (mid, '#2b2f42'), (near, '#363b52')):
        on = layer.a[..., 3] > 0
        for y, x in zip(*np.nonzero(on)):
            c = tuple(int(v) for v in layer.a[y, x, :3])
            cv.a[y, x] = (*c, 255)
            s = 1 if x < mx else -1
            # edges that face the moon catch its light, breaking up with distance
            far_off = np.hypot(x - mx, y - my) / 92
            if 0 <= x + s < GW and not on[y, x + s] and y < wl - 10 and np.hypot(x - mx, y - my) > 15 and 1.25 - far_off > BAYER[y % 4, x % 4]:
                cv.a[y, x, :3] = rgb(rim)
        solid |= on
    # ribs on the big towers
    for cx, w, y0 in ((326, 6, 60), (284, 4, 73), (368, 5, 71)):
        for x in (cx - w // 2 - 1, cx + w // 2 + 1):
            cv.rect(x, y0 + 2, 1, 98 - y0, RIB)

    # blind arcade along the lower wall
    for x0, x1 in ((267, 288), (295, 317), (337, 356), (363, 378), (383, 390)):
        for x in range(x0, x1 - 2, 6):
            cv.rect(x, wl - 6, 3, 4, '#1a1d2a'); cv.px(x + 1, wl - 7, '#1a1d2a')
            cv.rect(x + 2, wl - 6, 1, 4, '#1f2231')

    glass = []
    for x, y, h in ((326, 63, 6), (323, 84, 5), (329, 84, 5), (284, 77, 5), (368, 75, 5), (249, 96, 4),
                    (291, 91, 4), (301, 91, 4), (312, 91, 4), (340, 90, 4), (353, 90, 4), (360, 90, 4)):
        glass += [(x, y + i) for i in range(h)]
    # rose window
    glass += [(326 + dx, 76 + dy) for dx in range(-3, 4) for dy in range(-3, 4)
              if 0 < dx * dx + dy * dy <= 8 and dx and dy]
    # mist rising off the lake swallows the foot of the walls
    for y in range(wl - 26, wl):
        for x in range(205, GW):
            if ((y - wl + 26) / 26) ** 1.4 * .8 * min(1, (x - 205) / 60) > BAYER[y % 4, x % 4] and (x, y) not in glass:
                cv.px(x, y, MIST)
    return solid, glass, (368, 40)
