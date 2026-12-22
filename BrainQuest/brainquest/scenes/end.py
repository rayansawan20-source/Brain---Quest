# -*- coding: utf-8 -*-
"""Win and lose screens."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..scene import *
from ..rules import Rules
from ..texts import LESSONS


class EndScene(Scene):
    image = "win"

    def __init__(self, app):
        super().__init__(app)
        self.bg = app.screen_img(getattr(app.world_cls, self.image.upper() + "_IMG", self.image))
        self.particles = []
        self.buttons = []
        self.music_timer = 3.0

    def update(self, dt):
        super().update(dt)
        self.particles = [p for p in self.particles if p.update(dt)]
        if self.music_timer > 0:
            self.music_timer -= dt
            if self.music_timer <= 0:
                self.app.audio.music("menu_music")

    def draw_buttons(self, surf):
        for b in self.buttons:
            b.draw(surf, self.app.mouse)


class WinScene(EndScene):
    """Result card: score, stars, best, and the puzzle pieces collected so far (x of 9)."""
    image = "win"

    def __init__(self, app):
        super().__init__(app)
        self.world_no = getattr(app.world_cls, "WORLD_NO", 1)
        self.last = self.world_no >= 3
        self.buttons = [Button((GW // 2 - 155, 600), (270, 70), "FINISH" if self.last else "NEXT WORLD", GREEN, 28),
                        Button((GW // 2 + 155, 600), (270, 70), "MENU", PINK, 28)]
        self.confetti = 0.0
        self.flash = 1.0
        self.r = app.last_result
        self.card = rounded_panel((290, 360), (255, 240, 250), (255, 205, 230), 34, WHITE, 5)
        self.card.set_alpha(242)
        self.card2 = rounded_panel((290, 380), (255, 240, 250), (205, 190, 255), 34, WHITE, 5)
        self.card2.set_alpha(242)
        self.puzzle = scale_to_height(app.puzzle, 62)
        self.ghost = self.puzzle.copy()
        self.ghost.fill((90, 60, 90, 110), special_flags=pygame.BLEND_RGBA_MULT)
        self.stars_played = 0

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.buttons[0].hit(self.app.mouse):
                self.app.audio.play("click")
                self.app.change("final" if self.last else "map")
            elif self.buttons[1].hit(self.app.mouse):
                self.app.audio.play("click")
                self.app.change("menu")

    def update(self, dt):
        super().update(dt)
        self.flash = max(0.0, self.flash - dt * 1.5)
        self.confetti -= dt
        if self.confetti <= 0:
            self.confetti = 0.05
            c = random.choice([PINK, GOLD, GREEN, (100, 180, 255), PURPLE, WHITE])
            self.particles.append(Particle(random.uniform(0, GW), -10, random.uniform(-40, 40),
                                           random.uniform(80, 180), 4.5, c, random.randint(5, 9), 20))
        if self.r:                                       # a "pop" for every star that appears
            shown = int(clamp((self.t - 1.6) / 0.35, 0, self.r.stars))
            while self.stars_played < shown:
                self.stars_played += 1
                self.app.audio.play("pop")

    def draw(self, surf):
        surf.blit(self.bg, (0, 0))
        for p in self.particles:
            p.draw(surf)
        self.draw_result(surf)
        self.draw_buttons(surf)
        if self.flash > 0:
            w = pygame.Surface((GW, GH))
            w.fill(WHITE)
            w.set_alpha(int(self.flash * 255))
            surf.blit(w, (0, 0))

    @staticmethod
    def two_lines(text):
        """Cut a sentence into two balanced lines."""
        words = text.split()
        best = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        return [" ".join(words[:best]), " ".join(words[best:])]

    def draw_result(self, surf):
        r = self.r
        if r is None:
            return
        rib = pygame.Rect(0, 0, 470, 62)
        rib.center = (GW // 2, 44)
        pygame.draw.rect(surf, PINK_DARK, rib.move(0, 5), border_radius=31)
        pygame.draw.rect(surf, PINK, rib, border_radius=31)
        pygame.draw.rect(surf, WHITE, rib, 4, border_radius=31)
        draw_text(surf, "WORLD %d COMPLETE!" % self.world_no, 34, rib.center, WHITE, PINK_DARK, 3)
        # --- left card: the score (small and clear, the girl stays free in the middle) -------------
        x, y = 24, 120
        surf.blit(self.card, (x, y))
        k = clamp(self.t / 1.4, 0, 1)
        shown = int(r.total * (1 - (1 - k) ** 3))
        cx = x + self.card.get_width() // 2
        draw_text(surf, "SCORE  -  " + ["EASY", "NORMAL", "HARD"][r.level], 21, (cx, y + 32), PURPLE, None)
        draw_text(surf, str(shown), 62, (cx, y + 90), GOLD, PINK_DARK, 5)
        draw_stars_row(surf, (cx, y + 190), r.stars, 3, 22, 58, self.t, clamp((self.t - 1.6) / 1.1, 0, 1))
        helps = ("no help", "1 help", "2 helps")[min(2, max(0, 3 - r.stars))]
        draw_text(surf, "%d STAR%s  -  %s" % (r.stars, "" if r.stars == 1 else "S", helps), 20, (cx, y + 246), PINK_DARK, None)
        draw_text(surf, "Best combo:  %d in a row" % r.best_streak, 19, (cx, y + 284), PURPLE, None)
        if r.new_best and self.t > 1.5:
            sc = 1.0 + 0.08 * math.sin(self.t * 8)
            badge = text_surface("NEW BEST!", int(28 * sc), WHITE, ORANGE, 4)
            surf.blit(badge, badge.get_rect(center=(cx, y + 326)))
        else:
            draw_text(surf, "BEST:  %d" % self.app.save.best_score(self.world_no), 21, (cx, y + 326), PURPLE, None)
        # --- right card: the puzzle pieces and the lesson of the world ------------------------------
        x2, y2 = GW - 24 - self.card2.get_width(), 120
        surf.blit(self.card2, (x2, y2))
        cx2 = x2 + self.card2.get_width() // 2
        pc = self.app.save.piece_count()
        draw_text(surf, "PUZZLE  %d / 9" % pc, 26, (cx2, y2 + 32), PURPLE, None)
        for i in range(9):
            px = cx2 - 80 + (i % 3) * 80
            py = y2 + 92 + (i // 3) * 64
            mine = (self.world_no - 1) * 3 <= i < self.world_no * 3
            if self.app.save.pieces[i]:
                img = self.puzzle
                if mine:
                    pop = 1 + 0.18 * math.sin(clamp(self.t * 2 - (i % 3) * 0.3, 0, 1) * math.pi)
                    img = pygame.transform.smoothscale(img, (int(img.get_width() * pop), int(img.get_height() * pop)))
                surf.blit(img, img.get_rect(center=(px, py)))
            else:
                surf.blit(self.ghost, self.ghost.get_rect(center=(px, py)))
        pygame.draw.line(surf, (215, 190, 245), (x2 + 28, y2 + 268), (x2 + self.card2.get_width() - 28, y2 + 268), 3)
        draw_text(surf, "WHAT WE LEARNED", 17, (cx2, y2 + 284), PINK_DARK, None)
        for i, ln in enumerate(self.two_lines(LESSONS[self.world_no])):
            draw_text(surf, ln, 19, (cx2, y2 + 312 + i * 24), PURPLE, None)


class LoseScene(EndScene):
    image = "lose"

    def __init__(self, app):
        super().__init__(app)
        self.buttons = [Button((GW // 2 - 155, 600), (270, 70), "TRY AGAIN", PINK, 28),
                        Button((GW // 2 + 155, 600), (270, 70), "MENU", PURPLE, 28)]
        self.rain = 0.0

    def event(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.buttons[0].hit(self.app.mouse):
                self.app.audio.play("click")
                self.app.save.checkpoint = None            # TRY AGAIN = the world from the start
                self.app.change(self.app.world_cls)
            elif self.buttons[1].hit(self.app.mouse):
                self.app.audio.play("click")
                self.app.change("menu")
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_SPACE):
            self.app.save.checkpoint = None
            self.app.change(self.app.world_cls)

    def update(self, dt):
        super().update(dt)
        self.rain -= dt
        if self.rain <= 0:
            self.rain = 0.12
            self.particles.append(Particle(random.uniform(0, GW), random.uniform(0, GH), 0,
                                           random.uniform(-30, -10), 2.5, (210, 200, 255), 5))

    def draw(self, surf):
        surf.blit(self.bg, (0, 0))
        for p in self.particles:
            p.draw(surf)
        self.draw_buttons(surf)


