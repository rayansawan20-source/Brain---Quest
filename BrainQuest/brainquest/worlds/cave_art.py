# -*- coding: utf-8 -*-
"""Drawing helpers for the cave world: cave-coloured rocks, pink crystals and floating gems."""
from ..settings import *
from ..helpers import *

ROCK_COLORS = [((124, 108, 96), (176, 158, 134), (82, 70, 64)),
               ((116, 104, 96), (166, 152, 134), (76, 68, 64)),
               ((132, 112, 92), (184, 158, 126), (86, 72, 62))]
OUTLINE = (38, 32, 34)


SS = 2                                    # draw big, then shrink = smooth edges


def _mix(c0, c1, k):
    return tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3))


def fill_grad(surf, pts, c_top, c_bot):
    """Fill a (nearly convex) polygon with a vertical gradient, scanline by scanline."""
    ys = [p[1] for p in pts]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            (xa, ya), (xb, yb) = pts[i], pts[(i + 1) % n]
            if (ya <= y < yb) or (yb <= y < ya):
                xs.append(xa + (y - ya) * (xb - xa) / (yb - ya))
        if len(xs) >= 2:
            k = (y - y0) / max(1, y1 - y0)
            pygame.draw.line(surf, _mix(c_top, c_bot, k), (min(xs), y), (max(xs), y), 1)


def make_rock(size, seed):
    """A round, lumpy stone in the cave's colours (pre-drawn, so it can be rotated cheaply)."""
    rnd = random.Random(seed)
    base, light, dark = rnd.choice(ROCK_COLORS)
    k = SS
    pad = 8 * k
    S = size * k
    s = pygame.Surface((S + 2 * pad, S + 2 * pad), pygame.SRCALPHA)
    cx = cy = s.get_width() / 2
    n = 18
    pts = []
    for i in range(n):
        a = i * math.tau / n
        r = S / 2 * rnd.uniform(0.86, 1.0)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a) * rnd.uniform(0.8, 0.92)))
    fill_grad(s, pts, light, dark)                                     # lit from the top
    pygame.draw.ellipse(s, _mix(light, (190, 175, 160), 0.5),
                        (cx - S * 0.32, cy - S * 0.36, S * 0.36, S * 0.2))     # soft highlight
    for _ in range(4):                                                  # dark speckles
        a, d = rnd.uniform(0, math.tau), rnd.uniform(0.05, 0.32) * S
        pygame.draw.circle(s, dark, (int(cx + math.cos(a) * d), int(cy + math.sin(a) * d)), max(2, int(S * 0.025)))
    for _ in range(2):                                                  # cracks
        a = rnd.uniform(0, math.tau)
        p0 = (cx + math.cos(a) * S * 0.1, cy + math.sin(a) * S * 0.1)
        p1 = (cx + math.cos(a + 0.35) * S * 0.36, cy + math.sin(a + 0.35) * S * 0.36)
        pygame.draw.line(s, _mix(dark, (0, 0, 0), 0.4), p0, p1, 2 * k)
    if rnd.random() < 0.5:                                              # a bit of moss
        pygame.draw.ellipse(s, (74, 118, 54), (cx - S * 0.22, cy - S * 0.44, S * 0.36, S * 0.12))
    pygame.draw.polygon(s, OUTLINE, pts, 3 * k)
    return pygame.transform.smoothscale(s, (s.get_width() // k, s.get_height() // k))


def _rot(pts, cx, cy, ang):
    ca, sa = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * ca - (y - cy) * sa, cy + (x - cx) * sa + (y - cy) * ca) for x, y in pts]


