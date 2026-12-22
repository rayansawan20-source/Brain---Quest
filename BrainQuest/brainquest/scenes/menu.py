# -*- coding: utf-8 -*-
"""Main menu."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..scene import *
from ..rules import Rules


class MenuScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.bg = app.screen_img("menu")
        self.back = Hotspot(circle=(81, 63, 47))
        self.board = Hotspot(circle=(190, 63, 40))      # trophy button: top scores
        x, w = 684, 340
        self.spots = {
            "play": Hotspot((x, 116, w, 91), radius=45),
            "continue": Hotspot((x, 221, w, 88), radius=44),
            "how": Hotspot((x, 323, w, 87), radius=44),
            "settings": Hotspot((x, 421, w, 88), radius=44),
            "exit": Hotspot((x, 519, w, 84), radius=42),
        }
        self.overlay = None
        self.close_btn = Button((GW // 2, 545), (200, 60), "BACK", PURPLE, 26)
        self.music_btn = Button((GW // 2, 262), (360, 62), "", PINK, 26)
        self.sfx_btn = Button((GW // 2, 340), (360, 62), "", GREEN, 26)
        self.level_btn = Button((GW // 2, 418), (360, 62), "", ORANGE, 26)
        self.level_cols = [(90, 200, 110), ORANGE, (230, 70, 70)]
        self.sparkles = Sparkles(GW, 18)
        app.audio.music("menu_music")

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            if self.overlay:
                self.overlay = None
            else:
                self.app.change("start")
            return
        if e.type != pygame.MOUSEBUTTONDOWN or e.button != 1:
            return
        m, a = self.app.mouse, self.app.audio
        if self.overlay:
            if self.close_btn.hit(m):
                a.play("click")
                self.overlay = None
            elif self.overlay == "settings" and self.music_btn.hit(m):
                a.toggle_music()
                a.play("click")
            elif self.overlay == "settings" and self.level_btn.hit(m):
                sv = self.app.save
                sv.difficulty = (sv.difficulty + 1) % 3
                Rules.set(sv.difficulty)
                sv.save()
                a.play("click")
            elif self.overlay == "settings" and self.sfx_btn.hit(m):
                a.sfx_on = not a.sfx_on
                a.play("click")
            return
        if self.back.hit(m):
            a.play("click")
            self.app.change("start")
        elif self.board.hit(m):
            a.play("click")
            self.app.change("board")
        elif self.spots["play"].hit(m):
            a.play("click")
            self.app.save.new_game()                 # PLAY = new game: only world 1 open, no pieces
            self.app.write_save()
            self.app.change("map")
        elif self.spots["continue"].hit(m):
            a.play("click")
            cp = self.app.save.checkpoint
            if cp:                                   # a half-played world: go straight back into it
                self.app.resume = True
                self.app.change("world%d" % cp["world"])
            else:
                self.app.change("map")
        elif self.spots["how"].hit(m):
            a.play("click")
            self.overlay = "how"
        elif self.spots["settings"].hit(m):
            a.play("click")
            self.overlay = "settings"
        elif self.spots["exit"].hit(m):
            a.play("click")
            self.app.running = False

    def update(self, dt):
        super().update(dt)
        self.sparkles.update(dt)

    def draw(self, surf):
        surf.blit(self.bg, (0, 0))
        self.sparkles.draw(surf)
        m = self.app.mouse
        cx, cy, r = self.board.circle
        pygame.draw.circle(surf, PINK_DARK, (cx, cy + 4), r)
        pygame.draw.circle(surf, PINK, (cx, cy), r)
        pygame.draw.circle(surf, WHITE, (cx, cy), r, 4)
        trophy(surf, (cx, cy), 40)
        draw_text(surf, "TOP SCORES", 16, (cx, cy + r + 16), WHITE, PINK_DARK, 3)
        if not self.overlay:
            for s in list(self.spots.values()) + [self.back, self.board]:
                if s.hit(m):
                    s.draw_hover(surf, self.t)
            return
        dim = pygame.Surface((GW, GH), pygame.SRCALPHA)
        dim.fill((60, 0, 50, 140))
        surf.blit(dim, (0, 0))
        panel = rounded_panel((660, 500), (255, 222, 238), (255, 150, 200), 36)
        surf.blit(panel, (GW // 2 - 330, 90))
        if self.overlay == "how":
            draw_text(surf, "HOW TO PLAY", 42, (GW // 2, 145))
            lines = ["Walk with  LEFT / RIGHT  (or A / D)",
                     "SPACE to jump - hold it to jump higher",
                     "Walk up to an obstacle to get a question",
                     "Right answer = a puzzle piece + points!",
                     "Fast answers and combos give more points",
                     "Wrong answer or no time = try again",
                     "Collect all 9 pieces to build the picture!"]
            for i, ln in enumerate(lines):
                draw_text(surf, ln, 23, (GW // 2, 210 + i * 40), (120, 30, 90), None)
        else:
            draw_text(surf, "SETTINGS", 42, (GW // 2, 170))
            a = self.app.audio
            self.music_btn.text = "MUSIC: " + ("ON" if a.music_on else "OFF")
            self.sfx_btn.text = "SOUNDS: " + ("ON" if a.sfx_on else "OFF")
            Rules.set(self.app.save.difficulty)
            self.level_btn.text = "LEVEL: " + Rules.name()
            self.level_btn.color = self.level_cols[Rules.level]
            self.music_btn.draw(surf, m)
            self.sfx_btn.draw(surf, m)
            self.level_btn.draw(surf, m)
            hint = ["30 seconds for each question", "30 seconds for each question",
                    "30 seconds for each question + 1.5x points"][Rules.level]
            draw_text(surf, hint, 20, (GW // 2, 462), (120, 30, 90), None)
            more = ["EASY: easy questions.", "NORMAL: medium questions.",
                    "HARD: hard questions and more points!"][Rules.level]
            draw_text(surf, more, 17, (GW // 2, 486), (150, 70, 130), None)
            draw_text(surf, "The TOP 5 board shows the level of each game: E / N / H.", 16, (GW // 2, 508), (150, 70, 130), None)
            draw_text(surf, "Stars: each helper you use takes away 1 star.", 16, (GW // 2, 528), (150, 70, 130), None)
        self.close_btn.draw(surf, m)


