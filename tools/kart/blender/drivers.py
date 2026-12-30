"""Drivers: animals of cubes, sitting. The origin is the seat, they look along +Z. A cube is 1/16 m, the face is a picture 10 x 8.
Parts: 0 body, 1 head, 2 left arm (+X), 6 right arm (-X), 7 springy on the head (ears, antennas), 5 tail."""
from blk import Cells
from geo import *  # noqa: F403
from karts import ao_with, join, tagged

S = 1 / 16
NECK = (0, 0.40, 0.0)
INK, EYEW = rgb("1c1f2b"), rgb("ffffff")


class Driver:
    def __init__(self, suit, face, skin, side=None, top=None, belly=None, sleeve=None, glove=rgb("fdfdff"), shoe=rgb("3a3f52"), collar=None, pal=None):
        """face: 8 rows of 10 letters, the upper row first; o = skin. side: colour of the lower half of the head."""
        self.pal = dict(o=skin, k=INK, e=EYEW, **(pal or {}))
        b = Cells(S)
        b.box(-3, 3, 0, 6, -2, 2, suit)
        if belly:
            b.box(-2, 2, 1, 5, 1, 2, belly)
        if collar:
            b.box(-3, 3, 5, 6, -2, 2, collar)
        for x in (-3, 1):  # legs go forward
            b.box(x, x + 2, 0, 2, 2, 7, suit)
            b.box(x, x + 2, 0, 3, 6, 8, shoe)
        self.body = b
        h = Cells(S)
        h.box(-5, 5, 0, 8, -4, 4, skin)
        if side:
            h.box(-5, 5, 0, 3, -4, 4, side)
        if top:
            h.box(-5, 5, 7, 8, -4, 4, top)
        for r, row in enumerate(face):
            for i, c in enumerate(row):
                if c != "o":
                    h.put(4 - i, 7 - r, 3, self.pal[c])
        self.head = h
        self.spring, self.tail, self.arms = [], None, []
        for s in (1, -1):
            a = Cells(S)
            x0 = 3 if s > 0 else -5
            a.box(x0, x0 + 2, 3, 5, -1, 5, sleeve or suit)
            a.box(x0, x0 + 2, 3, 5, 5, 7, glove)
            self.arms.append(a)

    def ears(self, fn):
        """fn(cells, side) for both sides: +1 is the left one."""
        for s in (1, -1):
            c = Cells(S)
            fn(lambda x0, x1, *a, **k: c.box(*((x0, x1) if s > 0 else (-x1, -x0)), *a, **k))
            self.spring.append((c, (s * 0.2, 0.92, 0.0)))
        return self

    def pack(self):
        low, hd = dict(low=-99), (0, 7 * S, 0)
        P = [(self.body.geo(**low), 0, (0, 0, 0)), (self.head.geo(hd, **low), 1, NECK)]
        P += [(a.geo(**low), part, (s * 0.25, 0.27, 0.0)) for a, part, s in zip(self.arms, (2, 6), (1, -1))]
        P += [(c.geo(hd, **low), 7, p) for c, p in self.spring]
        if self.tail:
            P.append((self.tail[0].geo(**low), 5, self.tail[1]))
        solid = bvh_of([g for g, _, _ in P])
        return join([tagged(arrays(g, 40, ao_with(g, solid, 0.16, 0.38, None)), part, piv) for g, part, piv in P])


def fox():
    c, w, d = rgb("ff8a2a"), rgb("fff6e6"), rgb("5a2c1c")
    v = Driver(rgb("2f7be0"), ["oooooooooo", "oooooooooo", "oekooookeo", "oekooookeo", "oooooooooo", "wwooooooww", "wwwwwwwwww", "wwwwwwwwww"], c, w, collar=rgb("ffd23a"), pal=dict(w=w))
    v.head.box(-2, 2, 1, 4, 4, 6, w).box(-2, 2, 3, 4, 4, 6, c).box(-1, 1, 3, 4, 5, 6, INK)
    v.ears(lambda b: (b(2, 5, 8, 10, -1, 1, c), b(3, 4, 8, 10, 0, 1, w), b(3, 5, 10, 11, -1, 1, d)))
    t = Cells(S).box(-1, 1, 1, 4, -5, -2, c).box(-2, 2, 2, 7, -8, -5, c).box(-2, 2, 7, 10, -8, -5, w)
    v.tail = (t, (0, 0.12, -0.12))
    return v


