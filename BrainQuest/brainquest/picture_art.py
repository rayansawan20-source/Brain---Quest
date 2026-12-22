# -*- coding: utf-8 -*-
"""Pictures for the picture questions (stars to count, a colour to name)."""
from .settings import *
from .helpers import *
from .worlds.shape_art import draw_shape


def draw_picture(surf, picture, center, t=0.0):
    kind, data = picture
    cx, cy = center
    if kind in ("shapes", "pattern"):                       # a row of shapes; numbered, or with a ? to fill
        n = len(data)
        gap = 108 if n <= 5 else 98
        for i, name in enumerate(data):
            x = cx + (i - (n - 1) / 2) * gap
            if name is None:
                pygame.draw.circle(surf, WHITE, (int(x), int(cy - 14)), 30, 5)
                draw_text(surf, "?", 50, (x, cy - 12), GOLD, PINK_DARK, 4)
            else:
                draw_shape(surf, name, (int(x), int(cy - 14)), 26, t)
                if kind == "shapes":
                    draw_text(surf, str(i + 1), 30, (x, cy + 38), WHITE, PINK_DARK, 3)
        return
    if kind == "stars":
        n = data
        gap = 70 if n <= 5 else 58
        for i in range(n):
            x = cx + (i - (n - 1) / 2) * gap
            y = cy + math.sin(t * 3 + i) * 4
            draw_star(surf, (255, 190, 40), (x, y + 3), 32, 0.0)
            draw_star(surf, GOLD, (x, y), 29, math.sin(t * 2 + i) * 0.1)
    else:
        r = 52
        surf.blit(glow_dot(int(r * 1.6), (255, 255, 255)), (cx - int(r * 1.6), cy - int(r * 1.6)))
        pygame.draw.circle(surf, WHITE, (cx, cy), r + 6)
        pygame.draw.circle(surf, data, (cx, cy), r)
        pygame.draw.ellipse(surf, tuple(min(255, c + 80) for c in data), (cx - r * 0.55, cy - r * 0.7, r * 0.7, r * 0.4))
