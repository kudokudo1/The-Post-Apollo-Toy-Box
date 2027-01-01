# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Ben Gordon (Benji, @benjix).
# Verbatim renderer excerpt from benjilx/cli-kit, cli_kit.py lines 32–779,
# commit 83e2afdfcef84feacfdcffc7ce8b6fbb4daf3f3a.
# Only the two standard imports needed by this excerpt are retained.
# See LICENSE and PROVENANCE.md for the original grant and source pin.
import math
import time

# Every bar is a function (p, w, f, h) that returns pieces of text: (text, 1) is bright, (text, 0) is dim, (text, 'red') is red.
# p = 0 to 1, w = width in characters, f = a tick that goes up 30 times a second, h = 0 to 1 after it reaches 100%.
BARS = {}
FULL, LEFT, UP, NOISE = '█', ' ▏▎▍▌▋▊▉', '▁▂▃▄▅▆▇█', '#%&$?!/<>*+='


def _add(fn):
    BARS[fn.__name__] = fn
    return fn


def _round(x):
    return math.floor(x + .5)


def _hash(a, b=0):
    s = math.sin(a * 127.1 + b * 311.7) * 43758.5453
    return s - math.floor(s)


@_add
def smooth(p, w, f, h):
    n = _round(p * w * 8)
    full, part = n >> 3, n & 7
    return [(FULL * full + (LEFT[part] if part else ''), 1), ('·' * (w - full - (1 if part else 0)), 0)]


@_add
def fade(p, w, f, h):
    x, s = p * (w + 3), ''
    for i in range(w):
        d = x - i
        if d >= 4 or p >= 1: s += '█'
        elif d >= 3: s += '▓'
        elif d >= 2: s += '▒'
        elif d >= 1: s += '░'
        else: break
    return [(s, 1), ('·' * (w - len(s)), 0)]


@_add
def water(p, w, f, h):
    a, s = 1.7 * min(1, p * 5) * min(1, (1 - p) * 4), ''
    for i in range(w):
        v = p * 7 + 1 + a * math.sin(i * .62 - f * math.pi * 2 / 40) + a * .5 * math.sin(i * .29 + f * math.pi * 2 / 60)
        s += UP[max(0, min(7, _round(v) - 1))]
    return [(s, 1)]


@_add
def bricks(p, w, f, h):
    n = w // 2
    q = p * n
    k = min(n, math.floor(q))
    r, start = q - k, 2 * n - 2
    at = _round(start + (2 * k - start) * min(1, r * 1.25) ** 2)
    return [(('█▌' * k + (' ' * (at - 2 * k) + '█▌' if k < n else ''))[:w].ljust(w), 1)]