def frog():
    c, l, r = rgb("4fc83a"), rgb("c8f08a"), rgb("d8405a")
    v = Driver(rgb("ff5a8a"), ["oooooooooo", "oooooooooo", "oooooooooo", "ooonoonooo", "oooooooooo", "rrrrrrrrrr", "llllllllll", "llllllllll"], c, l, pal=dict(r=r, l=l, n=rgb("2f8a28")), glove=c, shoe=c, sleeve=c, belly=rgb("ffe23a"))
    for x in (-5, 2):
        v.head.box(x, x + 3, 8, 11, -1, 3, c).box(x, x + 3, 8, 11, 3, 4, EYEW).box(x + 1, x + 2, 8, 10, 3, 4, INK)
    return v


def panda():
    w, k = rgb("fbfbfd"), rgb("2b2d3a")
    v = Driver(rgb("3ecf6a"), ["oooooooooo", "oooooooooo", "obbboobbbo", "obebooebbo", "obbboobbbo", "ooookkoooo", "oooookoooo", "oooooooooo"], w, pal=dict(b=k), sleeve=k, glove=k, shoe=k, collar=rgb("ffffff"))
    v.head.box(-2, 2, 1, 4, 4, 5, w).box(-1, 1, 3, 4, 4, 5, k)
    v.ears(lambda b: b(3, 6, 7, 10, -1, 1, k))
    return v


def penguin():
    c, w, y = rgb("2b4fa8"), rgb("ffffff"), rgb("ffa01f")
    v = Driver(c, ["oooooooooo", "oowwoowwoo", "owekwwkewo", "owekwwkewo", "owwwwwwwwo", "owwwwwwwwo", "oowwwwwwoo", "oooooooooo"], c, belly=w, sleeve=c, glove=rgb("1f3a80"), shoe=y, collar=rgb("ff4a4a"), pal=dict(w=w))
    v.head.box(-2, 2, 2, 4, 4, 7, y).box(-2, 2, 2, 3, 4, 6, rgb("e07c10"))
    r = rgb("ff4a4a")
    v.head.box(-5, 5, 7, 9, -4, 4, r).box(-5, 5, 7, 8, -4, 4, w).box(-1, 1, 9, 11, -1, 1, w)
    return v


def cat():
    c, d, p = rgb("a86cf0"), rgb("7440c0"), rgb("ff9ac8")
    v = Driver(rgb("ffd23a"), ["ooodoodooo", "ooodoodooo", "ogkoooogko", "ogkoooogko", "oooooooooo", "dooonnoood", "oolllllloo", "oollkklloo"], c, pal=dict(d=d, g=rgb("b8ff5a"), n=p, l=rgb("e2ccff")), collar=rgb("ff5a8a"))
    v.head.box(-5, 5, 5, 6, -4, 3, d).box(-5, 5, 2, 3, -4, 3, d)
    v.ears(lambda b: (b(2, 5, 8, 10, -1, 1, c), b(3, 4, 8, 9, 0, 1, p), b(3, 5, 10, 11, -1, 1, c), b(4, 5, 11, 12, -1, 1, d)))
    v.tail = (Cells(S).box(-1, 1, 0, 2, -5, -2, c).box(-1, 1, 0, 8, -7, -5, c).box(-1, 1, 8, 10, -7, -5, d), (0, 0.06, -0.12))
    return v


def bull():
    c, h, s = rgb("a8362c"), rgb("fff0d0"), rgb("f0b49a")
    v = Driver(rgb("2f3344"), ["oooddddooo", "ooooddoooo", "kkooooookk", "oekooookeo", "oekooookeo", "oooooooooo", "oooooooooo", "oooooooooo"], c, pal=dict(d=rgb("6a1f1c")), collar=rgb("ffd23a"), sleeve=c)
    v.head.box(-4, 4, 0, 4, 4, 6, s).box(-3, -1, 2, 3, 5, 6, INK).box(1, 3, 2, 3, 5, 6, INK).box(-1, 1, 0, 1, 6, 7, rgb("ffd23a")).box(-2, -1, 1, 2, 6, 7, rgb("ffd23a")).box(1, 2, 1, 2, 6, 7, rgb("ffd23a"))
    for x0, x1, a in ((5, 8, 7), (-8, -5, -8)):
        v.head.box(x0, x1, 5, 7, -1, 1, h).box(a, a + 1, 7, 10, -1, 1, h).box(a - (0 if a > 0 else 0), a + 1, 9, 11, -1, 1, rgb("d8b890"))
    return v


