"""Tiny pixel-art SVG toolkit: grid canvas, sprites, CSS frame animation, pixel fonts."""
import numpy as np
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen

GW, GH, S = 420, 114, 2
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0


def hx(c):
    if isinstance(c, str):
        return c
    return '#%02x%02x%02x' % tuple(c[:3])


def rgb(h):
    h = h.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Canvas:
    def __init__(self, w=GW, h=GH):
        self.w, self.h = w, h
        self.a = np.zeros((h, w, 4), np.uint8)

    def px(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.a[y, x] = (*rgb(c), 255)

    def rect(self, x, y, w, h, c):
        x0, y0 = max(int(x), 0), max(int(y), 0)
        x1, y1 = min(int(x + w), self.w), min(int(y + h), self.h)
        if x1 > x0 and y1 > y0:
            self.a[y0:y1, x0:x1] = (*rgb(c), 255)

    def disc(self, cx, cy, r, c, ring=None):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            for x in range(int(cx - r - 1), int(cx + r + 2)):
                d = ((x - cx) ** 2 + (y - cy) ** 2) ** .5
                if d <= r and (ring is None or d >= r - ring):
                    self.px(x, y, c)

    def poly_fill(self, pts, c):
        """Scanline fill of a polygon (list of (x,y))."""
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            yc = y + .5
            xs = []
            n = len(pts)
            for i in range(n):
                (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    xs.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(round(xs[i])), int(round(xs[i + 1]))):
                    self.px(x, y, c)

    def stamp(self, sprite, x, y):
        for (sx, sy), c in sprite.pixels():
            self.px(x + sx, y + sy, c)

    def tint_dither(self, cx, cy, r, c, strength=1.0, mask=None):
        """Ordered-dither a colour over existing pixels, stronger near (cx,cy)."""
        col = rgb(c)
        for y in range(max(0, int(cy - r)), min(self.h, int(cy + r) + 1)):
            for x in range(max(0, int(cx - r)), min(self.w, int(cx + r) + 1)):
                if self.a[y, x, 3] == 0 or (mask is not None and not mask(x, y)):
                    continue
                d = ((x - cx) ** 2 + ((y - cy) * 1.6) ** 2) ** .5 / r
                v = (1 - d) * strength
                if v > BAYER[y % 4, x % 4]:
                    self.a[y, x, :3] = col

    def svg(self, x=0, y=0):
        return f'<g transform="translate({x} {y})">{self.paths()}</g>'

    def paths(self, extra=''):
        """One path per colour. Common colours go first and run underneath later ones, which
        saves a lot of tiny runs in dithered areas without changing a single visible pixel."""
        on = self.a[..., 3] > 0
        if not on.any():
            return ''
        rgb24 = (self.a[..., 0].astype(int) << 16) | (self.a[..., 1].astype(int) << 8) | self.a[..., 2]
        cols, counts = np.unique(rgb24[on], return_counts=True)
        order = [int(c) for c in cols[np.argsort(-counts, kind='stable')]]
        rank = {c: k for k, c in enumerate(order)}
        out = [[] for _ in order]
        for y in range(self.h):
            row = [rank[int(c)] if o else -1 for c, o in zip(rgb24[y], on[y])]
            start = {}  # colour -> [first x, last x] of the run being built
            for x, k in enumerate(row + [-1]):
                for c in [c for c in start if k < c]:  # an earlier colour (or a gap) ends the run
                    a, b = start.pop(c)
                    out[c].append(f'M{a} {y}h{b - a + 1}v1h-{b - a + 1}z')
                if k >= 0:
                    if k in start:
                        start[k][1] = x
                    else:
                        start[k] = [x, x]
        return ''.join(f'<path fill="#{c:06x}" d="{"".join(d)}"{extra}/>' for c, d in zip(order, out))


class Sprite:
    def __init__(self, rows, pal):
        self.rows = [r for r in rows]
        self.pal = pal
        self.w = max(len(r) for r in rows)
        self.h = len(rows)

    def pixels(self):
        for y, r in enumerate(self.rows):
            for x, ch in enumerate(r):
                if ch in self.pal:
                    yield (x, y), self.pal[ch]

    def svg(self, x=0, y=0):
        cv = Canvas(self.w, self.h)
        cv.stamp(self, 0, 0)
        return f'<g transform="translate({x} {y})">{cv.paths()}</g>'


def flipped(sprite):
    return Sprite([r.ljust(sprite.w, '.')[::-1] for r in sprite.rows], sprite.pal)


class Anim:
    """Collects CSS and builds frame-switching groups."""

    def __init__(self):
        self.css = []
        self.kf = set()
        self.drawn = {}  # drawing -> id, so a frame that comes back is stored only once
        self.n = 0

    def uid(self, p='a'):
        self.n += 1
        return f'{p}{self.n}'

    def frames(self, sprites, x, y, frame_time, cls_extra=''):
        n = len(sprites)
        T = n * frame_time
        kf = f'fr{n}'
        if kf not in self.kf:
            self.kf.add(kf)
            self.css.append(f'@keyframes {kf}{{0%{{opacity:1}}{100 / n:.4f}%{{opacity:0}}100%{{opacity:0}}}}')
        name = self.uid('s')
        out = [f'<g transform="translate({x} {y})" class="{cls_extra}">']
        for k, sp in enumerate(sprites):
            art = sp.svg()
            if art in self.drawn:
                art = f'<use href="#{self.drawn[art]}"/>'
            else:
                ref = self.drawn[art] = self.uid('d')
                art = f'<g id="{ref}">{art}</g>'
            out.append(f'<g style="animation:{kf} {T:.3f}s steps(1,end) infinite;animation-delay:-{k * frame_time:.3f}s">{art}</g>')
        out.append('</g>')
        return ''.join(out)

    def style(self):
        return '<style>' + ''.join(self.css) + '</style>'


def text_svg(text, font_file, unit, baseline, fill, shadow=None, cx=GW / 2, letter=0):
    f = TTFont(font_file)
    gs = f.getGlyphSet()
    cmap = f.getBestCmap()
    names = [cmap[ord(c)] for c in text]
    width_u = sum(gs[n].width for n in names) + letter * unit * (len(names) - 1)
    width = width_u / unit
    x0 = int(round(cx - width / 2))
    pen = SVGPathPen(gs)
    from fontTools.pens.transformPen import TransformPen
    xu = 0
    for n in names:
        gs[n].draw(TransformPen(pen, (1, 0, 0, 1, xu, 0)))
        xu += gs[n].width + letter * unit
    d = pen.getCommands()
    tr = f'translate({x0} {baseline}) scale({1 / unit:.6f} {-1 / unit:.6f})'
    out = ''
    if shadow:
        out += f'<path d="{d}" fill="{shadow}" transform="translate(1 1) {tr}"/>'
    out += f'<path d="{d}" fill="{fill}" transform="{tr}"/>'
    return out, x0, width


def wrap(body, style, title):
    # visitors who ask for less motion get a still picture: every animation stops on its first frame
    style = style.replace('</style>', '@media (prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}</style>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{GW * S}" height="{GH * S}" '
            f'viewBox="0 0 {GW} {GH}" shape-rendering="crispEdges">'
            f'<title>{title}</title>{style}{body}</svg>')
