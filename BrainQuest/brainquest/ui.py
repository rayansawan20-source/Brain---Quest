# -*- coding: utf-8 -*-
"""Buttons and clickable hotspots."""
from .settings import *
from .helpers import *
from .effects import *


# ---------------------------------------------------------------------------
#  UI WIDGETS
# ---------------------------------------------------------------------------
class Hotspot:
    """Invisible clickable area over a button painted on a picture."""

    def __init__(self, rect=None, circle=None, radius=18):
        self.rect = pygame.Rect(rect) if rect else None
        self.circle = circle
        self.radius = radius

    def hit(self, pos):
        if pos is None:
            return False
        if self.circle:
            cx, cy, r = self.circle
            return (pos[0] - cx) ** 2 + (pos[1] - cy) ** 2 <= r * r
        return self.rect.collidepoint(pos)

    def draw_hover(self, surf, t):
        a = int(55 + 30 * math.sin(t * 6))
        if self.circle:
            cx, cy, r = self.circle
            s = pygame.Surface((r * 2 + 12, r * 2 + 12), pygame.SRCALPHA)
            pygame.draw.circle(s, (255, 255, 255, a), (r + 6, r + 6), r + 4)
            pygame.draw.circle(s, (255, 255, 255, 220), (r + 6, r + 6), r + 5, 3)
            surf.blit(s, (cx - r - 6, cy - r - 6))
        else:
            r = self.rect.inflate(10, 10)
            s = pygame.Surface(r.size, pygame.SRCALPHA)
            pygame.draw.rect(s, (255, 255, 255, a), s.get_rect(), border_radius=self.radius)
            pygame.draw.rect(s, (255, 255, 255, 230), s.get_rect(), 3, border_radius=self.radius)
            surf.blit(s, r.topleft)


class Button:
    """A drawn candy-style button."""

    def __init__(self, center, size, text, color=PINK, text_size=30):
        self.rect = pygame.Rect(0, 0, *size)
        self.rect.center = center
        self.text, self.color, self.text_size = text, color, text_size
        self.shake = 0.0
        self.flash = None
        self._cache = {}

    def _surface(self, color):
        if color not in self._cache:
            top = tuple(min(255, c + 60) for c in color)
            bot = tuple(max(0, c - 30) for c in color)
            self._cache[color] = rounded_panel(self.rect.size, top, bot, radius=self.rect.h // 2, bw=4)
        return self._cache[color]

    def hit(self, pos):
        return pos is not None and self.rect.collidepoint(pos)

    def update(self, dt):
        self.shake = max(0.0, self.shake - dt)

    def draw(self, surf, mouse, hover_ok=True):
        hover = hover_ok and self.hit(mouse)
        color = self.flash or self.color
        r = self.rect.copy()
        if self.shake > 0:
            r.x += int(math.sin(self.shake * 60) * 8)
        shadow = pygame.Surface(r.size, pygame.SRCALPHA)
        pygame.draw.rect(shadow, (120, 0, 60, 70), shadow.get_rect(), border_radius=r.h // 2)
        surf.blit(shadow, (r.x + 4, r.y + 6))
        img = self._surface(color)
        if hover or self.flash:
            img = pygame.transform.smoothscale(img, (int(r.w * 1.06), int(r.h * 1.06)))
            r = img.get_rect(center=r.center)
            r.y -= 2
        surf.blit(img, r)
        gloss = pygame.Surface((r.w - 24, r.h // 3), pygame.SRCALPHA)
        pygame.draw.rect(gloss, (255, 255, 255, 70), gloss.get_rect(), border_radius=r.h // 6)
        surf.blit(gloss, (r.x + 12, r.y + 6))
        dark = tuple(max(0, c - 90) for c in color)
        draw_text(surf, self.text, self.text_size, r.center, WHITE, dark, 3)
        return r


