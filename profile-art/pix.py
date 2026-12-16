"""Tiny pixel-art SVG toolkit: grid canvas, sprites, CSS frame animation, pixel fonts."""
import numpy as np
from PIL import Image, ImageSequence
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

    def paths(self, extra=''):
        out = {}
        for y in range(self.h):
            row = self.a[y]
            x = 0
            while x < self.w:
                if row[x, 3] == 0:
                    x += 1
                    continue
                c = tuple(row[x, :3])
                x2 = x + 1
                while x2 < self.w and row[x2, 3] and tuple(row[x2, :3]) == c:
                    x2 += 1
                out.setdefault(c, []).append(f'M{x} {y}h{x2 - x}v1h-{x2 - x}z')
                x = x2
        return ''.join(f'<path fill="{hx(c)}" d="{"".join(d)}"{extra}/>' for c, d in out.items())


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
            out.append(f'<g style="animation:{kf} {T:.3f}s steps(1,end) infinite;animation-delay:-{k * frame_time:.3f}s">{sp.svg()}</g>')
        out.append('</g>')
        return ''.join(out)

    def style(self):
        return '<style>' + ''.join(self.css) + '</style>'


def ferris_frames(path):
    im = Image.open(path)
    pal = {}
    frames = []
    letters = iter('ABCDEFGHIJKLMNOP')
    for f in ImageSequence.Iterator(im):
        a = np.array(f.convert('RGBA'))[::2, ::2]
        rows = []
        for y in range(a.shape[0]):
            r = ''
            for x in range(a.shape[1]):
                p = tuple(a[y, x])
                if p[3] == 0:
                    r += '.'
                    continue
                key = hx(p)
                ch = next((k for k, v in pal.items() if v == key), None)
                if ch is None:
                    ch = next(letters)
                    pal[ch] = key
                r += ch
            rows.append(r)
        frames.append(rows)
    return [Sprite(r, pal) for r in frames]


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
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{GW * S}" height="{GH * S}" '
            f'viewBox="0 0 {GW} {GH}" shape-rendering="crispEdges">'
            f'<title>{title}</title>{style}{body}</svg>')
