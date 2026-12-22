# -*- coding: utf-8 -*-
"""A short story before every world: the girl tells you why she is going there."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..scene import *
from ..texts import STORIES, TITLES

WORLD_PICTURES = {1: "world1.jpg", 2: "world2.jpg", 3: "world3.jpg"}


class StoryScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.no = max(1, min(3, getattr(app, "story_world", 1)))
        self.bg = app.world_img(WORLD_PICTURES[self.no])
        self.lines = STORIES[self.no]
        self.total = sum(len(ln) for ln in self.lines)
        self.shown = 0.0
        self.open_eyes, self.closed_eyes = app.story_frames()
        self.bubble = rounded_panel((700, 330), (255, 246, 252), (255, 214, 236), 36, WHITE, 6)
        self.button = Button((GW - 190, GH - 62), (300, 66), "NEXT", GREEN, 30)
        self.sparkles = Sparkles(GW, 14)
        app.audio.music("menu_music")

    def finished(self):
        return self.shown >= self.total

    def go(self):
        if not self.finished():                       # first click: show all the text
            self.shown = self.total
            return
        self.app.audio.play("click")
        self.app.change("world%d" % self.no)

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.go()
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.go()
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.change("map")

    def update(self, dt):
        super().update(dt)
        self.sparkles.update(dt)
        if not self.finished():
            before = int(self.shown)
            self.shown = min(self.total, self.shown + 38 * dt)
            if int(self.shown) // 6 != before // 6:
                self.app.audio.play("tick")

    def draw(self, surf):
        surf.blit(self.bg, (0, 0), area=pygame.Rect(0, 0, GW, GH))
        self.sparkles.draw(surf)
        # title
        rib = pygame.Rect(0, 0, 640, 62)
        rib.center = (GW // 2, 44)
        pygame.draw.rect(surf, PINK_DARK, rib.move(0, 5), border_radius=31)
        pygame.draw.rect(surf, PINK, rib, border_radius=31)
        pygame.draw.rect(surf, WHITE, rib, 4, border_radius=31)
        draw_text(surf, TITLES[self.no], 30, rib.center, WHITE, PINK_DARK, 3)
        # the girl, standing and breathing
        k = int(self.t * 5) % 12
        blink = (self.t % 2.1) < 0.15 or 0.30 < (self.t % 6.3) < 0.43
        img = (self.closed_eyes if blink else self.open_eyes)[k]
        surf.blit(img, img.get_rect(midbottom=(230, GH - 12)))
        # speech bubble
        bx, by = 440, 120
        surf.blit(self.bubble, (bx, by))
        pygame.draw.polygon(surf, (255, 232, 244), [(bx + 6, by + 230), (bx - 60, by + 280), (bx + 40, by + 270)])
        left = int(self.shown)
        y = by + 52
        for ln in self.lines:
            part = ln[:max(0, left)]
            left -= len(ln)
            if part:
                draw_text(surf, part, 27, (bx + 350, y), (120, 30, 90), None)
            y += 44
        self.button.text = "START" if self.finished() else "NEXT"
        self.button.draw(surf, self.app.mouse)
