# -*- coding: utf-8 -*-
"""Things that live inside a level: the glowing ? and the girl."""
from .settings import *
from .helpers import *
from .effects import *


class QuestionMark:
    def __init__(self, x, top, index):
        self.x = x
        self.y = top - 88            # floats above the wall / bridge
        self.index = index
        self.state = "active"        # active -> vanish -> gone
        self.timer = 0.0
        self.gate_x = x + 40         # the girl cannot pass this x before solving
        self.phase = random.uniform(0, 6)

    @property
    def active(self):
        return self.state == "active"

    def touches(self, girl):
        top = girl.y - 150
        return abs(girl.x - self.x) < 55 and top < self.y + 42 and girl.y > self.y - 42

    def update(self, dt, particles):
        self.timer += dt
        self.phase += dt
        if self.state == "active" and random.random() < dt * 8:
            a = random.uniform(0, math.tau)
            particles.append(Particle(self.x + math.cos(a) * 40, self.y + math.sin(a) * 45,
                                      random.uniform(-20, 20), random.uniform(-50, -20), 1.0,
                                      random.choice([GOLD, (255, 250, 180), WHITE]), 6))
        if self.state == "vanish" and self.timer > 0.6:
            self.state = "gone"

    def vanish(self, particles):
        self.state = "vanish"
        self.timer = 0.0
        burst(particles, self.x, self.y, [GOLD, (255, 250, 190), WHITE, PINK_LIGHT], 60, 420, 1.1, 13, 150)

    def draw(self, surf, cam):
        if self.state == "gone":
            return
        x = self.x - cam
        y = self.y + math.sin(self.phase * 2.5) * 8
        scale = 1.0 + 0.06 * math.sin(self.phase * 5)
        alpha = 255
        if self.state == "vanish":
            k = min(1.0, self.timer / 0.6)
            scale *= 1 + k * 0.8
            alpha = int(255 * (1 - k))
        gr = int(62 * scale)
        halo = glow_dot(gr, (255, 225, 80))
        if alpha < 255:
            halo = halo.copy()
            halo.set_alpha(alpha)
        surf.blit(halo, (x - gr, y - gr))
        q = text_surface("?", 74, (255, 230, 40), ORANGE, 5)
        if scale != 1.0:
            q = pygame.transform.smoothscale(q, (int(q.get_width() * scale), int(q.get_height() * scale)))
        if alpha < 255:
            q = q.copy()
            q.set_alpha(alpha)
        surf.blit(q, q.get_rect(center=(int(x), int(y))))
        if self.state == "active":
            for i in range(3):
                a = self.phase * 2 + i * math.tau / 3
                draw_star(surf, (255, 250, 200), (x + math.cos(a) * 46, y + math.sin(a) * 30), 6, a)




class Girl:
    WALK = [4, 5, 6, 7, 8, 9]
    BLINK = 28                       # girl_28.png = standing with closed eyes
    IDLE_FRAMES = 12                 # idle_00..11.png (hair moving) and blink_00..11.png

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.vx = self.vy = 0.0
        self.on_ground = True
        self.coyote = 0.0
        self.facing = 1
        self.anim = 0.0
        self.land_timer = 0.0
        self.action = None           # "cast", "hurt", "happy", "sad"
        self.spin = 0.0              # degrees, when she is knocked over

    def frame_index(self):
        if self.action == "cast":
            return 22
        if self.action == "hurt":
            return 18
        if self.action == "sad":
            return 16
        if self.action == "happy":
            return 19 if int(self.anim * 4) % 2 == 0 else 21
        if not self.on_ground:
            return 10 if self.vy < 0 else 9
        if self.land_timer > 0:
            return 11
        if abs(self.vx) > 30:
            fps = 16 if abs(self.vx) > WALK_SPEED + 5 else 11
            return self.WALK[int(self.anim * fps) % len(self.WALK)]
        k = int(self.anim * 5) % self.IDLE_FRAMES                   # standing: her hair and her breathing move all the time
        t = self.anim
        blink = (t % 2.1) < 0.15 or 0.30 < (t % 6.3) < 0.43             # she blinks about every 2 seconds, sometimes twice in a row
        return 200 + k if blink else 100 + k


