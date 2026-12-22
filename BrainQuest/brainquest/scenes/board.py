# -*- coding: utf-8 -*-
"""Top-scores screen: the best 5 games, the best result of every world and the puzzle."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..scene import *
from ..progress import BOARD_SIZE
from .. import achievements


class BoardScene(Scene):
    MEDALS = [(255, 205, 40), (200, 205, 215), (214, 140, 80), (255, 170, 215), (255, 170, 215)]

    def __init__(self, app):
        super().__init__(app)
        self.bg = app.screen_img("menu")
        self.panel = rounded_panel((700, 540), (255, 243, 250), (255, 214, 236), 44, WHITE, 6)
        self.back = Button((GW // 2 - 140, 618), (230, 60), "BACK", PURPLE, 26)
        self.swap = Button((GW // 2 + 140, 618), (230, 60), "BADGES", ORANGE, 26)
        self.tab = 0                                      # 0 = scores, 1 = badges
        self.sparkles = Sparkles(GW, 14)
        self.mine = getattr(app, "highlight", None)        # (name, score) just added to the board
        app.audio.music("menu_music")

    def event(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_ESCAPE, pygame.K_RETURN):
            self.go_back()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.back.hit(self.app.mouse):
            self.app.audio.play("click")
            self.go_back()
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.swap.hit(self.app.mouse):
            self.app.audio.play("click")
            self.tab = 1 - self.tab
            self.swap.text = "SCORES" if self.tab else "BADGES"

    def go_back(self):
        self.app.highlight = None
        self.app.change("menu")

    def update(self, dt):
        super().update(dt)
        self.sparkles.update(dt)

    def draw(self, surf):
        surf.blit(self.bg, (0, 0))
        dim = pygame.Surface((GW, GH), pygame.SRCALPHA)
        dim.fill((70, 0, 60, 120))
        surf.blit(dim, (0, 0))
        self.sparkles.draw(surf)
        save = self.app.save
        surf.blit(self.panel, self.panel.get_rect(center=(GW // 2, 308)))
        trophy(surf, (GW // 2 - 190, 78), 50)
        trophy(surf, (GW // 2 + 190, 78), 50)
        draw_text(surf, "BADGES" if self.tab else "TOP SCORES", 46, (GW // 2, 78), WHITE, PINK_DARK, 4)
        if self.tab:
            self.draw_badges(surf, save)
            self.back.draw(surf, self.app.mouse)
            self.swap.draw(surf, self.app.mouse)
            return
        # --- the 5 best games --------------------------------------------------
        left = GW // 2 - 310
        for i in range(BOARD_SIZE):
            y = 150 + i * 52
            row = pygame.Rect(left, y - 22, 620, 46)
            mine = (self.mine and i < len(save.board) and save.board[i]["name"] == self.mine[0]
                    and save.board[i]["score"] == self.mine[1])
            pygame.draw.rect(surf, (255, 240, 170) if mine else (255, 255, 255), row, border_radius=23)
            pygame.draw.rect(surf, PINK if not mine else ORANGE, row, 3, border_radius=23)
            pygame.draw.circle(surf, self.MEDALS[i], (left + 28, y + 1), 17)
            pygame.draw.circle(surf, WHITE, (left + 28, y + 1), 17, 3)
            draw_text(surf, str(i + 1), 22, (left + 28, y + 1), WHITE, (120, 70, 20), 2)
            if i < len(save.board):
                b = save.board[i]
                t = text_surface(b["name"], 26, PINK_DARK, None)
                surf.blit(t, (left + 62, y + 1 - t.get_height() // 2))
                tag = ["E", "N", "H"][max(0, min(2, b.get("d", 1)))]       # difficulty it was played on
                draw_text(surf, tag, 18, (left + 440, y + 1), [(90, 200, 110), ORANGE, (230, 70, 70)][max(0, min(2, b.get("d", 1)))], None)
                t = text_surface(str(b["score"]), 28, PURPLE, None)
                surf.blit(t, (left + 600 - t.get_width(), y + 1 - t.get_height() // 2))
            else:
                draw_text(surf, "- - -", 24, (left + 310, y + 1), (200, 170, 200), None)
        # --- best of every world ---------------------------------------------------
        draw_text(surf, "BEST OF EACH WORLD", 22, (GW // 2, 432), PURPLE, None)
        names = ["MAGIC FOREST", "SHAPE CITY", "MYSTERY CAVE"]
        for i in range(3):
            cx = GW // 2 - 215 + i * 215
            draw_text(surf, names[i], 18, (cx, 462), PINK_DARK, None)
            draw_stars_row(surf, (cx, 494), save.stars(i + 1), 3, 12, 34, self.t)
            draw_text(surf, str(save.best_score(i + 1)) if save.best_score(i + 1) else "-", 24, (cx, 526), PURPLE, None)
        draw_text(surf, "PUZZLE PIECES  %d / 9" % save.piece_count(), 22, (GW // 2, 552), PINK_DARK, None)
        self.back.draw(surf, self.app.mouse)
        self.swap.draw(surf, self.app.mouse)

    def draw_badges(self, surf, save):
        """3 x 3 medals: coloured ones are earned, grey ones are still locked."""
        draw_text(surf, "Medals you win while you play.  %d / %d earned" % (len(save.badges), len(achievements.ALL)), 22, (GW // 2, 138), PURPLE, None)
        for i, a in enumerate(achievements.ALL):
            cx = GW // 2 - 220 + (i % 3) * 220
            cy = 215 + (i // 3) * 135
            own = a.key in save.badges
            col = a.color if own else (205, 195, 205)
            pygame.draw.circle(surf, WHITE, (cx, cy), 42)
            pygame.draw.circle(surf, col, (cx, cy), 36)
            pygame.draw.circle(surf, WHITE, (cx, cy), 36, 4)
            if own:
                draw_star(surf, WHITE, (cx, cy), 22, 0.0)
            else:
                draw_text(surf, "?", 36, (cx, cy), WHITE, None)
            draw_text(surf, a.title, 17, (cx, cy + 56), PINK_DARK if own else (160, 140, 160), None)
            draw_text(surf, a.desc, 14, (cx, cy + 76), (120, 60, 110) if own else (170, 150, 170), None)
