# -*- coding: utf-8 -*-
"""World 2 - Shape City (rolling ball, crack with blocks, pile of shapes)."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..entities import *
from ..questions import *
from ..game_scene import *
from .shape_art import *
from .. import ambient as amb


# ---------------------------------------------------------------------------
#  WORLD 2 - SHAPE CITY
# ---------------------------------------------------------------------------
# The picture of world 2 is 5167 px wide (5 screens joined, see the notes in the chat):
#   screen 1-2: start, big ball | hurdles      screen 3: first chasm (bridge of squares)
#   screen 4: hurdles + second chasm (stepping stones)        screen 5: pile of shapes and the door
W2_ROAD = 550                    # height of the road everywhere
W2_GAP = (2455, 2722)            # first chasm: the squares become a bridge here
W2_PIT2 = (3620, 3882)           # second chasm: two stone blocks to hop over
W2_PITS = [W2_GAP, W2_PIT2]
# low blocks on the road that she has to jump over: (x, width, height, golden symbol)
W2_HURDLES = [(1330, 62, 54, "Square"), (1620, 62, 66, "Circle"),
              (1900, 70, 44, "Triangle"), (1970, 70, 88, "Square"), (2040, 70, 44, "Circle"),
              (2930, 62, 58, "Triangle"), (3330, 62, 70, "Circle"),
              (4120, 62, 56, "Square"), (4330, 70, 46, "Triangle"), (4400, 70, 92, "Circle")]


def _ground():
    pts, x = [(0, W2_ROAD)], 0
    steps = sorted([("pit", a, b, 0, "") for a, b in W2_PITS] + [("hurdle", a, a + w, h, e) for a, w, h, e in W2_HURDLES],
                   key=lambda t: t[1])
    for kind, x0, x1, h, _ in steps:
        if kind == "pit":
            pts += [(x0, W2_ROAD), (x0, 1400), (x1, 1400), (x1, W2_ROAD)]
        else:
            pts += [(x0, W2_ROAD), (x0, W2_ROAD - h), (x1, W2_ROAD - h), (x1, W2_ROAD)]
    pts.append((5167, W2_ROAD))
    return pts


W2_GROUND = _ground()
W2_BALL_START = 1250         # where the big ball comes from (off screen)
W2_BALL_RADIUS = 90
W2_PILE_X = 4676             # left side of the pile of shapes in front of the door
W2_DOOR_X = 4996             # walking in here wins the world
W2_PORTAL = (5009, 395)      # centre of the glowing door in the picture
W2_HOUSE_X = W2_PILE_X - 330  # the pile moves here and builds a little house


def _bridge():
    """Five squares that become the bridge over the chasm: (row, x_left, width, top, height)."""
    n = 5
    w = (W2_GAP[1] - W2_GAP[0]) / n
    return [(0, W2_GAP[0] + i * w, w, W2_ROAD, w) for i in range(n)]


W2_BRIDGE = _bridge()        # one row of squares: the top of it is the floor she walks on
EMBLEMS = ["Triangle", "Circle", "Square", "Triangle", "Circle"]   # golden symbols, like on the city wall


class Ball:
    """The huge rolling ball that blocks the road."""

    def __init__(self, x, ground_y):
        self.x = float(x)
        self.r = W2_BALL_RADIUS
        self.ground = ground_y
        self.angle = 0.0
        self.speed = 0.0
        self.state = "wait"          # wait -> roll -> stop -> (pop | charge -> back)
        self.timer = 0.0
        self.scale = 1.0
        self.alpha = 255

    @property
    def cy(self):
        return self.ground - self.r + 8


class World2Scene(GameScene):
    """World 2 - Shape City: the rolling ball, the crack with moving blocks, the pile of shapes."""
    WORLD_NO = 2
    WORLD_FILE = "world2.jpg"
    WIN_IMG, LOSE_IMG = "win2", "lose2"
    GROUND = W2_GROUND
    PLATFORMS = []
    QUESTION_MARKS = [(W2_BALL_START, 300), (sum(W2_GAP) / 2, 470), (W2_PILE_X + 105, 412)]
    MUSIC = "stage2_music"
    SHOW_MARKS = False                       # no yellow ? in this world: the question appears when she gets close
    START_X = 120
    PORTAL_X = W2_DOOR_X
    PORTAL_GLOW = W2_PORTAL
    STORY = ("Shape City lost its bridge!", "Solve 3 puzzles to reach the magic door.")
    REVIVE = ["The big ball is gone! Keep walking!", "The squares made a bridge! Cross it!",
              "The shapes built a little house! Go to the door!"]
    HINT = "Answer the shape question to clear the way!"
    TIP = "LEFT / RIGHT to walk  -  SPACE to jump  -  answer the shape questions!"

    def __init__(self, app):
        super().__init__(app)
        self.ball_img = load_image("ui", "ball.png")
        self.ball_shade = load_image("ui", "ball_shade.png")
        self.shadow_small = pygame.transform.smoothscale(self.shadow, (86, 18))
        self.ball = Ball(W2_BALL_START, self.ground_at(700))
        self.knock = 0.0
        # floating blocks in the crack
        cx = sum(W2_GAP) / 2
        cols = [(255, 105, 180), (120, 200, 255), (255, 200, 60), (170, 110, 240), (110, 220, 150),
                (255, 150, 60)]
        self.blocks = []
        for i, (row, x0, w, top, h) in enumerate(W2_BRIDGE):
            kind = "square" if abs(w - h) < 8 else "rect"
            self.blocks.append({"kind": kind, "row": row, "w": w, "h": h, "tx": x0 + w / 2, "ttop": top,
                                "x": cx, "top": 575.0, "ang": 0.0, "emb": EMBLEMS[i % len(EMBLEMS)],
                                "ph": i * 2.39, "col": cols[i % len(cols)], "vy": 0.0})
        self.blocks_state = "float"   # float -> build -> done | drop
        self.blocks_t = 0.0
        # living city: shapes drifting in the sky, bonus blocks she can ride, a house / tower / castle after each answer
        self.ambient = [
            amb.FloatingShapes(n=4),
            amb.SkyBlocks([amb.SkyBlock(W2_PIT2[0] + 70, W2_ROAD - 10, 18, 1.3, (255, 150, 60), 0.0, (104, 36), "Triangle", False),
                           amb.SkyBlock(W2_PIT2[0] + 192, W2_ROAD - 34, 18, 1.7, (110, 220, 150), 2.0, (104, 36), "Circle", False)]),   # solid stepping stones
            amb.PortalRays(),
        ]
        # pile of cubes, squares and triangles in front of the door: (kind, x_center, bottom, size)
        px, gy = W2_PILE_X, W2_ROAD
        self.pile = [["cube", px + 35, gy, 62], ["square", px + 105, gy, 64], ["cube", px + 172, gy, 62],
                     ["triangle", px + 70, gy - 64, 66], ["cube", px + 140, gy - 64, 58],
                     ["square", px + 140, gy - 136, 50], ["triangle", px + 140, gy - 186, 52]]
        self.pile = [{"kind": k, "x": float(x), "b": float(b), "s": float(s_), "vx": 0.0, "vy": 0.0, "ang": 0.0,
                      "spin": 0.0, "col": c, "alpha": 255.0}
                     for (k, x, b, s_), c in zip(self.pile, [(255, 105, 180), (120, 200, 255), (255, 200, 60),
                                                             (110, 220, 150), (170, 110, 240), (255, 150, 60),
                                                             (90, 210, 220), (255, 120, 190)])]
        self.pile_t = 0.0
        self.pile_state = "stand"     # stand -> build -> built | fall
        # gates: she cannot pass these before the question is answered
        self.marks[1].gate_x = W2_GAP[0] - 18
        self.marks[2].gate_x = W2_PILE_X - 40
        self.update_ball_mark()

    def make_question(self, level):
        return ShapeQuestion(Rules.level)          # EASY / NORMAL / HARD questions

    # ----- the ball ------------------------------------------------------------
    def update_ball_mark(self):
        b, mk = self.ball, self.marks[0]
        mk.x = b.x
        mk.y = b.cy - b.r - 60
        mk.gate_x = b.x - b.r - 55

    def triggered(self, mark):
        g = self.girl
        if mark.index == 0:
            return self.ball.state == "stop" and self.ball.timer > 0.3
        if mark.index == 1:
            return g.x >= W2_GAP[0] - 70 and g.on_ground
        return g.x >= W2_PILE_X - 110 and g.on_ground

    def on_solved(self, mark):
        a = self.app.audio
        if mark.index == 0:
            b = self.ball
            b.state, b.timer = "pop", 0.0
            burst(self.particles, b.x, b.cy, [PINK, GOLD, (120, 200, 255), (170, 110, 240), WHITE],
                  80, 520, 1.2, 14, 200)
            a.play("pop")
        elif mark.index == 1:
            self.blocks_state, self.blocks_t = "build", 0.0
            for bl in self.blocks:
                bl["sx"], bl["stop"], bl["sang"] = bl["x"], bl["top"], bl["ang"]
            a.play("build")
        else:
            # the pile moves away from the door and builds a little house on the left
            self.pile_state, self.pile_t = "build", 0.0
            hx, gy = W2_HOUSE_X, W2_ROAD
            targets = [(hx - 33, gy, 62), (hx - 33, gy, 30), (hx + 33, gy, 62),      # left wall, door, right wall
                       (hx, gy - 68, 150), (hx + 46, gy - 104, 26),                   # roof, chimney
                       (hx + 33, gy - 24, 26), (hx, gy - 194, 30)]                    # window, flag on top
            for i, (p, (tx, tb, ts)) in enumerate(zip(self.pile, targets)):
                p.update({"sx": p["x"], "sb": p["b"], "ss": p["s"], "tx": float(tx), "tb": float(tb),
                          "ts": float(ts), "delay": i * 0.07, "spin": random.choice([-1, 1]) * random.uniform(5, 9)})
                burst(self.particles, p["x"], p["b"] - p["s"] / 2, [p["col"], WHITE, GOLD], 10, 220, 0.8, 8, 200)
            a.play("magic")

    def resume_x(self, n):
        if n == 2:
            return W2_GAP[1] + 70                 # after the bridge
        return super().resume_x(n)

    def on_wrong(self, mark):
        self.question = None
        mark.state = "gone"
        self.state = "fail"
        self.state_timer = 0.0
        g = self.girl
        if mark.index == 0:                 # the ball rolls into her
            self.ball.state, self.ball.timer = "charge", 0.0
            self.app.audio.play("roll")
        elif mark.index == 1:               # the blocks fall into the crack
            self.blocks_state = "drop"
            g.action = "sad"
            self.app.audio.play("crumble")
        else:                               # the pile falls on her
            self.pile_state = "fall"
            for p in self.pile:
                p["vx"] = random.uniform(-380, -120)
                p["vy"] = random.uniform(-260, -60)
                p["spin"] = random.uniform(-6, 6)
            g.action = "hurt"
            self.app.audio.play("crumble")

    # ----- update --------------------------------------------------------------
    def update(self, dt):
        if self.paused:
            return
        super().update(dt)
        g = self.girl
        self.update_ball(dt)
        self.update_blocks(dt)
        self.update_pile(dt)
        if self.state == "fail":
            self.state_timer += dt
            if self.knock > 0:
                self.knock -= dt
                g.x = max(30, g.x - 260 * dt)
                g.spin = min(80.0, g.spin + 260 * dt)
            if self.state_timer > (1.9 if self.ball.state in ("charge", "back") else 1.3):
                self.lose()
        if self.state == "play":
            self.check_fall_and_hurdles()

    def die(self, sound="thud"):
        """She hit something deadly: the sad screen follows after a moment."""
        g = self.girl
        self.state, self.state_timer = "fail", -0.3
        g.action = "hurt"
        self.app.audio.play(sound)
        self.app.audio.play("wrong")

    def check_fall_and_hurdles(self):
        g = self.girl
        if g.y > GH + 20:                                           # she fell into a chasm
            self.die("splash")
            return
        for x, w, h, _ in W2_HURDLES:                                # she walked into a stone block: she had to JUMP over it
            if x - 8 < g.x < x + w + 8 and g.y > W2_ROAD - h + 22:
                g.x = x - 26 if g.x < x + w / 2 else x + w + 26
                g.vy, g.on_ground = -420.0, False
                self.knock = 0.5
                burst(self.particles, g.x, g.y - 40, [WHITE, GOLD, PINK_LIGHT], 24, 260, 0.7, 9, 300)
                self.die("thud")
                return

    def update_ball(self, dt):
        b, g = self.ball, self.girl
        b.timer += dt
        if b.state == "wait":
            if g.x > 260:
                b.state, b.timer, b.speed = "roll", 0.0, 0.0
                self.app.audio.play("roll")
        elif b.state == "roll":
            b.speed = approach(b.speed, 330, 700 * dt)
            b.x -= b.speed * dt
            if b.x - g.x <= 330:
                b.state, b.timer = "stop", 0.0
                self.app.audio.play("thud")
        elif b.state == "stop":
            b.speed = 0
            b.x += math.sin(b.timer * 18) * 30 * dt * max(0.0, 1 - b.timer * 2)     # little wobble
        elif b.state == "charge":
            b.speed = approach(b.speed, 700, 2200 * dt)
            b.x -= b.speed * dt
            if b.x - b.r <= g.x + 18:
                b.state, b.timer = "back", 0.0
                b.speed = -260
                g.action = "hurt"
                g.vy = -480
                g.on_ground = False
                self.knock = 0.6
                self.app.audio.play("thud")
                burst(self.particles, g.x + 20, g.y - 80, [WHITE, GOLD, PINK_LIGHT], 30, 300, 0.7, 10, 300)
        elif b.state == "back":
            b.speed = approach(b.speed, 0, 400 * dt)
            b.x -= b.speed * dt
        elif b.state == "pop":
            b.scale = 1 + min(1.0, b.timer / 0.35) * 0.35
            b.alpha = max(0, int(255 * (1 - b.timer / 0.35)))
            if b.timer > 0.35:
                b.state = "gone"
        if b.state in ("roll", "charge", "back"):
            b.angle += b.speed * dt / b.r
        if b.state != "gone" and self.marks[0].state == "active":
            self.update_ball_mark()

    def update_blocks(self, dt):
        self.blocks_t += dt
        t = self.blocks_t
        for i, bl in enumerate(self.blocks):
            if self.blocks_state == "float":
                ph = bl["ph"] + self.t * 1.3
                bl["x"] = sum(W2_GAP) / 2 + math.sin(ph) * 70 + math.sin(i * 1.3) * 25
                bl["top"] = 575 + math.cos(ph * 0.8 + i) * 45
                bl["ang"] = math.sin(ph * 1.1) * 0.5
            elif self.blocks_state == "build":
                k = clamp((t - i * 0.08) / 0.7, 0, 1)
                k = 1 - (1 - k) ** 3
                bl["x"] = lerp(bl["sx"], bl["tx"], k)
                bl["top"] = lerp(bl["stop"], bl["ttop"], k)
                bl["ang"] = lerp(bl["sang"], 0, k)
            elif self.blocks_state == "drop":
                bl["vy"] += 1600 * dt
                bl["top"] += bl["vy"] * dt
                bl["ang"] += (i % 5 - 2) * dt
        if self.blocks_state == "build" and not self.platforms and t > 0.08 * (len(self.blocks) - 1) + 0.72:
            # the top row has arrived: she can walk on it
            self.platforms = [(bl["tx"] - bl["w"] / 2, bl["tx"] + bl["w"] / 2, bl["ttop"])
                              for bl in self.blocks if bl["row"] == 0]
            burst(self.particles, sum(W2_GAP) / 2, W2_ROAD - 10, [GOLD, WHITE, PINK_LIGHT], 40, 300, 0.9, 10, 100)
        if self.blocks_state == "build" and t > 0.08 * (len(self.blocks) - 1) + 0.75:
            self.blocks_state = "done"

    def update_pile(self, dt):
        if self.pile_state in ("stand", "built"):
            return
        self.pile_t += dt
        if self.pile_state == "build":
            for p in self.pile:                      # each piece hops over her head to its place in the house
                k = clamp((self.pile_t - p["delay"]) / 1.25, 0.0, 1.0)
                e = k * k * (3 - 2 * k)
                p["x"] = lerp(p["sx"], p["tx"], e)
                p["b"] = lerp(p["sb"], p["tb"], e) - 4 * 190 * k * (1 - k)
                p["s"] = lerp(p["ss"], p["ts"], e)
                p["ang"] = p["spin"] * (1 - e)
                if k >= 1.0 and not p.get("landed"):
                    p["landed"] = True
                    burst(self.particles, p["x"], p["b"] - p["s"] / 2, [p["col"], WHITE, GOLD], 8, 180, 0.7, 7, 120)
            if self.pile_t > 0.07 * 6 + 1.3:
                self.pile_state = "built"
                burst(self.particles, W2_HOUSE_X, W2_ROAD - 90, [GOLD, WHITE, PINK_LIGHT, (150, 220, 255)],
                      46, 330, 1.1, 10, 80)
            return
        for p in self.pile:                          # "fall": the pile drops on her after a wrong answer
            p["vy"] += 1700 * dt
            p["x"] += p["vx"] * dt
            p["b"] += p["vy"] * dt
            p["ang"] += p["spin"] * dt
            if p["b"] > W2_ROAD:                     # pieces land on the road around her
                p["b"], p["vy"], p["vx"], p["spin"] = W2_ROAD, -p["vy"] * 0.3, p["vx"] * 0.6, p["spin"] * 0.5
                if abs(p["vy"]) < 60:
                    p["vy"], p["vx"], p["spin"] = 0, 0, 0
        if self.state == "fail" and self.state_timer > 0.25:
            self.girl.spin = min(80.0, self.girl.spin + 220 * dt)

    # ----- drawing -------------------------------------------------------------
    def draw_block(self, surf, bl, cam):
        w, h = bl["w"], bl["h"]
        s = pygame.Surface((w + 14, h + 14), pygame.SRCALPHA)
        r = pygame.Rect(7, 7, w, h)
        col = bl["col"]
        pygame.draw.rect(s, shade(col, 0.7), r.move(0, 4), border_radius=8)
        pygame.draw.rect(s, col, r, border_radius=8)
        pygame.draw.rect(s, shade(col, 1.3), (r.x + 4, r.y + 3, r.w - 8, 10), border_radius=5)
        pygame.draw.rect(s, WHITE, r, 3, border_radius=8)
        if bl["kind"] != "square":
            pygame.draw.line(s, shade(col, 0.8), (r.x + 8, r.centery), (r.right - 8, r.centery), 3)
        emb = bl.get("emb")
        if emb:                                   # golden symbol like the ones carved on the city wall
            c, k = r.center, min(w, h) * 0.22
            gold = (255, 226, 130)
            if emb == "Circle":
                pygame.draw.circle(s, gold, (c[0], c[1] + 2), int(k * 1.1), 4)
            elif emb == "Square":
                pygame.draw.rect(s, gold, (c[0] - k, c[1] - k + 2, k * 2, k * 2), 4)
            else:
                pygame.draw.polygon(s, gold, [(c[0], c[1] - k * 1.2), (c[0] + k * 1.2, c[1] + k * 0.9),
                                              (c[0] - k * 1.2, c[1] + k * 0.9)], 4)
        if bl["ang"]:
            s = pygame.transform.rotate(s, math.degrees(bl["ang"]))
        surf.blit(s, s.get_rect(center=(int(bl["x"] - cam), int(bl["top"] + h / 2))))

    def draw_pile_piece(self, surf, p, cam):
        x, b, sz = p["x"] - cam, p["b"], p["s"]
        if p["alpha"] <= 0:
            return
        if p["alpha"] < 255:
            layer = pygame.Surface((GW, GH), pygame.SRCALPHA)
        else:
            layer = surf
        if p["kind"] == "cube":
            draw_cube(layer, p["col"], x, b, sz, p["ang"])
        else:
            kind = "Square" if p["kind"] == "square" else "Triangle"
            r = sz / 2 if kind == "Triangle" else sz / 2 / 0.85
            cy = b - sz / 2
            pts = shape_points(kind, x, cy if kind == "Square" else b - r * 0.82, r, p["ang"])
            pygame.draw.polygon(layer, shade(p["col"], 0.7), [(a + 3, c + 4) for a, c in pts])
            pygame.draw.polygon(layer, p["col"], pts)
            pygame.draw.polygon(layer, WHITE, pts, 3)
        if layer is not surf:
            layer.set_alpha(int(p["alpha"]))
            surf.blit(layer, (0, 0))

    def draw_hurdles(self, surf, cam):
        """Stone blocks with a golden city symbol, standing on the road."""
        for x, w, h, emb in W2_HURDLES:
            sx = x - cam
            if not -120 < sx < GW + 120:
                continue
            r = pygame.Rect(int(sx), int(W2_ROAD - h), w, h)
            col = SHAPE_COLORS.get(emb, PINK)
            surf.blit(self.shadow_small, (r.centerx - self.shadow_small.get_width() // 2, W2_ROAD - 8))
            pygame.draw.rect(surf, shade(col, 0.55), r.move(0, 4), border_radius=8)
            pygame.draw.rect(surf, col, r, border_radius=8)
            pygame.draw.rect(surf, WHITE, r, 3, border_radius=8)
            pygame.draw.line(surf, (255, 255, 255), (r.left + 9, r.top + 6), (r.right - 9, r.top + 6), 3)
            amb.draw_emblem(surf, emb, (r.centerx, r.centery + 2), min(w, 56) * 0.24)

    def draw_behind(self, surf, cam):
        self.draw_hurdles(surf, cam)
        if self.blocks_state != "drop" or any(bl["top"] < GH + 50 for bl in self.blocks):
            for bl in self.blocks:
                if -200 < bl["x"] - cam < GW + 200:
                    self.draw_block(surf, bl, cam)
        if self.pile_state in ("stand", "built"):
            for p in self.pile:
                if -200 < p["x"] - cam < GW + 200:
                    self.draw_pile_piece(surf, p, cam)

    def draw_front(self, surf, cam):
        if self.pile_state not in ("stand", "built"):
            for p in self.pile:
                if -200 < p["x"] - cam < GW + 200:
                    self.draw_pile_piece(surf, p, cam)
        b = self.ball
        if b.state == "gone" or not (-300 < b.x - cam < GW + 300):
            return
        # shadow on the road
        sh = pygame.transform.smoothscale(self.shadow, (int(b.r * 1.9), 30))
        surf.blit(sh, (b.x - cam - sh.get_width() / 2, b.ground - 16))
        img = pygame.transform.rotate(self.ball_img, math.degrees(b.angle))
        cx, cy = int(b.x - cam), int(b.cy)
        if b.state == "pop":
            size = int(b.r * 2 * b.scale)
            img = pygame.transform.smoothscale(self.ball_img, (size, size))
            img.set_alpha(b.alpha)
            surf.blit(img, img.get_rect(center=(cx, cy)))
            return
        surf.blit(img, img.get_rect(center=(cx, cy)))
        surf.blit(self.ball_shade, self.ball_shade.get_rect(center=(cx, cy)))

    def draw_debug(self, surf, cam):
        super().draw_debug(surf, cam)
        pygame.draw.line(surf, (255, 0, 255), (W2_GAP[0] - cam, 0), (W2_GAP[0] - cam, GH), 1)
        pygame.draw.line(surf, (255, 0, 255), (W2_GAP[1] - cam, 0), (W2_GAP[1] - cam, GH), 1)