def shark():
    c, w = rgb("35b7d8"), rgb("f6fbff")
    v = Driver(rgb("ff8a1f"), ["oooooooooo", "oooooooooo", "kkooooookk", "oekooookeo", "oooooooooo", "rwrwrwrwrw", "wrwrwrwrwr", "wwwwwwwwww"], c, w, pal=dict(w=w, r=rgb("b02848")), belly=w, sleeve=c, glove=c)
    v.head.box(-4, 4, 4, 7, 4, 6, c).box(-1, 1, 8, 10, -3, 2, c).box(-1, 1, 10, 12, -4, 0, c).box(-1, 1, 12, 13, -5, -2, rgb("2590b0"))
    v.tail = (Cells(S).box(-1, 1, 1, 3, -6, -2, c).box(-1, 1, 3, 7, -8, -5, c).box(-1, 1, 0, 1, -7, -5, c), (0, 0.10, -0.12))
    return v


def robot():
    c, m, d = rgb("ffd02a"), rgb("aab4c8"), rgb("23283a")
    v = Driver(m, ["oooooooooo", "dddddddddd", "dddddddddd", "dddddddddd", "dddddddddd", "oooooooooo", "ooddddddoo", "oooooooooo"], c, pal=dict(d=d), belly=rgb("5a6480"), sleeve=rgb("7a859e"), glove=c, shoe=c, collar=rgb("5a6480"))
    for x in (-3, 1):
        v.head.box(x, x + 2, 4, 6, 3, 4, rgb("5af4ff"), GLOW)
    v.head.box(-6, -5, 2, 6, -2, 2, m).box(5, 6, 2, 6, -2, 2, m).box(-2, 2, 2, 3, 1, 2, rgb("ff5a3a"))
    v.body.box(-1, 1, 3, 4, 1, 2, rgb("ff5a3a"), GLOW)
    a = Cells(S).box(0, 1, 8, 11, 0, 1, m).box(-1, 2, 11, 13, -1, 2, rgb("ff4a4a"), GLOW)
    v.spring.append((a, (0.03, 0.92, 0.0)))
    return v


def sheep():
    w, d, k = rgb("fffaf0"), rgb("ece2d2"), rgb("4a3f55")
    v = Driver(rgb("4aa8ff"), ["oooooooooo", "oooooooooo", "oeeeooeeeo", "oekeooekeo", "oeeeooeeeo", "ooonppnooo", "oooonnoooo", "oooooooooo"], k, pal=dict(n=rgb("ff9ac0"), p=rgb("ffc4da")), belly=rgb("ffd23a"), sleeve=rgb("4aa8ff"), glove=k, shoe=k, collar=w)
    h = v.head
    for x0, x1, y0, y1, z0, z1 in ((-5, 5, 7, 10, -5, 3), (-6, 6, 5, 9, -5, 1), (-6, 6, 1, 6, -5, -1), (-3, 3, 9, 11, -4, 3), (-3, 3, 7, 9, 2, 5), (-5, 5, 0, 8, -6, -3)):
        h.box(x0, x1, y0, y1, z0, z1, w)
    for x, y, z in ((-6, 8, -2), (5, 7, 0), (-4, 10, -3), (3, 10, 1), (-2, 11, -2), (1, 8, 5), (-3, 7, 5), (-6, 3, -4), (5, 4, -3)):
        h.box(x, x + 1, y, y + 1, z, z + 1, d)
    v.ears(lambda b: (b(5, 8, 4, 6, -1, 1, k), b(6, 8, 4, 5, 0, 2, rgb("ff9ac0"))))
    v.tail = (Cells(S).box(-2, 2, 1, 5, -5, -2, w).box(-1, 1, 2, 4, -6, -5, d), (0, 0.10, -0.12))
    return v