@_add
def snake(p, w, f, h):
    x = min(w - 1, math.floor(p * w))
    body = ''.join('~' if (i + f // 9) % 2 else '-' for i in range(x))
    return [(body + '@', 1), (''.join('•' if i % 3 == 2 else ' ' for i in range(x + 1, w)), 0)]


@_add
def train(p, w, f, h):
    x = _round(p * w)
    t = ('[oo]-' if f // 9 % 2 else '[••]-') * (w // 5 + 2) + '[##>'
    return [(t[len(t) - x:], 1), ('─' * (w - x), 0)]


@_add
def domino(p, w, f, h):
    x = math.floor(p * (w + 2))
    down = max(0, x - 2)
    lean = min(w, x) - down
    return [('▁' * down + '/' * lean, 1), ('|' * (w - down - lean), 0)]


@_add
def zip(p, w, f, h):
    x = math.floor(p * w)
    return [('╪' * x + ('◆' if x < w else ''), 1), (':' * (w - x - 1), 0)]


@_add
def mow(p, w, f, h):
    x = math.floor(p * w)
    body = '\\o=o'[max(0, 4 - x):]
    n = x - len(body)
    clip = ("'" if p < 1 and (f >> 2) % 2 else '.') if n > 0 else ''
    return [('.' * max(0, n - 1) + clip + ('....' if p >= 1 else body), 1), ('"' * (w - x), 0)]


@_add
def lights(p, w, f, h):
    n, out = w // 2, []
    on = math.floor(p * n + 1e-9)
    for i in range(n):
        out.append(('─', 0))
        out.append(('○' if h > 0 and (i + (f >> 2)) % 3 == 0 else '●', 1) if i < on else ('○', 0))
    return out + [(' ' * (w % 2), 0)]


@_add
def fuse(p, w, f, h):
    if p >= 1:
        m = '*' if h < .18 else '* *' if h < .34 else '*  ·  *' if h < .5 else '*  · boom ·  *'
        a = (w - len(m)) // 2
        return [(' ' * a + m + ' ' * (w - a - len(m)), 1)]
    x = math.floor(p * (w - 1))
    return [(' ' * x, 1), ('*+x+'[(f >> 1) % 4], 1), ('─' * (w - x - 2), 0), ('●', 1)]


@_add
def almost(p, w, f, h):
    x = _round(p * w)
    s = 'i said i was almost there.'.ljust(w)[:x]
    return [(s + '█', 1), ('·' * (w - x - 1), 0)] if x < w else [(s, 1)]


@_add
def pacman(p, w, f, h):
    if p >= 1:
        return [('-' * (w - 1), 0), ('C', 1)]
    x = min(w - 1, math.floor(p * w))
    return [('-' * x, 0), ('C' if (f >> 2) % 2 else 'c', 1), (''.join('•' if i % 3 == 1 else ' ' for i in range(x + 1, w)), 1)]


@_add
def classic(p, w, f, h):
    x = _round(p * (w - 2))
    return [('[' + '#' * x, 1), ('-' * (w - 2 - x), 0), (']', 1)]


@_add
def pong(p, w, f, h):
    x = math.floor(p * (w - 1))
    room = w - 1 - x
    if room < 1:
        return [('█' * (w - 1) + '|', 1)]
    span = max(1, room - 1)
    q = (f * .55) % (2 * span)
    b = min(room - 1, _round(q if q < span else 2 * span - q))
    return [('█' * x + ' ' * b + 'o' + ' ' * (room - 1 - b) + '|', 1)]


@_add
def decode(p, w, f, h):
    x = math.floor(p * w)
    noise = ''.join(NOISE[math.floor(_hash(i, f >> 1) * 12)] for i in range(x, w))
    return [('worth every second of it..'.ljust(w, '.')[:x], 1), (noise, 0)]


@_add
def fish(p, w, f, h):
    x = _round(p * w)
    body = ('><(((º>' if (f >> 3) % 2 else '>-(((º>')[max(0, 7 - x):]
    sea = ''.join('~' if (i + (f >> 2)) % 6 < 3 else '-' for i in range(w))
    return [(sea[:x - len(body)], 0), (body, 1), (sea[x:], 0)]


@_add
def hearts(p, w, f, h):
    n = math.floor(p * (w // 2) + 1e-6)
    return [('♥ ' * n, 1), ('♡ ' * (w // 2 - n) + ' ' * (w % 2), 0)]


@_add
def barcode(p, w, f, h):
    x = math.floor(p * w)
    at = math.floor((h - .1) / .65 * w) if .1 < h < .75 else -1
    code = '▌▏█▌▎▌▏██▌▏▎█▌▌▏█▎▌██▏▌▎█▌'
    return [('│', 'red') if i == at else (code[i % 26], 1) if i < x else ('·', 0) for i in range(w)]


@_add
def battery(p, w, f, h):
    cells = (w - 2) // 3
    n, out = math.floor(p * cells + 1e-6), [('[', 1)]
    for i in range(cells):
        on = i < n or (i == n and (f >> 3) % 2)
        out.append(('██', 1) if on else ('░░', 0))
        if i < cells - 1:
            out.append((' ', 0))
    return out + [(']▪', 1), (' ' * (w - cells * 3 - 2), 0)]


@_add
def disco(p, w, f, h):
    x, s = _round(p * w), ''
    for i in range(x):
        v = (math.sin(f * math.pi * 2 / 20 + i * 1.9) + math.sin(f * math.pi * 2 / 30 + i * .8) + 2) / 4
        s += UP[min(7, math.floor(v * 8))]
    return [(s, 1), ('▁' * (w - x), 0)]


@_add
def bowling(p, w, f, h):
    lane = w - 5
    if p >= 1:
        if h < .45:
            return [('_' * lane, 0), ('\\/i\\/' if h < .15 else '_\\_/_' if h < .3 else '_____', 1)]
        a = (w - 9) // 2
        return [('_' * a, 0), (' strike! ', 1), ('_' * (w - 9 - a), 0)]
    x = min(lane - 1, math.floor(p * lane))
    return [('_' * x, 0), ('●', 1), ('_' * (lane - x - 1), 0), ('iiiii', 1)]


@_add
def popcorn(p, w, f, h):
    n, rank = math.floor(p * w + 1e-6), {}
    for r, i in enumerate(sorted(range(w), key=lambda i: _hash(i, 4))):
        rank[i] = r
    return [('.', 0) if rank[i] >= n else ('*' if p < 1 and rank[i] == n - 1 else 'O' if _hash(i, 9) > .5 else 'o', 1) for i in range(w)]


@_add
def volume(p, w, f, h):
    x = _round(p * w)
    s = ''.join(UP[min(7, math.floor(i / w * 8))] for i in range(w))
    return [(s[:x], 1), (s[x:], 0)]


# name: (what it says, milliseconds per frame, frames)
# Twelve more that are plain tqdm: each is a string you can hand to tqdm yourself, tqdm(items, ascii=' >=').
# The first character is empty, the last one is full, and the ones between are the steps of the leading edge.
TQDM = {'eighths': ' ▏▎▍▌▋▊▉█', 'arrow': ' >=', 'pies': '○◔◑◕●', 'shade': ' ░▒▓█', 'tiles': '▱▰', 'bubbles': ' .oO@', 'braille': ' ⠁⠃⠇⡇⣇⣧⣷⣿', 'lines': '-=≡', 'stars': '☆★', 'rise': ' ▁▂▃▄▅▆▇█', 'dots': '·•●', 'sticks': '_/|'}


def _tq(chars, p, w):
    """tqdm's own rule for drawing a bar from one of those strings (Bar.__format__ in tqdm/std.py)."""
    ns = len(chars) - 1
    full, part = divmod(int(p * w * ns), ns)
    if full >= w:
        return [(chars[ns] * w, 1)]
    return [(chars[ns] * full + (chars[part] if part else ''), 1), (chars[0] * (w - full - (1 if part else 0)), 0)]


def _draw(name):
    return BARS[name] if name in BARS else ZOO[name] if name in ZOO else BLOOD[name] if name in BLOOD else lambda p, w, f, h: _tq(TQDM[name], p, w)


# Ten more that are two lines tall, drawn in braille dots: eight for the holidays and two desk toys.
# Every toy is a function (c, p, f, h) that sets dots on c, a strip 44 dots wide and 8 tall (22 characters by 2).
# A dot is bright, dim, red, yellow, green, or blue. A character has one color, as in a real terminal.
TOYS = {}
_BRIGHT, _DIM, _RED, _YELLOW, _GREEN, _BLUE = range(6)
_BIT = ((1, 2, 4, 64), (8, 16, 32, 128))
_TAU = math.pi * 2
_FIVE = (6, 14, 22, 30, 38)
_DEER = ('.....#.#.', '......#..', '......##.', '#.....#..', '.######..', '.######..')
_LEGS = (('.#....#..', '.#....#..'), ('.#....#..', '#......#.'), ('.#....#..', '..#..#...'))
_SLEIGH = ('##...........', '.##..........', '.##.......##.', '.###.....##..', '.##########..', '..########...', '...#....#...#', '.###########.')
# a toy train, 37 dots long: three cars and the engine
_TRAIN = ('...........................####....#.', '...........................####....#.', '...........................####....#.', '#######..#######..#######..####.#####', '#######..#######..#######..##########', '#####################################', '##...##..##...##..##...##...##.##.##.')
# the candy cane, one character at a time from the straight end to the tip of the hook: (where, which dots)
_CANE = ((23, 246), (24, 246), (25, 246), (26, 246), (27, 246), (28, 246), (29, 246), (30, 246), (31, 246), (32, 246), (33, 246), (34, 246), (35, 246), (36, 246), (37, 246), (38, 246), (39, 246), (40, 246), (41, 246), (42, 126), (43, 15), (21, 198), (20, 183), (19, 126), (18, 240))


def _toy(fn):
    TOYS[fn.__name__] = fn
    return fn


def _clamp(x):
    return max(0, min(1, x))


def _ease(x):
    x = _clamp(x)
    return x * x * (3 - 2 * x)


class _Strip:
    def __init__(self):
        self.b = [[0] * 44 for _ in range(6)]

    def set(self, l, x, y):
        x, y = _round(x), _round(y)
        if 0 <= x < 44 and 0 <= y < 8:
            self.b[l][(y >> 2) * 22 + (x >> 1)] |= _BIT[x & 1][y & 3]

    def line(self, l, x0, y0, x1, y1):
        n = max(1, math.ceil(max(abs(x1 - x0), abs(y1 - y0))))
        for i in range(n + 1):
            self.set(l, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n)

    def fill(self, l, cx, cy, r):
        for y in range(math.floor(cy - r), math.ceil(cy + r) + 1):
            for x in range(math.floor(cx - r), math.ceil(cx + r) + 1):
                if (x - cx) * (x - cx) + (y - cy) * (y - cy) <= r * r + .3:
                    self.set(l, x, y)

    def art(self, l, x, rows):
        for y, s in enumerate(rows):
            for i, ch in enumerate(s):
                if ch == '#':
                    self.set(l, x + i, y)


@_toy
def jinglebells(c, p, f, h):
    """Five bells on strings, and the end ones swing."""
    th = .7 * (1 - _ease(h)) * math.sin(f / 30 * _TAU / 1.2)
    c.line(_DIM, 10, 0, 34, 0)
    for i, x in enumerate((14, 18, 22, 26, 30)):
        a = th if (i == 0 and th < 0) or (i == 4 and th > 0) else 0
        bx, by = x + 5.5 * math.sin(a), 5.5 * math.cos(a)
        c.line(_DIM, x, 1, bx, by - 2)
        c.fill(_BRIGHT, bx, by, 1.5)


@_toy
def sleigh(c, p, f, h):
    """Glides across and leaves a track."""
    x = _round(31 * _ease(p))
    for i in range(0, x, 2):
        c.set(_DIM, i, 7)
    c.art(_BRIGHT, x, _SLEIGH)


@_toy
def toytrain(c, p, f, h):
    """Three cars and an engine pull in, with smoke over the cars."""
    x = _round(-27 + 34 * p)
    for i in range(0, 44, 2):
        if i < x - 1 or i > x + 37:
            c.set(_DIM, i, 7)
    c.art(_BRIGHT, x, _TRAIN)
    for k in range(3):
        px = x + 24 - 7 * k - int(f // 5) % 7
        if k >= 3 * h and px >= 0:
            c.set(_BRIGHT, px, 0)
            if k < 2:
                c.set(_BRIGHT, px + 1, 0)


@_toy
def trees(c, p, f, h):
    """Five trees grow one at a time, and each gets its star when it is done."""
    for k, cx in enumerate(_FIVE):
        q = _clamp(p * 5 - k)
        if not q:
            for dx in (-3, -1, 1, 3):
                c.set(_DIM, cx + dx, 7)
            continue
        n = max(1, _round(q * 7))
        for j, w in enumerate((1, 3, 5, 3, 5, 7, 1)):
            if j >= 7 - n:
                for x in range(w):
                    c.set(_BRIGHT, cx - (w >> 1) + x, j + 1)
        if q >= 1:
            c.set(_BRIGHT, cx, 0)


@_toy
def candycane(c, p, f, h):
    """Stripes fill in from the straight end, and the hook comes last."""
    n, turn = _round(p * len(_CANE)), f // 10 if p < 1 else 0
    for i, (at, dots) in enumerate(_CANE):
        c.b[_DIM if i >= n else _RED if (i + turn) % 2 else _BRIGHT][at] |= dots


@_toy
def snowfall(c, p, f, h):
    """Flakes fall, and the snow on the ground builds up from the left."""
    t, w = f / 30, _round(p * 44)

    def top(x):
        return 8 - min(_round(3.6 + 1.3 * math.sin(x * .45) + .5 * math.sin(x * 1.3 + 1)), w - x)

    for x in range(w):
        for y in range(top(x), 8):
            c.set(_BRIGHT, x, y)
    for i in range(16):
        x = (i * 7 + 3) % 44 + _round(math.sin(t * 1.3 + i))
        y = math.floor((t * (3 + i % 3) + i * 2.7) % 10) - 1
        if y < 9 * h - 1 or x < 0 or x > 43 or (x < w and y >= top(x) - 1):
            continue
        c.set(_BRIGHT, x, y)


@_toy
def slinky(c, p, f, h):
    """A wave runs down the coil until it settles."""
    r = 1 - _ease(h)
    for i in range(601):
        s = i / 600
        c.set(_BRIGHT, 1.5 + s * 41 + 2.4 * r * math.sin(_TAU * (s * 2.5 - f / 30 / 1.2)) * math.sin(math.pi * s), 3.5 + 3.4 * math.sin(_TAU * 10 * s))


@_toy
def reindeer(c, p, f, h):
    """Four trot in, a quarter each, and the one in front has a red nose."""
    for k in range(4):
        back = max(0, (k + 1) / 4 - p) * 136
        x = _round(34 - 11 * k - back)
        if x < -8:
            continue
        c.art(_BRIGHT, x, _DEER + _LEGS[1 + (math.floor(back / 3) & 1) if back > 0 else 0])
        c.set(_RED if k == 0 and back <= 0 else _BRIGHT, x + 8, 2)


@_toy
def fidget(c, p, f, h):
    """Five fidget spinners that slow to a stop."""
    a0 = -math.pi / 2 - 40.5 + (81 * (p - p * p / 2) if p < 1 else 40.5)
    for i, cx in enumerate(_FIVE):
        for k in range(3):
            a = (-1 if i % 2 else 1) * a0 + k * _TAU / 3
            c.fill(_BRIGHT, cx + 2.9 * math.cos(a), 3.5 + 2.9 * math.sin(a), .8)
        c.set(_BRIGHT, cx, 3)
        c.set(_BRIGHT, cx, 4)


@_toy
def presents(c, p, f, h):
    """Five boxes drop in one at a time, and each gets a bow."""
    for k, cx in enumerate(_FIVE):
        q = _clamp(p * 5 - k)
        if not q:
            for dx in (-3, -1, 1, 3):
                c.set(_DIM, cx + dx, 7)
            continue
        off = -_round(max(0, 1 - q / .7) * 5)
        for x in range(-3, 4):
            c.set(_BRIGHT, cx + x, 3 + off)
            if x:
                for y in range(4, 8):
                    c.set(_BRIGHT, cx + x, y + off)
        if q >= 1:
            c.set(_BRIGHT, cx - 1, 1)
            c.set(_BRIGHT, cx + 1, 1)
            c.set(_BRIGHT, cx, 2)


_TONE = (1, 0, 'red', 'yellow', 'green', 'blue')
_CODE = {'red': 31, 'yellow': 33, 'green': 32, 'blue': 34}


def _toy_pieces(name, p, f, h):
    c = _Strip()
    TOYS[name](c, _clamp(p), f, h)
    rows = []
    for row in (0, 1):
        out = []
        for i in range(22):
            at, dots, tone = row * 22 + i, 0, 1
            for l in (_RED, _YELLOW, _GREEN, _BLUE):
                if not dots and c.b[l][at]:
                    dots, tone = c.b[l][at], _TONE[l]
            if not dots:
                dots = c.b[_BRIGHT][at] | c.b[_DIM][at]
                tone = 1 if c.b[_BRIGHT][at] or not dots else 0
            ch = chr(0x2800 + dots) if dots else ' '
            if out and out[-1][1] == tone:
                out[-1][0] += ch
            else:
                out.append([ch, tone])
        rows.append(out)
    return rows


def toy(name, progress, tick=None, after=0, color=True):
    """One of the two-line loading states as two lines of text:  top, bottom = toy('sleigh', 0.4)"""
    _check(name, TOYS)
    rows = _toy_pieces(name, progress, _tick() if tick is None else tick, after)
    return [''.join(s if not color or on == 1 else '\x1b[2m' + s + '\x1b[22m' if on == 0 else '\x1b[{}m{}\x1b[39m'.format(_CODE[on], s) for s, on in row) for row in rows]


SPINNERS = {
    'thinking': ('Thinking', 200, ["◌", "○", "◎", "◉", "◉", "◎", "○", "◌"]),
    'searching': ('Searching', 100, ["●···", "·●··", "··●·", "···●", "···●", "··●·", "·●··", "●···"]),
    'reading': ('Reading', 200, ["▬╍╍╍", "╍▬╍╍", "╍╍▬╍", "╍╍╍▬", "╍╍╍╍"]),
    'writing': ('Writing', 100, ["█   ", "█   ", "▪█  ", "▪█  ", "▪▪█ ", "▪▪█ ", "▪▪▪█", "▪▪▪█", "▪▪▪ ", "▪▪▪ ", "▪▪▪ ", "▪▪▪ ", "▪▪▪█", "▪▪▪█", "▪▪▪█", "▪▪▪█"]),
    'installing': ('Installing', 100, ["▁▁▁▁", "▔▁▁▁", "▀▁▁▁", "▄▁▁▁", "▄▔▁▁", "▄▀▁▁", "▄▄▁▁", "▄▄▔▁", "▄▄▀▁", "▄▄▄▁", "▄▄▄▔", "▄▄▄▀", "▄▄▄▄", "▄▄▄▄", "▄▄▄▄", "▄▄▄▄"]),
    'compiling': ('Compiling', 100, ["▌  ▐", "▌  ▐", "▌  ▐", "▐  ▌", " ▌▐ ", " ▐▌ ", " ▐▌ ", " ▐▌ "]),
    'runningTests': ('Running tests', 200, ["○○○○", "○○○○", "○●○○", "○●○●", "●●○●", "●●●●", "●●●●", "●●●●"]),
    'retrying': ('Retrying', 100, ["●··▕", "●··▕", "●··▕", "●··▕", "●··▕", "●··▕", "·●·▕", "··●▕", "··●▐", "··●▐", "··●▕", "··●▕", "··●▕", "··●▕", "··●▕", "··●▕"]),
    'thinkingDeeper': ('Thinking deeper', 400, ["◐", "◓", "◑", "◒"]),
    'waitingForYou': ('Waiting for you', 500, ["◉", "○"]),
    'deploying': ('Deploying', 100, ["▁▁▁", "▁▁▁", "▂▁▁", "▃▁▁", "▄▁▁", "▅▂▁", "▆▃▁", "▇▄▁", "█▅▂", "▀▆▃", "▔▇▄", " █▅", "▁▀▆", "▁▔▇", "▁ █", "▁▁▀", "▁▁▔", "▁▁ ", "▁▁▁", "▁▁▁"]),
    'planning': ('Planning', 100, ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]),
    'randomSelection': ('Random selection', 100, ["○○○●", "○○●○", "○●○○", "○○●○", "○○○●", "○○●○", "●○○○", "○●○○", "○○○●", "○○○●", "○●○○", "○●○○", "○○○●", "○○○●", "○○●○", "○○●○", "●○○○", "●○○○", "●○○○", "○●○○", "○●○○", "○●○○", "○○●○", "○○●○", "○○●○", "○○●○", "○○●○", "○○●○", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "··●·", "●○○○", "○○●○", "○○○●", "○○●○", "○●○○", "●○○○", "○○○●", "○●○○", "○○●○", "○○●○", "○●○○", "○●○○", "●○○○", "●○○○", "○●○○", "○●○○", "●○○○", "●○○○", "●○○○", "○○●○", "○○●○", "○○●○", "●○○○", "●○○○", "●○○○", "●○○○", "●○○○", "●○○○", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···", "●···"]),
    'streaming': ('Streaming', 100, ["▁▃▅▇", "▃▅▇█", "▅▇█▇", "▇█▇▅", "█▇▅▃", "▇▅▃▁", "▅▃▁▃", "▃▁▃▅"]),
    'spinningUp': ('Spinning up', 100, ["|", "/", "-", "\\"]),
    'undoing': ('Undoing', 100, ["···◀", "··◀◀", "·◀◀·", "◀◀··", "◀···"]),
    'handingOff': ('Handing off', 100, ["◉···", "◉···", "◉···", "◉›··", "◉·›·", "◉··›", "◉··●", "◉›·●", "◉·›●", "◉·●●", "◉›●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●", "◉●●●"]),
    'compacting': ('Compacting', 100, ["░░░░", "░░░░", "░░░░", "░░░░", "░░░░", "▒░░ ", "▒░░ ", "▒▒  ", "▒▒  ", "▓░  ", "▓░  ", "█   ", "█   ", "█   ", "█   ", "█   ", "█   ", "█   ", "█   ", "█   "]),
    'reviewing': ('Reviewing', 200, ["····", "✔···", "✔✔··", "✔✔✘·", "✔✔✘✔", "✔✔✘✔", "✔✔✘✔", "✔✔✘✔", "✔✔✘✔", "····"]),
    'connecting': ('Connecting', 100, ["●──○", "○•─○", "○─•○", "○──●", "○──●", "○─•○", "○•─○", "●──○"]),
    'findingTheBug': ('Finding the bug', 100, ["████", "████", "████", "██··", "██··", "██··", "·█··", "·█··", "·█··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··", "·▐··"]),
    'rateLimited': ('Rate limited', 500, ["◷", "◶", "◵", "◴"]),
    'delegating': ('Delegating', 100, [" ●  ", " ●  ", " ●  ", "•●• ", "●●● ", "○●● ", "●○● ", "●●○ ", "○●● ", "●○● ", "●●○ ", "○●● ", "●○● ", "●●○ ", "●●● ", "●●● ", "•●• ", " ●  ", " ●  ", " ●  "]),
    'callingTools': ('Calling tools', 100, ["▁▁▁▁", "▂▁▂▁", "▃▂▄▂", "▄▃▅▂", "▅▄▇▃", "▆▄█▄", "▇▅█▄", "█▆█▅", "█▇█▅", "█▇█▆", "███▇", "███▇", "████", "████", "████", "████"]),
    'askingToRun': ('Asking to run', 500, ["y/n▌", "y/n "]),
    'clicking': ('Clicking', 100, ["▶   ", "▶   ", " ▶  ", " ▶  ", "  ▶ ", "  ▶ ", "   ▶", "   ▶", "   ◉", "   ◉", "   ○", "   ○", "   ◉", "   ◉", "    ", "    "]),
    'remembering': ('Remembering', 100, ["●  □", "●  □", " ● □", " ● □", "  ●□", "  ●□", "   ■", "   ■", "   ■", "   □"]),
    'fixingConflicts': ('Fixing conflicts', 200, ["<<<<", "<<<<", "====", "====", ">>>>", ">>>>", "    ", "    "]),
    'sleeping': ('Sleeping', 500, ["z   ", "zZ  ", "zZz ", "    "]),
    'spending': ('Spending', 500, ["$   ", "$$  ", "$$$ ", "$$$$"]),
    'goingInCircles': ('Going in circles', 200, ["→", "↓", "←", "↑"]),
    'doubleChecking': ('Double-checking', 200, ["○", "◔", "◑", "◕", "●", "●", "✔", "✔"]),
    'listening': ('Listening', 100, ["▁▃▁ ", "▂▅▂ ", "▃▇▃ ", "▅█▅ ", "▃▇▃ ", "▂▅▂ ", "▁▃▁ ", "▁▂▁ "]),
    'done': ('Done', 1000, ["✔"]),
}

# ---------------------------------------------------------------------------
# Ten animals. Same rules as the bars above, and a piece can also be green, yellow, or blue.

ZOO = {}
_COLOR = {'red': 31, 'green': 32, 'yellow': 33, 'blue': 34}


def _zoo(fn):
    ZOO[fn.__name__] = fn
    return fn


def _join(cells):
    """Joins single characters back into pieces."""
    out = []
    for ch, tone in cells:
        if out and out[-1][1] == tone:
            out[-1][0] += ch
        else:
            out.append([ch, tone])
    return [(s, tone) for s, tone in out]


@_zoo
def bunny(p, w, f, h):
    """Hops along a row of carrots and eats every one."""
    x = math.floor(p * (w - 5))

    def row(a, b, on):
        return (''.join(('.' if on else 'v') if i % 3 == 1 and i != x - 1 and i != x + 5 else ' ' for i in range(a, b)), on)
    body = ('(^.^)' if h > .4 else '(\\_/)') if p >= 1 else '(|_|)' if x % 3 else '(\\_/)'
    return [row(0, x, 1), (body, 1), row(x + 5, w, 0)]


@_zoo
def worm(p, w, f, h):
    """Bunches up, then stretches."""
    k = math.floor(p * 2 * ((w - 5) // 2) + 1e-9)
    x = w - 5 if p >= 1 else 2 * (k >> 1)
    if k & 1:
        return [('_' * (x + 2), 1), ('/\\o', 'green'), ('·' * (w - x - 5), 0)]
    return [('_' * x, 1), ('----o', 'green'), ('·' * (w - x - 5), 0)]


@_zoo
def frog(p, w, f, h):
    """Hops from lily pad to lily pad, and leaves its jumps behind it."""
    n = (w - 2) // 6
    s = p * n
    k = min(n, math.floor(s + 1e-9))
    q = s - k if k < n else 0
    air = 1 + min(4, math.floor((q - .6) / .4 * 5)) if q > .6 else 0
    arc, cells = ".·'·.", []
    for i in range(w):
        j = (i - 1) // 6
        d = i - 1 - 6 * j
        if i < 1 or j > n or (j == n and d):
            cells.append((' ', 0))
        elif not d:
            cells.append(('@', 'green') if j == k and not air else ('o', 1 if j <= k else 0))
        elif j < k:
            cells.append((arc[d - 1], 1))
        elif j == k and air:
            cells.append(('@', 'green') if d == air else (arc[d - 1], 1) if d < air else (' ', 0))
        else:
            cells.append((' ', 0))
    return _join(cells)


@_zoo
def lizard(p, w, f, h):
    """Its tongue reaches for a fly, and it changes color on the way: blue, yellow, green."""
    reach = w - 6
    n = math.floor(p * reach) if p < 1 else math.floor(reach * (1 - h) + 1e-9)
    body = ('@=(o>', 'blue' if p < 1 / 3 else 'yellow' if p < 2 / 3 else 'green')
    if p >= 1 and h >= 1:
        return [body, (' ' * (w - 5), 0)]
    if p < 1:
        return [body, ('─' * n, 'red'), (' ' * (reach - n), 0), ('*' if (f >> 2) % 2 else '+', 1)]
    return [body, ('─' * n + '*', 'red'), (' ' * (reach - n), 0)]


@_zoo
def spider(p, w, f, h):
    """Crawls across and spins the thread behind it."""
    x = math.floor(p * (w - 1))
    return [('─' * x, 1), ('Ж' if p < 1 and (f >> 3) % 2 else 'ж', 1), ('·' * (w - 1 - x), 0)]


@_zoo
def ducks(p, w, f, h):
    """Five ducklings swim in behind their mother, one at a time."""
    s = p * 5
    n = min(5, math.floor(s + 1e-9))
    cells = [('~' if (i + (f >> 3)) % 4 < 2 else '-', 0) for i in range(w)]

    def put(at, text, tone):
        for i, ch in enumerate(text):
            if 0 <= at + i < w:
                cells[at + i] = (ch, tone)
    put(w - 5, '_(o)>', 1)
    for k in range(5):
        slot = w - 5 - 4 * (k + 1)
        if k < n:
            put(slot, '_o>', 'yellow')
        elif k == n:
            put(math.floor((s - n) * (slot + 3)) - 3, '_o>', 'yellow')
    return _join(cells)


@_zoo
def snail(p, w, f, h):
    """Takes its time, and leaves a trail."""
    x = math.floor(p * (w - 3))
    return [('_' * x, 1), ('_@ ' if p >= 1 and h > .5 else '_@"' if (f >> 4) % 4 else "_@'", 1), ('_' * (w - 3 - x), 0)]


@_zoo
def bat(p, w, f, h):
    """Flaps across the night, and the stars come out behind it."""
    x = math.floor(p * (w - 9))

    def sky(a, b, tone):
        return (''.join(('*' if tone else '.') if _hash(i, 3) > .62 else ' ' for i in range(a, b)), tone)
    return [sky(0, x, 1), ('\\/^-.-^\\/' if p >= 1 and h > .4 else '\\/^._.^\\/' if (f >> 2) % 2 else '/\\^._.^/\\', 1), sky(x + 9, w, 0)]


@_zoo
def mouse(p, w, f, h):
    """Follows the crumbs to the cheese, and eats it."""
    x = math.floor(p * (w - 10))
    bite = 0 if p < 1 else min(4, math.floor(h * 5 + 1e-9))
    crumbs = ''.join('.' if i % 2 else ' ' for i in range(x + 6, w - 4))
    return [(' ' * (x + bite), 0), ('~(_)°>', 1), (crumbs, 0), ('[o°]'[bite:], 'yellow')]


@_zoo
def crab(p, w, f, h):
    """Walks sideways, and waves when it gets there."""
    x = math.floor(p * (w - 7))
    if p >= 1:
        body = '\\(;,;)/' if (f >> 2) % 2 and h < 1 else 'V(;,;)V'
    else:
        body = 'v(;,;)v' if (f >> 3) % 2 else 'V(;,;)V'
    return [('.' * x, 1), (body, 'red'), ('.' * (w - 7 - x), 0)]


# ---------------------------------------------------------------------------
# Six in blood red, to go with bpm (the heart monitor written in Blood). Same rules as the bars above.

BLOOD = {}


def _blood(fn):
    BLOOD[fn.__name__] = fn
    return fn


def _part(v):
    full = math.floor(v + 1e-9)
    rest = math.floor((v - full) * 8 + 1e-9)
    return ('█' * full + ('▏▎▍▌▋▊▉'[rest - 1] if rest else '')).ljust(4)


@_blood
def pulse(p, w, f, h):
    """Flat until it gets there, then it beats."""
    x = _round(p * w)
    return [(''.join('__/\\__'[(i - (f >> 2)) % 6] for i in range(x)), 'red'), ('_' * (w - x), 0)]


@_blood
def drip(p, w, f, h):
    """Drop by drop."""
    n = math.floor(p * w + 1e-6)
    free = w - n
    if not free:
        return [('●' * w, 'red')]
    d = math.floor((f % 18) / 18 * free)
    return [('·' * d, 0), ('•', 'red'), ('·' * (free - d - 1), 0), ('●' * n, 'red')]


@_blood
def donor(p, w, f, h):
    """One bag empties into the other."""
    cells = [('•', 'red') if 0 < p < 1 and (i - (f >> 1)) % 5 == 0 else ('─', 0) for i in range(w - 12)]
    return [('[', 1), (_part((1 - p) * 4), 'red'), (']', 1)] + _join(cells) + [('[', 1), (_part(p * 4), 'red'), (']', 1)]


@_blood
def stitch(p, w, f, h):
    """Closes the cut one stitch at a time."""
    x = _round(p * w)
    return [('┼' * x, 1), ('─' * (w - x), 'red')]


@_blood
def vein(p, w, f, h):
    """Cells flow as far as it has got."""
    x = _round(p * w)
    return [(''.join('● · '[(i - (f >> 2)) % 4] for i in range(x)), 'red'), ('─' * (w - x), 0)]


@_blood
def vials(p, w, f, h):
    """Six vials, filled one after the other."""
    out = []
    for k in range(6):
        n = math.floor(max(0, min(1, p * 6 - k)) * 8 + 1e-9)
        out += [('|', 1), ('▁▂▃▄▅▆▇█'[n - 1] if n else ' ', 'red'), ('|', 1), (' ' if k < 5 else ' ' * (w - 23), 0)]
    return out


_ALL = dict(BARS, **TQDM)
_ALL.update(ZOO)
_ALL.update(BLOOD)


def _check(name, table, extra=()):
    if name not in table:
        raise ValueError('No {} called "{}". Try one of these: {}'.format('loading state' if table is not SPINNERS else 'spinner', name, ', '.join(list(table) + list(extra))))


def _tick():
    return int(time.time() * 30)


def _live(out):
    return bool(getattr(out, 'isatty', lambda: False)())


def bar(name, progress, width=26, tick=None, after=0, color=True):
    """One bar as text. progress goes from 0 to 1."""
    _check(name, _ALL)
    pieces = _draw(name)(max(0, min(1, progress)), width, _tick() if tick is None else tick, after)
    if not color:
        return ''.join(s for s, _ in pieces)
    return ''.join('\x1b[{}m'.format(_COLOR[on]) + s + '\x1b[39m' if on in _COLOR else s if on else '\x1b[2m' + s + '\x1b[22m' for s, on in pieces if s)
