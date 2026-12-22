# -*- coding: utf-8 -*-
"""World map."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..scene import *


class MapScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.bg = app.screen_img("map%d" % clamp(app.save["unlocked"], 1, 3))
        self.particles = []
        self.new_world = app.just_unlocked          # a world that was just opened -> celebrate it
        app.just_unlocked = 0
        self.celebrate = 0.6 if self.new_world else 0.0
        self.back = Hotspot(circle=(84, 67, 50))
        self.worlds = [Hotspot((56, 155, 339, 412), radius=40),
                       Hotspot((421, 155, 327, 412), radius=40),
                       Hotspot((778, 155, 348, 412), radius=40)]
        self.shake = [0.0, 0.0, 0.0]
        self.puzzle = scale_to_height(app.puzzle, 36)
        self.pill = rounded_panel((176, 50), (255, 245, 252), (255, 205, 232), 25, PINK, 4)
        self.sparkles = Sparkles(GW, 16)
        app.audio.music("menu_music")

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.change("menu")
            return
        if e.type != pygame.MOUSEBUTTONDOWN or e.button != 1:
            return
        m = self.app.mouse
        if self.back.hit(m):
            self.app.audio.play("click")
            self.app.change("menu")
            return
        for i, w in enumerate(self.worlds):
            if w.hit(m):
                if i < self.app.save["unlocked"]:
                    self.app.audio.play("click")
                    cp = self.app.save.checkpoint
                    if cp and cp["world"] == i + 1:             # this world is half played: continue it
                        self.app.resume = True
                        self.app.change("world%d" % (i + 1))
                    else:
                        self.app.story_world = i + 1            # the story first, then the world
                        self.app.change("story")
                else:
                    self.app.audio.play("wrong")
                    self.shake[i] = 0.5
                    self.app.toast("Locked! Finish the world before it first.")

    def update(self, dt):
        super().update(dt)
        self.sparkles.update(dt)
        self.shake = [max(0.0, s - dt) for s in self.shake]
        self.particles = [p for p in self.particles if p.update(dt)]
        if self.celebrate > 0:
            self.celebrate -= dt
            if self.celebrate <= 0:
                w = self.worlds[self.new_world - 1].rect
                cx, cy = w.centerx, w.y + 195
                burst(self.particles, cx, cy, [GOLD, WHITE, PINK_LIGHT, (150, 220, 255)], 70, 420, 1.4, 12, 150)
                self.app.audio.play("magic")
                self.app.toast(("SHAPE CITY" if self.new_world == 2 else "MYSTERY CAVE") + " is open now!")

    def draw(self, surf):
        sx = int(math.sin(self.t * 70) * 6) if any(self.shake) else 0
        surf.blit(self.bg, (sx, 0))
        self.sparkles.draw(surf)
        if self.new_world and self.celebrate <= 0 and self.t < 4:
            w = self.worlds[self.new_world - 1].rect
            r = int(120 + 15 * math.sin(self.t * 6))
            halo = glow_dot(r, (255, 240, 160)).copy()
            halo.set_alpha(int(200 * clamp(4 - self.t, 0, 1)))
            surf.blit(halo, (w.centerx - r, w.y + 195 - r))
        for p in self.particles:
            p.draw(surf)
        m = self.app.mouse
        for i, w in enumerate(self.worlds):
            if w.hit(m) and i < self.app.save["unlocked"]:
                w.draw_hover(surf, self.t)
        if self.back.hit(m):
            self.back.draw_hover(surf, self.t)
        self.draw_progress(surf)

    def draw_progress(self, surf):
        """Stars + best score under every open world, and the puzzle counter in the corner."""
        save = self.app.save
        for i, w in enumerate(self.worlds):
            if i >= save["unlocked"]:
                continue
            n = i + 1
            cx = w.rect.centerx
            draw_stars_row(surf, (cx, 598), save.stars(n), 3, 13, 40, self.t)
            if save.best_score(n):
                draw_text(surf, "BEST %d" % save.best_score(n), 20, (cx, 632), WHITE, PINK_DARK, 3)
        surf.blit(self.pill, (985, 84))
        surf.blit(self.puzzle, (997, 91))
        draw_text(surf, "%d / 9" % save.piece_count(), 28, (1089, 109), PINK_DARK, WHITE, 3)
