# -*- coding: utf-8 -*-
"""World 3 - Mystery Cave: a crack to jump over, falling stones, a wall of gems and a river."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..entities import *
from ..questions import *
from ..game_scene import *
from .. import ambient as amb
from .cave_art import *

# ---------------------------------------------------------------------------
#  LEVEL LAYOUT  (pixels of world3.jpg, which is 7081 x 660)
# ---------------------------------------------------------------------------
FLOOR = 510
W3_CRACK = (413, 498)                    # she must JUMP over this crack, or she falls
W3_RIVER = (5799, 6419)                  # the river: she needs the gems to cross
W3_GROUND = [(0, 508), (412, 508), (413, 1400), (498, 1400), (499, FLOOR), (5798, FLOOR),
             (5799, 1400), (6419, 1400), (6420, 482), (6690, 482), (6712, 467), (6740, 452), (7081, 452)]
W3_ROCKS_TRIGGER = 1450                  # stones start falling when she walks past this x
W3_ROCKS_X = 1985                        # middle of the stone wall
W3_GEMS_X = 3960                         # middle of the wall of gems
W3_STEPS = [5852, 5955, 6058, 6161, 6264, 6372]   # 6 gems: first near the start bank, last near the door bank
W3_STEP_TOPS = [505, 450, 505, 450, 505, 450]   # low, high, low, high ... she jumps up and then down


class Rock:
    """One stone of the falling-stones obstacle."""

    def __init__(self, x, bottom, size, delay, seed):
        self.tx, self.tb = float(x), float(bottom)       # where it ends up
        self.x, self.b = float(x), -150.0 - random.uniform(0, 120)
        self.size, self.delay = size, delay
        self.img = make_rock(size, seed)
        self.vy, self.vx = 0.0, 0.0
        self.ang, self.spin = random.uniform(-0.4, 0.4), random.uniform(-3.0, 3.0)
        self.bounced = False
        self.alpha = 255.0
        self.landed = False


class Crystal:
    """One crystal of the wall of gems."""

    def __init__(self, x, w, h, seed, tilt=0.0):
        self.x, self.b = float(x), float(FLOOR + 6)
        self.w, self.h = w, h
        self.img = make_crystal(w, h, seed, tilt)
        self.vx = self.vy = 0.0
        self.alpha = 255.0
        self.ang = self.spin = 0.0
        self.hit = False


# Pink crystals that are painted in the picture (x, y, width, height); they pulse, and all shine when the last puzzle is solved
CRYSTAL_SPOTS = [(18, 336, 38, 44), (46, 415, 94, 125), (174, 394, 52, 57), (387, 423, 60, 65), (446, 365, 45, 66),
                 (512, 197, 50, 60), (604, 416, 35, 49), (687, 294, 50, 51), (964, 369, 37, 37), (982, 165, 24, 34),
                 (1206, 363, 30, 33), (1214, 442, 58, 81), (1419, 172, 49, 52), (1448, 374, 44, 49), (1782, 458, 63, 85),
                 (1843, 458, 41, 42), (1984, 440, 96, 97), (2040, 227, 57, 56), (2415, 440, 54, 74), (2441, 369, 37, 39),
                 (2462, 166, 24, 36), (2497, 394, 28, 48), (2684, 363, 34, 35), (2766, 444, 35, 51), (2788, 329, 30, 46),
                 (2887, 434, 67, 94), (2932, 452, 26, 33), (3253, 433, 47, 34), (3264, 473, 59, 48), (3706, 466, 42, 36),
                 (3903, 293, 53, 53), (4179, 370, 35, 38), (4199, 166, 26, 36), (4422, 362, 27, 30), (4430, 443, 57, 79),
                 (4636, 173, 51, 51), (4662, 374, 47, 48), (4995, 458, 65, 83), (5460, 459, 44, 37), (5664, 282, 49, 50),
                 (6190, 342, 34, 32), (6191, 90, 50, 40), (6321, 186, 49, 52), (6338, 319, 34, 31), (6856, 116, 30, 42),
                 (6870, 330, 33, 44)]


class World3Scene(GameScene):
    """World 3 - Mystery Cave."""
    WORLD_NO = 3
    WORLD_FILE = "world3.jpg"
    WIN_IMG, LOSE_IMG = "win3", "lose3"
    GROUND = W3_GROUND
    PLATFORMS = []
    QUESTION_MARKS = [(W3_ROCKS_X, 318), (W3_GEMS_X, 292), (5700, 440)]
    START_X = 200
    PORTAL_X = 6800
    BOSS_BEFORE_EXIT = 240           # the bank after the river is short: she lands, walks a few steps and stops in front of the guardian
    GUARDIAN_FROM_EXIT = 105
    PORTAL_GLOW = (6805, 380)
    PETALS = False
    MUSIC = "stage3_music"
    SHOW_MARKS = False                       # no glowing ?: the puzzle just appears when she gets close
    STORY = ("A treasure is hidden in the cave!", "Solve 3 puzzles to open the secret gate.")
    REVIVE = ["The crystals are waking up!", "The crystals shine brighter!", "The whole cave is shining! The gate opens!"]
    HINT = "Solve the puzzle to clear the way!"
    TIP = "LEFT / RIGHT to walk  -  SPACE to JUMP over the crack!"

    def __init__(self, app):
        super().__init__(app)
        # a cave that wakes up: the crystals painted on the walls glow, bats flutter, the waterfalls spray
        self.ambient = [
            amb.GlowLayer(CRYSTAL_SPOTS, (255, 110, 215), WHITE, base=0.22, bubbles=False, twinkle=True, boost_from=6800),
            amb.WaterFx((5800, 6420, 412, 600), [(5735, 5905, 0, 392), (6030, 6064, 95, 292)]),
            amb.GlowFish(5860, 6400, 596),
            amb.Mist([(5850, 400), (6045, 388)]),
            amb.PortalRays(),
            amb.BatFlock([3200, 5000]),
        ]
        # stones: 3 rows that fall from the ceiling
        # stones fall one by one at scattered places (not stacked), until the whole path is full
        self.rocks = []
        xs = [W3_ROCKS_X - 85 + i * 58 + random.randint(-12, 12) for i in range(10)]
        random.shuffle(xs)
        for i, x in enumerate(xs):
            self.rocks.append(Rock(x, FLOOR + 6, random.randint(48, 68), delay=i * 0.28 + random.uniform(0, 0.2), seed=i))
        for i in range(6):                                  # small stones fill the gaps afterwards
            x = W3_ROCKS_X - 60 + i * 80 + random.randint(-20, 20)
            self.rocks.append(Rock(x, FLOOR + 6, random.randint(26, 36), delay=2.0 + i * 0.3, seed=50 + i))
        self.rocks_state = "wait"        # wait -> fall -> stand -> (gone | smash)
        self.rocks_t = 0.0
        # gems: a wall of crystals
        # a natural cluster: tall ones behind, small ones in front, all leaning a little differently
        spec = [(-112, 58, 120, -0.05), (-70, 64, 168, 0.0), (-26, 78, 214, 0.0), (26, 68, 188, 0.0),
                (72, 72, 158, 0.04), (114, 58, 118, 0.05), (-48, 48, 92, 0.0), (50, 44, 80, 0.0), (2, 38, 64, 0.0)]
        self.crystals = [Crystal(W3_GEMS_X + dx, w, h, i, tl) for i, (dx, w, h, tl) in enumerate(spec)]
        self.gems_state = "stand"        # stand -> (gone | shoot)
        # gems that appear in the river
        self.steps = [{"x": x, "top": 585.0, "alpha": 0.0, "to": W3_STEP_TOPS[i]} for i, x in enumerate(W3_STEPS)]
        self.river_state = "closed"      # closed -> rise -> open
        self.river_t = 0.0
        self.knock = 0.0
        self.marks[0].gate_x = W3_ROCKS_X - 150
        self.marks[1].gate_x = W3_GEMS_X - 150
        self.marks[2].gate_x = W3_RIVER[0] - 40
        self.extra_rocks = []

    def make_question(self, level):
        # word riddles and a picture question (name the colour) - never numbers or counting in this world
        if Rules.level == 0 and random.random() < 0.3:
            return PictureQuestion("color")
        return RiddleQuestion(Rules.level)         # EASY / NORMAL / HARD questions

    # ----- hooks -----------------------------------------------------------------
    def triggered(self, mark):
        g = self.girl
        if not g.on_ground:
            return False
        if mark.index == 0:
            return self.rocks_state == "stand" and g.x >= W3_ROCKS_X - 245
        if mark.index == 1:
            return g.x >= W3_GEMS_X - 245
        return g.x >= W3_RIVER[0] - 150

    def on_solved(self, mark):
        a = self.app.audio
        if mark.index == 0:
            self.rocks_state, self.rocks_t = "gone", 0.0
            for r in self.rocks:
                r.vy, r.spin = random.uniform(-200, -60), random.uniform(-2, 2)
                burst(self.particles, r.x, r.b - r.size / 2, [(150, 135, 120), (110, 98, 90), WHITE], 8, 200, 0.8, 9, 100)
            a.play("crumble")
        elif mark.index == 1:
            self.gems_state = "gone"
            for c in self.crystals:
                c.vy, c.spin = random.uniform(-380, -180), random.uniform(-3, 3)
                burst(self.particles, c.x, c.b - c.h / 2, [PINK, PINK_LIGHT, WHITE, GOLD], 14, 320, 1.0, 10, 150)
            a.play("pop")
        else:
            self.river_state, self.river_t = "rise", 0.0
            a.play("build")

    def on_wrong(self, mark):
        self.question = None
        mark.state = "gone"
        self.state, self.state_timer = "fail", 0.0
        g = self.girl
        if mark.index == 0:                      # more stones fall on her head
            self.rocks_state = "smash"
            for i in range(5):
                r = Rock(g.x - 40 + i * 28, FLOOR, random.randint(50, 70), i * 0.1, 100 + i)
                r.b = -80 - i * 60
                self.extra_rocks.append(r)
            self.app.audio.play("roll")
        elif mark.index == 1:                    # the gems fly at her
            self.gems_state = "shoot"
            for c in self.crystals:
                c.vx = -random.uniform(750, 1000)
                c.vy = -random.uniform(40, 160)
                c.spin = -random.uniform(2, 5)
            self.app.audio.play("roll")
        else:                                    # she slips into the river
            g.action = "hurt"
            g.vx = 200
            g.facing = 1
            self.river_state = "closed"
            self.app.audio.play("wrong")

    def hurt_girl(self):
        g = self.girl
        g.action, g.vy, g.on_ground = "hurt", -480, False
        self.knock = 0.6
        self.app.audio.play("thud")
        burst(self.particles, g.x, g.y - 90, [WHITE, GOLD, PINK_LIGHT], 30, 300, 0.7, 10, 300)

    # ----- update ----------------------------------------------------------------
    def update(self, dt):
        if self.paused:
            return
        super().update(dt)
        g = self.girl
        self.update_rocks(dt)
        self.update_crystals(dt)
        self.update_river(dt)
        if self.state == "fail":
            self.state_timer += dt
            if self.knock > 0:
                self.knock -= dt
                g.x = max(30, g.x - 260 * dt)
                g.spin = min(80.0, g.spin + 260 * dt)
            if self.state_timer > 1.8:
                self.lose()
        # she fell into the crack or into the river
        if self.state == "play" and g.y > GH + 20:
            self.state, self.state_timer = "fail", -0.3
            g.action = "hurt"
            if g.x > 5000:
                self.app.audio.play("splash")
                burst(self.particles, g.x, 530, [(150, 230, 255), WHITE, (90, 190, 240)], 40, 380, 1.0, 10, 500)
            else:
                self.app.audio.play("thud")
            self.app.audio.play("wrong")

    def update_rocks(self, dt):
        g = self.girl
        if self.rocks_state == "wait" and g.x >= W3_ROCKS_TRIGGER:
            self.rocks_state, self.rocks_t = "fall", 0.0
            self.app.audio.play("roll")
        if self.rocks_state == "fall":
            self.rocks_t += dt
            for r in self.rocks:
                if r.landed or self.rocks_t < r.delay:
                    continue
                r.vy += 2400 * dt
                r.b += r.vy * dt
                r.ang += r.spin * dt
                if r.b >= r.tb:
                    r.b = r.tb
                    self.app.audio.play("thud")
                    burst(self.particles, r.x, r.tb, [(150, 135, 120), (110, 98, 90)], 10, 160, 0.7, 10, 60)
                    if not r.bounced and r.size > 40:         # one little bounce, like a real stone
                        r.bounced, r.vy, r.spin = True, -r.vy * 0.22, r.spin * 0.4
                    else:
                        r.landed, r.spin = True, 0.0
            if all(r.landed for r in self.rocks):
                self.rocks_state = "stand"
        elif self.rocks_state in ("gone", "smash"):
            for r in self.rocks:
                if self.rocks_state == "gone":
                    r.vy += 900 * dt
                    r.b += r.vy * dt
                    r.ang += r.spin * dt
                    r.alpha = max(0.0, r.alpha - 330 * dt)
        for r in self.extra_rocks:
            if self.rocks_t >= 0 and r.delay > 0:
                r.delay -= dt
                continue
            r.vy += 2600 * dt
            r.b += r.vy * dt
            r.ang += 1.5 * dt
            if not r.landed and r.b >= self.girl.y - 130 and self.state == "fail" and not self.knock and self.girl.spin == 0:
                r.landed = True
                self.hurt_girl()
            if r.b >= FLOOR + 6:
                r.b, r.vy = FLOOR + 6, 0.0
                if not r.landed:
                    r.landed = True

    def update_crystals(self, dt):
        if self.gems_state == "stand":
            return
        g = self.girl
        for c in self.crystals:
            c.vy += (700 if self.gems_state == "gone" else 150) * dt
            c.x += c.vx * dt
            c.b += c.vy * dt
            c.ang += c.spin * dt
            if self.gems_state == "gone":
                c.alpha = max(0.0, c.alpha - 330 * dt)
            else:
                if not c.hit and c.x <= g.x + 40:
                    c.hit = True
                    if self.knock <= 0 and g.spin == 0:
                        self.hurt_girl()
                if c.hit:
                    c.alpha = max(0.0, c.alpha - 400 * dt)
                c.b = min(c.b, FLOOR + 6)

    def update_river(self, dt):
        if self.river_state == "rise":
            self.river_t += dt
            for i, st in enumerate(self.steps):
                k = clamp((self.river_t - i * 0.22) / 0.6, 0, 1)
                k = 1 - (1 - k) ** 3
                st["top"] = lerp(585, st["to"], k)
                st["alpha"] = k
                if k > 0 and not st.get("splash"):
                    st["splash"] = True
                    burst(self.particles, st["x"], 540, [(150, 230, 255), WHITE, PINK_LIGHT], 14, 260, 0.8, 8, 400)
            if self.river_t > 0.22 * len(self.steps) + 0.65:
                self.river_state = "open"
                self.platforms = [(x - 38, x + 38, W3_STEP_TOPS[i]) for i, x in enumerate(W3_STEPS)]
        if self.river_state == "open":
            for i, st in enumerate(self.steps):
                st["top"] = st["to"]                                          # steady: easier to land on

    # ----- drawing ---------------------------------------------------------------
    def draw_rock(self, surf, r, cam):
        if r.alpha <= 0 or r.b < -100 or not (-200 < r.x - cam < GW + 200):
            return
        img = pygame.transform.rotate(r.img, math.degrees(r.ang)) if abs(r.ang) > 0.01 else r.img
        if r.alpha < 255:
            img = img.copy()
            img.set_alpha(int(r.alpha))
        surf.blit(img, img.get_rect(center=(int(r.x - cam), int(r.b - r.size / 2))))

    def draw_behind(self, surf, cam):
        if self.river_state != "closed":
            for i, st in enumerate(self.steps):
                if st["alpha"] > 0:
                    draw_diamond(surf, st["x"] - cam, st["top"], 82, 74, self.t)

    def draw_front(self, surf, cam):
        if self.rocks_state in ("fall", "stand", "gone", "smash"):
            for r in sorted(self.rocks, key=lambda r: r.b):
                self.draw_rock(surf, r, cam)
        for r in self.extra_rocks:
            self.draw_rock(surf, r, cam)
        if self.gems_state != "gone" or any(c.alpha > 0 for c in self.crystals):
            if -300 < W3_GEMS_X - cam < GW + 300:
                if self.gems_state == "stand":                  # soft pulsing glow behind the cluster
                    pulse = 0.75 + 0.25 * math.sin(self.t * 2.2)
                    for c in self.crystals:
                        r = int(max(c.w, c.h) * 0.75)
                        gl = glow_dot(r, (255, 110, 215)).copy()
                        gl.set_alpha(int(190 * pulse))
                        surf.blit(gl, (c.x - cam - r, c.b - c.h * 0.5 - r))
                if self.gems_state == "stand":                  # pink light spilling on the floor around the gems
                    fl = pygame.transform.smoothscale(glow_dot(150, (255, 110, 215)), (420, 70))
                    fl.set_alpha(int(150 * (0.75 + 0.25 * math.sin(self.t * 2.2))))
                    surf.blit(fl, (W3_GEMS_X - cam - 210, FLOOR - 4))
                for i, c in enumerate(self.crystals):
                    if c.alpha <= 0:
                        continue
                    img = pygame.transform.rotate(c.img, math.degrees(c.ang)) if c.ang else c.img
                    if c.alpha < 255 or self.gems_state == "stand":
                        img = img.copy()
                        if c.alpha < 255:
                            img.set_alpha(int(c.alpha))
                        if self.gems_state == "stand":                  # a band of light slides over the glass now and then
                            sw = int(img.get_width() * ((self.t * 0.35 + i * 0.23) % 1.6 - 0.3))
                            band = pygame.Surface((max(6, img.get_width() // 4), img.get_height()))
                            band.fill((70, 60, 70))
                            img.blit(band, (sw, 0), special_flags=pygame.BLEND_RGB_ADD)
                    surf.blit(img, img.get_rect(midbottom=(int(c.x - cam), int(c.b + 8))))
                if self.gems_state == "stand":                  # broken rock around the roots: the crystals grow out of the floor
                    for dx, rw, rh in ((-150, 46, 22), (-104, 38, 30), (-40, 52, 24), (18, 44, 28), (70, 56, 22), (122, 40, 30), (160, 44, 20)):
                        rx, ry = int(W3_GEMS_X + dx - cam), int(FLOOR + 14)
                        rock = [(rx - rw // 2, ry), (rx - rw // 2 + 5, ry - rh * 0.6), (rx - rw // 5, ry - rh),
                                (rx + rw // 4, ry - rh * 0.85), (rx + rw // 2 - 3, ry - rh * 0.4), (rx + rw // 2, ry)]
                        pygame.draw.polygon(surf, (88, 76, 84), rock)
                        pygame.draw.polygon(surf, (132, 116, 118), [rock[1], rock[2], rock[3], (rx, ry - rh * 0.5)])
                        pygame.draw.polygon(surf, (60, 50, 62), rock, 2)
                if self.gems_state == "stand":                  # twinkles on the crystals
                    for i, c in enumerate(self.crystals):
                        k = math.sin(self.t * 3.1 + i * 1.9)
                        if k > 0.7:
                            draw_star(surf, (255, 255, 255), (int(c.x - cam + c.w * 0.1), int(c.b - c.h * 0.8)), 3 + 7 * (k - 0.7) / 0.3)

    def draw_debug(self, surf, cam):
        super().draw_debug(surf, cam)
        for x in W3_CRACK + W3_RIVER:
            pygame.draw.line(surf, (255, 0, 255), (x - cam, 0), (x - cam, GH), 1)