def mummy():
    c, d, dk = rgb("f0dfb8"), rgb("c9ae7c"), rgb("3a2c3c")
    v = Driver(c, ["oooooooooo", "ddddddoooo", "kkkkkkkkkk", "kkggkkggkk", "kkggkkggkk", "kkkkkkkkkk", "oooodddddd", "oooooooooo"], c, pal=dict(d=d, g=rgb("9cff5a")), belly=c, sleeve=c, glove=d, shoe=d, collar=rgb("35b7c8"))
    h = v.head
    for y, z0 in ((1, -4), (6, -4)):
        h.box(-5, 5, y, y + 1, z0, 3, d)
    h.box(-5, 5, 8, 9, -3, 3, c).box(-4, 3, 9, 10, -2, 2, d)
    for x in (-3, 1):  # eyes shine in the dark
        h.box(x, x + 2, 3, 5, 3, 4, rgb("9cff5a"), GLOW)
    b = v.body
    b.box(-3, 3, 2, 3, -2, 2, d).box(-2, 2, 4, 5, 1, 2, d).box(-1, 1, 3, 5, 2, 3, rgb("ffc52e"), METAL)
    h.box(-6, -5, 6, 7, -1, 1, rgb("ffc52e"), METAL).box(5, 6, 6, 7, -1, 1, rgb("ffc52e"), METAL)
    # loose ends of the bandage fly behind
    e = Cells(S).box(0, 1, 7, 9, -9, -3, c).box(0, 1, 6, 8, -13, -9, d)
    f = Cells(S).box(-2, -1, 5, 7, -8, -3, d).box(-2, -1, 4, 6, -11, -8, c)
    v.spring += [(e, (0.05, 0.86, -0.2)), (f, (-0.08, 0.78, -0.2))]
    return v


def ghost():
    c, d, k = rgb("eef2ff"), rgb("b9c6ff"), rgb("2a2550")
    v = Driver(c, ["oooooooooo", "okkkookkko", "okkkookkko", "okkeooekko", "okkkookkko", "oppokkoppo", "oooomkoooo", "oooomkoooo"], c, pal=dict(m=rgb("ff6f9a"), p=rgb("ffb4d8")), belly=c, sleeve=c, glove=c, shoe=c)
    h = v.head
    # a violet top hat with a ribbon
    hat, rb = rgb("6a3fd0"), rgb("ffc52e")
    h.box(-5, 5, 8, 9, -5, 4, hat).box(-3, 3, 9, 10, -3, 2, rb).box(-3, 3, 10, 13, -3, 2, hat)
    b = v.body
    b.box(-4, 4, 0, 5, -3, 2, c)
    for i, x in enumerate((-4, -2, 0, 2)):  # a torn hem
        b.box(x, x + 2, -1 - i % 2, 0, -3, 2, d)
    v.tail = (Cells(S).box(-2, 2, 0, 4, -6, -3, c).box(-1, 1, 1, 3, -9, -6, d), (0, 0.08, -0.14))
    return v


def unicorn():
    w, p, gold = rgb("fff6fb"), rgb("ff8fd0"), rgb("ffd23a")
    v = Driver(rgb("8a5cff"), ["oooooooooo", "oooooooooo", "okeooooeko", "okkooookko", "okkooookko", "cooooooooc", "oooooooooo", "oooooooooo"], w, pal=dict(c=rgb("ffb4dc")), collar=gold, sleeve=w, glove=p, shoe=p, belly=rgb("a884ff"))
    h = v.head
    h.box(-3, 3, 0, 3, 4, 6, rgb("ffd9ee")).box(-2, -1, 1, 2, 5, 6, rgb("c86a9c")).box(1, 2, 1, 2, 5, 6, rgb("c86a9c"))
    rainbow = [rgb(q) for q in ("ff5a6a", "ff9a3a", "ffe04a", "5ae07a", "4ab8ff", "a070ff")]
    for i, c in enumerate(rainbow):  # the mane goes down the back of the head
        h.box(-2, 2, 9 - i * 2, 11 - i * 2, -6 if i else -4, -3 if i else 3, c)
    h.box(-1, 1, 8, 9, 2, 4, rainbow[0]).box(-3, -1, 7, 9, 3, 5, rainbow[4])
    n = Cells(S).box(-1, 1, 8, 10, 2, 4, gold, METAL).box(-1, 1, 10, 12, 2, 4, rgb("fff0a0"), METAL).box(-1, 0, 12, 14, 2, 3, gold, METAL).box(-1, 0, 14, 15, 2, 3, rgb("fff6d0"), GLOW)
    h.c.update(n.c)
    v.ears(lambda b: (b(3, 5, 8, 11, -1, 1, w), b(3, 4, 8, 10, 0, 1, p)))
    t = Cells(S)
    for i, c in enumerate(rainbow):
        t.box(-1, 1, 6 - i, 8 - i, -4 - i, -2 - i, c)
    v.tail = (t, (0, 0.14, -0.12))
    return v


LIST = [("fox", fox), ("frog", frog), ("panda", panda), ("penguin", penguin), ("cat", cat), ("bull", bull), ("shark", shark), ("robot", robot), ("sheep", sheep), ("mummy", mummy), ("ghost", ghost), ("unicorn", unicorn)]
