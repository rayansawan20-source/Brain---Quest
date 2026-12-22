# -*- coding: utf-8 -*-
"""The end of the journey: the 9 puzzle pieces fly in and build the picture, then the score board."""
import os
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..scene import *
from ..progress import NAME_MAX
from ..rules import Rules
from .. import achievements

COLS, ROWS = 3, 3
PIC_W, PIC_H = 720, 405
KNOB = 20
PICTURE_NAMES = {"map": "TREASURE MAP", "key": "MAGIC KEY", "trophy": "GOLDEN TROPHY"}   # theme of each picture (file name after the number)
PIC_POS = ((GW - PIC_W) // 2, 90)
# what each picture means: the end of the journey tells a little story
MEANINGS = {"map": ["THE TREASURE MAP", "The magic picture", "is whole again!", "", "You followed the map", "through 3 worlds.", "The real treasure is", "what you learned!"],
            "key": ["THE MAGIC KEY", "The magic picture", "is whole again!", "", "Every right answer", "turned the key a little.", "Now your smart mind", "can open any door!"],
            "trophy": ["THE GOLDEN TROPHY", "The magic picture", "is whole again!", "", "You beat 3 worlds and", "3 guardians. A true champion", "never stops learning!"]}


class JigsawTile:
    """One piece of the picture (with a round knob or a round hole on each side, like a real jigsaw)."""

    def __init__(self, picture, col, row):
        self.col, self.row = col, row
        cw, ch = PIC_W // COLS, PIC_H // ROWS
        w, h = cw + 2 * KNOB, ch + 2 * KNOB
        mask = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(mask, (255, 255, 255, 255), (KNOB, KNOB, cw, ch))

        def knob(x, y, out):
            pygame.draw.circle(mask, (255, 255, 255, 255) if out else (0, 0, 0, 0), (int(x), int(y)), KNOB - 2)

        right_out = (col + row) % 2 == 0
        bottom_out = (col + row) % 2 == 0
        if col < COLS - 1:
            knob(KNOB + cw + (KNOB * 0.35 if right_out else -KNOB * 0.35), KNOB + ch / 2, right_out)
        if col > 0:                                   # the left side fits the piece on its left
            left_out = not ((col - 1 + row) % 2 == 0)
            knob(KNOB + (-KNOB * 0.35 if left_out else KNOB * 0.35), KNOB + ch / 2, left_out)
        if row < ROWS - 1:
            knob(KNOB + cw / 2, KNOB + ch + (KNOB * 0.35 if bottom_out else -KNOB * 0.35), bottom_out)
        if row > 0:
            top_out = not ((col + row - 1) % 2 == 0)
            knob(KNOB + cw / 2, KNOB + (-KNOB * 0.35 if top_out else KNOB * 0.35), top_out)
        pic = pygame.Surface((w, h), pygame.SRCALPHA)
        pic.blit(picture, (0, 0), pygame.Rect(col * cw - KNOB + KNOB, row * ch - KNOB + KNOB, w, h))
        pic.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        sil = pygame.Surface((w, h), pygame.SRCALPHA)
        sil.fill((255, 255, 255, 255))
        sil.blit(mask, (0, 0), special_flags=pygame.BLEND_RGBA_MIN)
        tile = pygame.Surface((w, h), pygame.SRCALPHA)
        for dx, dy in [(-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2), (-2, 2), (2, -2)]:
            tile.blit(sil, (dx, dy))
        tile.blit(pic, (0, 0))
        self.img = tile
        self.target = (PIC_POS[0] + col * cw + cw / 2, PIC_POS[1] + row * ch + ch / 2)


class FinalScene(Scene):
    def __init__(self, app):
        super().__init__(app)
        self.save = app.save
        pics = sorted(f for f in os.listdir(os.path.join(IMG, "puzzles")) if f.lower().endswith((".jpg", ".jpeg", ".png")))
        self.pic_no, self.pic_count = self.save.picture % len(pics), len(pics)
        stem = os.path.splitext(pics[self.pic_no])[0].split("_", 2)[-1]
        self.pic_name = PICTURE_NAMES.get(stem, "PICTURE %d OF %d" % (self.pic_no + 1, self.pic_count))
        raw = load_image("puzzles", pics[self.pic_no], alpha=False)
        picture = pygame.transform.smoothscale(raw, (PIC_W, PIC_H))
        padded = pygame.Surface((PIC_W + 2 * KNOB, PIC_H + 2 * KNOB), pygame.SRCALPHA)
        padded.blit(picture, (KNOB, KNOB))                # a little extra picture around the edges for the knobs
        self.tiles = [JigsawTile(padded, c, r) for r in range(ROWS) for c in range(COLS)]
        self.have = list(self.save.pieces)
        self.order = [i for i in range(9) if self.have[i]]
        self.starts = [(random.choice([-160, GW + 160]), random.uniform(-80, GH + 80)) for _ in range(9)]
        self.placed = 0
        self.particles = []
        self.state = "build"                  # build -> name -> done
        self.state_t = 0.0
        self.total = self.save.run_total()
        self.name = self.save.player
        self.rank = 0
        self.confetti = 0.0
        self.needs_name = self.save.qualifies(self.total)
        self.sparkles = Sparkles(GW, 24)
        self.panel = rounded_panel((560, 440), (255, 243, 250), (255, 214, 236), 40, WHITE, 6)
        self.side = rounded_panel((206, 380), (255, 243, 250), (255, 214, 236), 30, WHITE, 5)
        self.stem = stem
        stars = sum(self.save.stars(w) for w in (1, 2, 3))
        self.stars_total = stars
        self.rank_title = "BRAIN MASTER" if stars >= 8 else "SMART EXPLORER" if stars >= 5 else "YOUNG ADVENTURER"
        self.ok_btn = Button((GW // 2, 508), (230, 62), "OK", GREEN, 28)
        self.buttons = [Button((GW // 2 - 300, 616), (250, 62), "TOP SCORES", PURPLE, 24),
                        Button((GW // 2, 616), (250, 62), "THE END", GREEN, 24),
                        Button((GW // 2 + 300, 616), (250, 62), "MENU", PINK, 24)]
        app.audio.music("menu_music")

    # ----- events ----------------------------------------------------------------
    def event(self, e):
        if self.state == "name":
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_RETURN or e.key == pygame.K_KP_ENTER:
                    self.confirm_name()
                elif e.key == pygame.K_BACKSPACE:
                    self.name = self.name[:-1]
                elif e.unicode and len(self.name) < NAME_MAX and (e.unicode.isascii() and
                                                                  (e.unicode.isalnum() or e.unicode in " -_")):
                    self.name += e.unicode.upper()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.ok_btn.hit(self.app.mouse):
                self.confirm_name()
        elif self.state == "done" and e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            m, a = self.app.mouse, self.app.audio
            if self.buttons[0].hit(m):
                a.play("click")
                self.app.change("board")
            elif self.buttons[1].hit(m):                 # the ending story: what the picture means
                a.play("click")
                self.app.ending_info = {"stem": self.stem, "stars": self.stars_total, "rank": self.rank_title, "total": self.total}
                self.app.change("ending")
            elif self.buttons[2].hit(m):
                a.play("click")
                self.app.change("menu")

    def confirm_name(self):
        self.app.audio.play("click")
        self.rank = self.save.add_to_board(self.name, self.total)
        self.app.highlight = (self.save.player, self.total)
        self.state, self.state_t = "done", 0.0
        self.app.audio.play("magic")

    # ----- update -----------------------------------------------------------------
    def update(self, dt):
        super().update(dt)
        self.state_t += dt
        self.sparkles.update(dt)
        self.particles = [p for p in self.particles if p.update(dt)]
        if self.state == "build":
            n = min(len(self.order), int((self.state_t - 0.6) / 0.55) + 1) if self.state_t > 0.6 else 0
            while self.placed < n:
                self.placed += 1
            for k in range(self.placed):                # a burst when a piece lands
                i = self.order[k]
                if getattr(self.tiles[i], "burst_done", False):
                    continue
                if self.state_t - (0.6 + k * 0.55) > 0.8:
                    self.tiles[i].burst_done = True
                    x, y = self.tiles[i].target
                    burst(self.particles, x, y, [GOLD, WHITE, PINK_LIGHT], 22, 260, 0.9, 9, 100)
                    self.app.audio.play("pop")
            if self.placed >= len(self.order) and self.state_t > 0.6 + len(self.order) * 0.55 + 1.6:
                self.state, self.state_t = ("name" if self.needs_name else "done"), 0.0
                self.app.audio.play("win")
        self.confetti -= dt
        if self.confetti <= 0 and (self.state != "build" or self.placed >= 9):
            self.confetti = 0.05
            c = random.choice([PINK, GOLD, GREEN, (100, 180, 255), PURPLE, WHITE])
            self.particles.append(Particle(random.uniform(0, GW), -10, random.uniform(-40, 40),
                                           random.uniform(90, 190), 4.5, c, random.randint(5, 9), 20))

    # ----- draw ---------------------------------------------------------------------
    def draw(self, surf):
        surf.blit(self.bg_img(), (0, 0))
        self.sparkles.draw(surf)
        rib = pygame.Rect(0, 0, 560, 62)
        rib.center = (GW // 2, 44)
        pygame.draw.rect(surf, PINK_DARK, rib.move(0, 5), border_radius=31)
        pygame.draw.rect(surf, PINK, rib, border_radius=31)
        pygame.draw.rect(surf, WHITE, rib, 4, border_radius=31)
        title = (self.pic_name + " COMPLETE!") if self.state != "build" else "BUILD THE " + self.pic_name + "!"
        draw_text(surf, title, 32, rib.center, WHITE, PINK_DARK, 3)
        # empty frame
        frame = pygame.Rect(PIC_POS[0] - 8, PIC_POS[1] - 8, PIC_W + 16, PIC_H + 16)
        pygame.draw.rect(surf, (255, 255, 255), frame, border_radius=18)
        pygame.draw.rect(surf, (255, 225, 240), frame.inflate(-10, -10), border_radius=14)
        pygame.draw.rect(surf, PINK, frame, 5, border_radius=18)
        for k, i in enumerate(self.order):
            tile = self.tiles[i]
            t0 = 0.6 + k * 0.55
            if self.state == "build" and self.state_t < t0:
                continue
            p = clamp((self.state_t - t0) / 0.8, 0, 1) if self.state == "build" else 1.0
            e = 1 - (1 - p) ** 3
            sx, sy = self.starts[i]
            x = lerp(sx, tile.target[0], e)
            y = lerp(sy, tile.target[1], e) - math.sin(p * math.pi) * 60
            surf.blit(tile.img, tile.img.get_rect(center=(int(x), int(y))))
        for p in self.particles:
            p.draw(surf)
        if self.state == "build":
            draw_text(surf, "%d / 9" % self.placed, 34, (GW // 2, 556), WHITE, PINK_DARK, 3)
        else:
            draw_text(surf, "TOTAL SCORE  %d" % self.total, 38, (GW // 2, 560), GOLD, PINK_DARK, 4)
        if self.state != "build":
            self.draw_side_panels(surf)
        if self.state == "name":
            self.draw_name(surf)
        elif self.state == "done":
            if self.rank:
                msg = "YOU ARE #%d ON THE BOARD!" % self.rank
            elif self.needs_name:
                msg = ""
            else:
                msg = "Beat the top 5 to get on the board!"
            if msg:
                draw_text(surf, msg, 26, (GW // 2, 522), WHITE, PURPLE, 3)
            for b in self.buttons:
                b.draw(surf, self.app.mouse)

    def draw_side_panels(self, surf):
        """Left: how the journey went.  Right: what the picture means."""
        left = pygame.Rect(10, 100, 206, 380)
        right = pygame.Rect(GW - 216, 100, 206, 380)
        surf.blit(self.side, left)
        surf.blit(self.side, right)
        cx = left.centerx
        draw_text(surf, "YOUR JOURNEY", 22, (cx, left.top + 32), PINK_DARK, None)
        draw_text(surf, "STARS", 16, (cx, left.top + 76), PURPLE, None)
        draw_stars_row(surf, (cx, left.top + 104), min(3, round(self.stars_total / 3)), 3, 12, 30, self.t)
        draw_text(surf, "%d / 9" % self.stars_total, 20, (cx, left.top + 138), PINK_DARK, None)
        draw_text(surf, "SCORE", 16, (cx, left.top + 178), PURPLE, None)
        draw_text(surf, str(self.total), 30, (cx, left.top + 206), (230, 150, 20), None)
        draw_text(surf, "LEVEL  " + Rules.name(), 17, (cx, left.top + 246), PINK_DARK, None)
        draw_text(surf, "BADGES  %d / %d" % (len(self.save.badges), len(achievements.ALL)), 17, (cx, left.top + 272), PINK_DARK, None)
        draw_text(surf, "YOU ARE A", 16, (cx, left.top + 312), PURPLE, None)
        draw_text(surf, self.rank_title, 19, (cx, left.top + 340), (230, 90, 140), None)
        draw_text(surf, "THE MEANING", 22, (right.centerx, right.top + 32), PINK_DARK, None)
        for i, ln in enumerate(MEANINGS.get(self.stem, ["You built the picture!", "", "Every puzzle piece", "was a right answer."])):
            if i == 0:
                draw_text(surf, ln, 17, (right.centerx, right.top + 76), (230, 90, 140), None)
            elif ln:
                draw_text(surf, ln, 16, (right.centerx, right.top + 76 + i * 34), (120, 30, 90), None)

    def bg_img(self):
        if not hasattr(self, "_bg"):
            self._bg = vertical_gradient((GW, GH), (255, 176, 214), (140, 96, 226))
        return self._bg

    def draw_name(self, surf):
        dim = pygame.Surface((GW, GH), pygame.SRCALPHA)
        dim.fill((70, 0, 60, 150))
        surf.blit(dim, (0, 0))
        surf.blit(self.panel, self.panel.get_rect(center=(GW // 2, GH // 2)))
        draw_text(surf, "WELL DONE!", 44, (GW // 2, 226), WHITE, PINK_DARK, 4)
        draw_text(surf, "You scored %d points" % self.total, 26, (GW // 2, 282), PURPLE, None)
        draw_text(surf, "Type your name for the TOP 5 board:", 24, (GW // 2, 332), PINK_DARK, None)
        box = pygame.Rect(0, 0, 380, 62)
        box.center = (GW // 2, 390)
        pygame.draw.rect(surf, WHITE, box, border_radius=18)
        pygame.draw.rect(surf, PINK, box, 4, border_radius=18)
        cursor = "|" if int(self.t * 2) % 2 == 0 else " "
        draw_text(surf, self.name + cursor, 36, box.center, PINK_DARK, None)
        draw_text(surf, "Each game you finish is saved with the name you type.", 17, (GW // 2, 438), (150, 70, 130), None)
        draw_text(surf, "Only the 5 best games stay on the board.", 17, (GW // 2, 460), (150, 70, 130), None)
        self.ok_btn.draw(surf, self.app.mouse)
