# -*- coding: utf-8 -*-
"""Particles and sparkles."""
from .settings import *
from .helpers import *


# ---------------------------------------------------------------------------
#  PARTICLES
# ---------------------------------------------------------------------------
class Particle:
    def __init__(self, x, y, vx, vy, life, color, size, gravity=0.0):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color, self.size, self.gravity = color, size, gravity

    def update(self, dt):
        self.life -= dt
        self.vy += self.gravity * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        return self.life > 0

    def draw(self, surf, cam_x=0):
        k = max(0.0, self.life / self.max_life)
        r = max(2, int(self.size * (0.4 + 0.6 * k)))
        img = glow_dot(r, self.color)
        if k < 0.66:
            img = img.copy()
            img.set_alpha(int(255 * k * 1.5))
        surf.blit(img, (self.x - cam_x - r, self.y - r))


def burst(lst, x, y, colors, n=30, speed=300, life=0.9, size=10, gravity=200):
    for _ in range(n):
        a = random.uniform(0, math.tau)
        v = random.uniform(speed * 0.3, speed)
        lst.append(Particle(x, y, math.cos(a) * v, math.sin(a) * v - 80,
                            random.uniform(life * 0.6, life), random.choice(colors),
                            random.randint(max(2, size // 2), size), gravity))



class Sparkles:
    """Floating sparkles used on the menu pictures."""

    def __init__(self, w, n=26):
        self.w = w
        self.items = [[random.uniform(0, w), random.uniform(0, GH), random.uniform(10, 30),
                       random.uniform(0, 6.28), random.choice([(255, 240, 150), (255, 200, 240), WHITE])]
                      for _ in range(n)]

    def update(self, dt):
        for it in self.items:
            it[1] -= it[2] * dt
            it[3] += dt * 2
            if it[1] < -10:
                it[0], it[1] = random.uniform(0, self.w), GH + 10

    def draw(self, surf):
        for x, y, _, ph, c in self.items:
            r = int(5 + 3 * math.sin(ph))
            surf.blit(glow_dot(max(2, r), c), (x - r, y - r))


