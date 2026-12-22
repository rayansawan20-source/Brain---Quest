# -*- coding: utf-8 -*-
"""Small helpers: images, fonts, text and drawing shortcuts."""
from .settings import *


# ---------------------------------------------------------------------------
#  HELPERS
# ---------------------------------------------------------------------------
def load_image(*parts, alpha=True):
    img = pygame.image.load(os.path.join(IMG, *parts))
    return img.convert_alpha() if alpha else img.convert()


def scale_to_height(img, h):
    w = max(1, int(img.get_width() * h / img.get_height()))
    return pygame.transform.smoothscale(img, (w, max(1, int(h))))


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def approach(v, target, step):
    if v < target:
        return min(target, v + step)
    return max(target, v - step)


_font_cache = {}


def font(size):
    if size not in _font_cache:
        try:
            f = pygame.font.SysFont("comicsansms,arialroundedmtbold,verdana,arial", size, bold=True)
        except Exception:
            f = pygame.font.Font(None, int(size * 1.3))
        _font_cache[size] = f
    return _font_cache[size]


_text_cache = {}


def text_surface(text, size, color=WHITE, outline=PINK_DARK, ow=3):
    key = (text, size, color, outline, ow)
    if len(_text_cache) > 600:
        _text_cache.clear()
    if key in _text_cache:
        return _text_cache[key]
    f = font(size)
    base = f.render(text, True, color)
    if outline is None:
        _text_cache[key] = base
        return base
    out = f.render(text, True, outline)
    surf = pygame.Surface((base.get_width() + ow * 2, base.get_height() + ow * 2), pygame.SRCALPHA)
    for dx in range(-ow, ow + 1):
        for dy in range(-ow, ow + 1):
            if dx * dx + dy * dy <= ow * ow + 1:
                surf.blit(out, (dx + ow, dy + ow))
    surf.blit(base, (ow, ow))
    _text_cache[key] = surf
    return surf


def draw_text(surf, text, size, center, color=WHITE, outline=PINK_DARK, ow=3, alpha=255):
    t = text_surface(text, size, color, outline, ow)
    if alpha < 255:
        t = t.copy()
        t.set_alpha(alpha)
    r = t.get_rect(center=(int(center[0]), int(center[1])))
    surf.blit(t, r)
    return r


def vertical_gradient(size, top, bottom):
    g = pygame.Surface((1, 2))
    g.set_at((0, 0), top)
    g.set_at((0, 1), bottom)
    return pygame.transform.smoothscale(g, size)


_glow_cache = {}


def glow_dot(radius, color):
    key = (radius, color)
    if key not in _glow_cache:
        s = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
        for r in range(radius, 0, -1):
            a = int(255 * (1 - r / radius) ** 2)
            pygame.draw.circle(s, (*color, a), (radius, radius), r)
        _glow_cache[key] = s
    return _glow_cache[key]


def rounded_panel(size, top, bottom, radius=28, border=WHITE, bw=5):
    w, h = size
    surf = pygame.Surface(size, pygame.SRCALPHA)
    grad = vertical_gradient(size, top, bottom).convert_alpha()
    mask = pygame.Surface(size, pygame.SRCALPHA)
    pygame.draw.rect(mask, (255, 255, 255, 255), (0, 0, w, h), border_radius=radius)
    grad.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
    surf.blit(grad, (0, 0))
    if bw:
        pygame.draw.rect(surf, border, (0, 0, w, h), bw, border_radius=radius)
    return surf


def draw_star(surf, color, center, r, rot=0.0):
    cx, cy = center
    pts = []
    for i in range(10):
        a = rot + i * math.pi / 5 - math.pi / 2
        rr = r if i % 2 == 0 else r * 0.45
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    pygame.draw.polygon(surf, color, pts)


def draw_heart(surf, color, center, r):
    cx, cy = center
    pygame.draw.circle(surf, color, (int(cx - r * 0.5), int(cy - r * 0.2)), int(r * 0.55))
    pygame.draw.circle(surf, color, (int(cx + r * 0.5), int(cy - r * 0.2)), int(r * 0.55))
    pygame.draw.polygon(surf, color, [(cx - r * 1.02, cy), (cx + r * 1.02, cy), (cx, cy + r * 1.05)])



def draw_stars_row(surf, center, filled, total=3, r=24, gap=62, t=0.0, anim=1.0):
    """A row of stars; the first `filled` are gold, the rest are grey outlines."""
    cx, cy = center
    for i in range(total):
        x = cx + (i - (total - 1) / 2) * gap
        if i < filled:
            k = clamp(anim * total - i, 0, 1)             # pop in one after another
            if k > 0:
                draw_star(surf, (255, 190, 40), (x, cy + 2), (r + 4) * (0.6 + 0.4 * k), 0.0)
                draw_star(surf, GOLD, (x, cy), (r + 2) * (0.6 + 0.4 * k), math.sin(t * 3 + i) * 0.06)
        else:
            draw_star(surf, (150, 120, 150), (x, cy), r, 0.0)
            draw_star(surf, (225, 205, 225), (x, cy), r - 4, 0.0)


def trophy(surf, center, size, color=GOLD):
    """A small cup drawn with shapes (used by the top-scores button)."""
    cx, cy = center
    s = size / 40.0
    dark = (200, 140, 20)
    pygame.draw.polygon(surf, color, [(cx - 16 * s, cy - 18 * s), (cx + 16 * s, cy - 18 * s),
                                      (cx + 12 * s, cy + 4 * s), (cx + 5 * s, cy + 11 * s),
                                      (cx - 5 * s, cy + 11 * s), (cx - 12 * s, cy + 4 * s)])
    pygame.draw.circle(surf, color, (int(cx - 18 * s), int(cy - 8 * s)), int(8 * s), max(2, int(3 * s)))
    pygame.draw.circle(surf, color, (int(cx + 18 * s), int(cy - 8 * s)), int(8 * s), max(2, int(3 * s)))
    pygame.draw.rect(surf, dark, (cx - 4 * s, cy + 10 * s, 8 * s, 8 * s))
    pygame.draw.rect(surf, color, (cx - 12 * s, cy + 17 * s, 24 * s, 6 * s), border_radius=3)
    draw_star(surf, WHITE, (cx, cy - 6 * s), 6 * s)
