# -*- coding: utf-8 -*-
"""The guardian: a big character who stands in front of the exit of every world, facing the girl.
It stands on the ground (a small shadow under its feet), breathes very slightly,
and when you solve its puzzle it fades away."""
from .settings import *
from .helpers import *

HEIGHT = {1: 205, 2: 210, 3: 205}      # a little taller than the girl (she is about 146 px)


class Guardian:
    def __init__(self, world_no, x, ground_y):
        self.x, self.ground_y = x, ground_y
        img = load_image("bosses", "boss%d.png" % world_no)
        h = HEIGHT.get(world_no, 205)
        self.frames = [scale_to_height(img, h + i) for i in range(0, 5)]       # tiny size changes = breathing
        self.shadow = None
        self.t = random.uniform(0, 6)
        self.appear = 0.0            # 0 -> 1 when it shows up
        self.fade = 0.0              # 0 -> 1 when you beat it

    def update(self, dt, particles, active, beaten):
        self.t += dt
        if active:
            self.appear = min(1.0, self.appear + dt / 0.8)
        if beaten:
            self.fade = min(1.0, self.fade + dt / 1.0)

    def visible(self):
        return self.appear > 0 and self.fade < 1

    def draw(self, surf, cam):
        if not self.visible():
            return
        sx = int(self.x - cam)
        if not -250 < sx < GW + 250:
            return
        alpha = self.appear * (1 - self.fade)
        img = self.frames[int((math.sin(self.t * 1.6) + 1) / 2 * 4.99)]
        if self.shadow is None:                               # a soft shadow right under the feet
            w = int(self.frames[0].get_width() * 0.62)
            self.shadow = pygame.Surface((w, 22), pygame.SRCALPHA)
            pygame.draw.ellipse(self.shadow, (0, 0, 0, 120), self.shadow.get_rect())
            pygame.draw.ellipse(self.shadow, (0, 0, 0, 70), self.shadow.get_rect().inflate(-w // 3, -8))
        sh = self.shadow
        if alpha < 0.99:
            sh = sh.copy()
            sh.set_alpha(int(255 * alpha))
        surf.blit(sh, sh.get_rect(center=(sx, self.ground_y + 2)))
        pic = img if alpha >= 0.99 else img.copy()
        if alpha < 0.99:
            pic.set_alpha(int(255 * alpha))
        surf.blit(pic, pic.get_rect(midbottom=(sx, self.ground_y + 6 - int(self.fade * 30))))
