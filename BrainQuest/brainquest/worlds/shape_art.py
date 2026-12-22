# -*- coding: utf-8 -*-
"""Drawing helpers for shapes (cubes, polygons) used in world 2."""
from ..settings import *
from ..helpers import *


SHAPE_COLORS = {"Circle": (120, 200, 255), "Triangle": (255, 200, 60), "Square": (255, 105, 180),
                "Rectangle": (110, 220, 150), "Pentagon": (170, 110, 240), "Hexagon": (255, 150, 60),
                "Heptagon": (90, 210, 220), "Octagon": (235, 80, 120), "Cube": (255, 140, 200)}
SHAPE_SIDES = {"Triangle": 3, "Square": 4, "Rectangle": 4, "Pentagon": 5, "Hexagon": 6,
               "Heptagon": 7, "Octagon": 8}


def shade(color, k):
    return tuple(int(clamp(c * k, 0, 255)) for c in color)


def draw_cube(surf, color, x, bottom, size, angle=0.0):
    """A little 3D cube: front square + top + side."""
    d = size * 0.28
    fx, fy = x - size / 2 - d / 2, bottom - size
    front = [(fx, fy), (fx + size, fy), (fx + size, fy + size), (fx, fy + size)]
    top = [(fx, fy), (fx + d, fy - d), (fx + size + d, fy - d), (fx + size, fy)]
    side = [(fx + size, fy), (fx + size + d, fy - d), (fx + size + d, fy + size - d), (fx + size, fy + size)]
    if angle:
        cx, cy = x, bottom - size / 2
        ca, sa = math.cos(angle), math.sin(angle)
        rot = lambda p: (cx + (p[0] - cx) * ca - (p[1] - cy) * sa, cy + (p[0] - cx) * sa + (p[1] - cy) * ca)
        front, top, side = [list(map(rot, q)) for q in (front, top, side)]
    pygame.draw.polygon(surf, shade(color, 1.0), front)
    pygame.draw.polygon(surf, shade(color, 1.25), top)
    pygame.draw.polygon(surf, shade(color, 0.72), side)
    for q in (front, top, side):
        pygame.draw.polygon(surf, WHITE, q, 3)


def shape_points(kind, cx, cy, r, angle=0.0):
    if kind == "Rectangle":
        w, h = r * 1.5, r * 0.95
        pts = [(-w, -h), (w, -h), (w, h), (-w, h)]
    elif kind == "Square":
        pts = [(-r * 0.85, -r * 0.85), (r * 0.85, -r * 0.85), (r * 0.85, r * 0.85), (-r * 0.85, r * 0.85)]
    else:
        n = SHAPE_SIDES[kind]
        start = -math.pi / 2 if n % 2 else -math.pi / 2 + math.pi / n
        pts = [(r * math.cos(start + i * math.tau / n), r * math.sin(start + i * math.tau / n)) for i in range(n)]
        if n == 3:
            pts = [(x, y + r * 0.18) for x, y in pts]
    ca, sa = math.cos(angle), math.sin(angle)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]


def draw_shape(surf, kind, center, r, t=0.0):
    """Big friendly shape for the question panel."""
    cx, cy = center
    col = SHAPE_COLORS.get(kind, PINK)
    surf.blit(glow_dot(int(r * 1.5), (255, 255, 255)), (cx - int(r * 1.5), cy - int(r * 1.5)))
    if kind == "Cube":
        draw_cube(surf, col, cx, cy + r * 0.8, r * 1.4)
        return
    if kind == "Circle":
        pygame.draw.circle(surf, shade(col, 0.7), (cx + 4, cy + 6), r)
        pygame.draw.circle(surf, col, (cx, cy), r)
        pygame.draw.circle(surf, WHITE, (cx, cy), r, 5)
        pygame.draw.circle(surf, (255, 255, 255), (cx - r // 3, cy - r // 3), r // 6)
        return
    pts = shape_points(kind, cx, cy, r)
    pygame.draw.polygon(surf, shade(col, 0.7), [(x + 4, y + 6) for x, y in pts])
    pygame.draw.polygon(surf, col, pts)
    pygame.draw.polygon(surf, WHITE, pts, 5)
    for x, y in pts:                      # corners shine so they are easy to count
        pygame.draw.circle(surf, WHITE, (int(x), int(y)), 6)
        pygame.draw.circle(surf, GOLD, (int(x), int(y)), 4)


