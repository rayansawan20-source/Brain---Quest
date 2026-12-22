# -*- coding: utf-8 -*-
"""Start screen."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..scene import *


class StartScene(Scene):

    def __init__(self, app):
        super().__init__(app)
        self.bg = app.screen_img("start")
        self.start = Hotspot((630, 479, 324, 106), radius=53)
        self.sparkles = Sparkles(GW)
        app.audio.music("menu_music")

    def event(self, e):
        if (e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.start.hit(self.app.mouse)) or \
                (e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE)):
            self.app.audio.play("click")
            self.app.change("menu")

    def update(self, dt):
        super().update(dt)
        self.sparkles.update(dt)

    def draw(self, surf):
        surf.blit(self.bg, (0, 0))
        self.sparkles.draw(surf)
        p = (math.sin(self.t * 3) + 1) / 2
        g = pygame.Surface((344, 126), pygame.SRCALPHA)
        pygame.draw.rect(g, (255, 255, 255, int(40 + 60 * p)), g.get_rect(), 4, border_radius=63)
        surf.blit(g, (620, 469))
        if self.start.hit(self.app.mouse):
            self.start.draw_hover(surf, self.t)


