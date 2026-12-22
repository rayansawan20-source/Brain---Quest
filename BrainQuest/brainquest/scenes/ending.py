# -*- coding: utf-8 -*-
"""THE END: after the picture is built, the girl tells what it means - the goal of the whole journey."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..scene import *
from ..texts import ENDINGS


class EndingScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        info = getattr(app, "ending_info", None) or {"stem": "map", "stars": 0, "rank": "YOUNG ADVENTURER", "total": 0}
        self.info = info
        self.lines, self.moral = ENDINGS.get(info["stem"], ENDINGS["map"])
        self.total = sum(len(ln) for ln in self.lines)
        self.shown = 0.0
        self.open_eyes, self.closed_eyes = app.story_frames()
        self.bg = app.world_img("world1.jpg")
        self.bubble = rounded_panel((700, 300), (255, 246, 252), (255, 214, 236), 36, WHITE, 6)
        self.sparkles = Sparkles(GW, 30)
        self.particles = []
        self.confetti = 0.0
        self.buttons = [Button((GW // 2 - 300, 616), (250, 62), "TOP SCORES", PURPLE, 24),
                        Button((GW // 2, 616), (250, 62), "PLAY AGAIN", GREEN, 24),
                        Button((GW // 2 + 300, 616), (250, 62), "MENU", PINK, 24)]
        app.audio.music("menu_music")

    def finished(self):
        return self.shown >= self.total

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.finished():                       # the first click shows all the text
                self.shown = self.total
                return
            m, a = self.app.mouse, self.app.audio
            if self.buttons[0].hit(m):
                a.play("click")
                self.app.change("board")
            elif self.buttons[1].hit(m):
                a.play("click")
                self.app.save.new_game()
                self.app.save.save()
                self.app.change("map")
            elif self.buttons[2].hit(m):
                a.play("click")
                self.app.change("menu")

    def update(self, dt):
        super().update(dt)
        self.sparkles.update(dt)
        self.shown = min(self.total, self.shown + 30 * dt)
        self.particles = [p for p in self.particles if p.update(dt)]
        self.confetti -= dt
        if self.confetti <= 0 and self.finished():
            self.confetti = 0.08
            c = random.choice([PINK, GOLD, GREEN, (100, 180, 255), PURPLE, WHITE])
            self.particles.append(Particle(random.uniform(0, GW), -10, random.uniform(-40, 40),
                                           random.uniform(80, 170), 4.5, c, random.randint(5, 9), 20))

    def draw(self, surf):
        surf.blit(self.bg, (0, 0), area=pygame.Rect(0, 0, GW, GH))
        veil = pygame.Surface((GW, GH), pygame.SRCALPHA)
        veil.fill((255, 235, 250, 70))
        surf.blit(veil, (0, 0))
        self.sparkles.draw(surf)
        for p in self.particles:
            p.draw(surf)
        rib = pygame.Rect(0, 0, 420, 62)
        rib.center = (GW // 2, 44)
        pygame.draw.rect(surf, PINK_DARK, rib.move(0, 5), border_radius=31)
        pygame.draw.rect(surf, PINK, rib, border_radius=31)
        pygame.draw.rect(surf, WHITE, rib, 4, border_radius=31)
        draw_text(surf, "THE END", 36, rib.center, WHITE, PINK_DARK, 3)
        k = int(self.t * 5) % 12                              # the girl: standing, hair moving, blinking
        blink = (self.t % 2.1) < 0.15 or 0.30 < (self.t % 6.3) < 0.43
        img = (self.closed_eyes if blink else self.open_eyes)[k]
        surf.blit(img, img.get_rect(midbottom=(230, GH - 80)))
        bx, by = 440, 100
        surf.blit(self.bubble, (bx, by))
        pygame.draw.polygon(surf, (255, 232, 244), [(bx + 6, by + 200), (bx - 60, by + 250), (bx + 40, by + 240)])
        left = int(self.shown)
        y = by + 48
        for ln in self.lines:
            part = ln[:max(0, left)]
            left -= len(ln)
            if part:
                draw_text(surf, part, 27, (bx + 350, y), (120, 30, 90), None)
            y += 42
        if self.finished():
            pill = pygame.Rect(0, 0, 700, 54)
            pill.center = (bx + 350, by + 340)
            pygame.draw.rect(surf, (255, 250, 235), pill, border_radius=27)
            pygame.draw.rect(surf, GOLD, pill, 4, border_radius=27)
            draw_text(surf, self.moral, 26, pill.center, (170, 70, 20), None)
            line = "%d / 9 STARS   -   %s   -   %d POINTS" % (self.info["stars"], self.info["rank"], self.info["total"])
            draw_text(surf, line, 22, (bx + 350, by + 400), WHITE, PINK_DARK, 3)
            for b in self.buttons:
                b.draw(surf, self.app.mouse)
        else:
            draw_text(surf, "click to continue", 20, (GW // 2, GH - 40), WHITE, PINK_DARK, 3)