def make_crystal(w, h, seed=0, tilt=0.0):
    """A glassy pink crystal with facets, a bright edge and a highlight (origin = bottom centre).
    tilt (radians) leans it, so a cluster of them looks like a real crystal formation."""
    rnd = random.Random(seed)
    k = SS
    W, H = w * k, h * k
    pad = int(0.5 * (h + w) * k * abs(math.sin(tilt))) + 12 * k
    s = pygame.Surface((W + 2 * pad, H + 2 * pad), pygame.SRCALPHA)
    cx, b = s.get_width() / 2, H + pad

    def P(x, y):                                           # point relative to the base centre, then leaned
        return _rot([(cx + x, b - y)], cx, b, tilt)[0]

    xl, xa, xb, xr = -W / 2, -W * 0.14, W * 0.16, W / 2
    sh = H * 0.7                                           # height where the point starts
    apex = (W * 0.04, H)
    faces = [([P(xl, 0), P(xa, 0), P(xa, sh), P(xl, sh * 0.94)], (255, 205, 240), (232, 96, 190)),
             ([P(xa, 0), P(xb, 0), P(xb, sh * 1.02), P(xa, sh)], (255, 240, 252), (255, 150, 222)),
             ([P(xb, 0), P(xr, 0), P(xr, sh * 0.94), P(xb, sh * 1.02)], (222, 92, 178), (140, 28, 112)),
             ([P(xl, sh * 0.94), P(xa, sh), P(*apex)], (255, 225, 247), (255, 170, 230)),
             ([P(xa, sh), P(xb, sh * 1.02), P(*apex)], (255, 250, 255), (255, 200, 240)),
             ([P(xb, sh * 1.02), P(xr, sh * 0.94), P(*apex)], (235, 120, 205), (190, 60, 160))]
    for pts, ct, cb in faces:
        fill_grad(s, pts, ct, cb)
    edge = (255, 235, 250)
    for pts, _, _ in faces:
        pygame.draw.polygon(s, edge, pts, max(1, k))                  # bright inner edges
    outer = [P(xl, 0), P(xl, sh * 0.94), P(*apex), P(xr, sh * 0.94), P(xr, 0)]
    pygame.draw.lines(s, (150, 30, 118), False, outer, 3 * k)         # darker outline
    pygame.draw.line(s, (170, 40, 130), P(xl, 0), P(xr, 0), 3 * k)
    # inside of the glass: a glowing core, a few cracks and a darker, richer base - so it looks like real crystal
    inner = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    pygame.draw.polygon(inner, (255, 255, 255, 64), [P(xa + W * 0.03, H * 0.06), P(xb - W * 0.01, H * 0.06),
                                                    P(xb - W * 0.05, sh * 0.96), P(W * 0.03, H * 0.97), P(xa + W * 0.07, sh * 0.96)])
    for i in range(7):                                                 # glow gets stronger towards the bottom
        y0 = i * sh / 7
        pygame.draw.polygon(inner, (255, 90, 200, 14 + i * 5), [P(xl, y0), P(xr, y0), P(xr, y0 + sh / 7 + 2), P(xl, y0 + sh / 7 + 2)])
    for i in range(4):                                                 # thin cracks inside the glass
        x0 = rnd.uniform(xl + W * 0.1, xr - W * 0.1)
        y0 = rnd.uniform(H * 0.1, sh * 0.8)
        pygame.draw.line(inner, (255, 255, 255, 105), P(x0, y0), P(x0 + rnd.uniform(-W * 0.12, W * 0.12), y0 + rnd.uniform(H * 0.07, H * 0.16)), max(1, k))
    s.blit(inner, (0, 0))
    # glassy highlights
    pygame.draw.line(s, (255, 255, 255), P(xl + W * 0.07, H * 0.08), P(xl + W * 0.07, sh * 0.8), max(2, 3 * k))
    pygame.draw.line(s, (255, 255, 255), P(xa + W * 0.06, H * 0.2), P(xa + W * 0.06, sh * 0.55), max(1, k))
    sp = P(xa + W * 0.04, sh * 1.02)
    for r_, c_ in ((5 * k, (255, 255, 255)), (2 * k, (255, 255, 255))):
        pygame.draw.circle(s, c_, (int(sp[0]), int(sp[1])), r_)
    return pygame.transform.smoothscale(s, (s.get_width() // k, s.get_height() // k))


def draw_diamond(surf, cx, top, w, h, t=0.0):
    """A floating pink gem with a flat top (she can stand on it). cx = centre, top = surface she stands on."""
    glow = glow_dot(int(w * 0.95), (255, 140, 220))
    surf.blit(glow, (cx - glow.get_width() // 2, top + h * 0.4 - glow.get_height() // 2))
    tl, tr = (cx - w * 0.3, top), (cx + w * 0.3, top)
    ml, mr = (cx - w / 2, top + h * 0.32), (cx + w / 2, top + h * 0.32)
    tip = (cx, top + h)
    pygame.draw.polygon(surf, (255, 150, 215), [tl, tr, mr, ml])                         # crown
    pygame.draw.polygon(surf, (255, 205, 240), [tl, (cx - w * 0.05, top), (cx - w * 0.2, top + h * 0.32), ml])
    pygame.draw.polygon(surf, (230, 90, 180), [ml, mr, tip])                             # pavilion
    pygame.draw.polygon(surf, (255, 125, 200), [ml, (cx, top + h * 0.32), tip])
    pygame.draw.polygon(surf, (190, 50, 140), [(cx, top + h * 0.32), mr, tip])
    pygame.draw.polygon(surf, (255, 255, 255), [tl, tr, mr, tip, ml], 3)
    pygame.draw.line(surf, (255, 255, 255), ml, mr, 2)
    k = 0.5 + 0.5 * math.sin(t * 4 + cx)
    draw_star(surf, (255, 255, 255), (int(cx - w * 0.2), int(top + h * 0.15)), 4 + 3 * k)
