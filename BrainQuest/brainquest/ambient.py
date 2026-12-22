# -*- coding: utf-8 -*-
"""Living-world effects.  Every effect is a small class (an "Ambient") that a world adds to
`self.ambient`.  GameScene calls update() every frame, behind()/front() when drawing and
on_solved() when a question is answered right, so a world only has to say WHICH effects it wants."""
from .settings import *
from .helpers import *
from .effects import Particle, burst
from .worlds.shape_art import SHAPE_COLORS, shade, shape_points


class Ambient:
    """Base class: every method is optional."""

    def update(self, dt, scene):
        pass

    def behind(self, surf, cam, scene):         # drawn after the picture, before the girl
        pass

    def front(self, surf, cam, scene):          # drawn after the girl
        pass

    def on_solved(self, mark, scene):
        pass


# ---------------------------------------------------------------------------
#  WORLD 1 - the forest comes back to life
# ---------------------------------------------------------------------------
class SunLight(Ambient):
    """Soft beams of sunlight that slowly move through the forest, a few leaves that fall and
    floating pollen.  Nothing dark: the picture only gets brighter and livelier."""

    def __init__(self):
        small = pygame.Surface((24, 60), pygame.SRCALPHA)
        for y in range(60):                                          # a soft beam: bright at the top, fading down
            for x in range(24):
                edge = 1 - abs(x - 11.5) / 12
                small.set_at((x, y), (255, 245, 190, int(70 * edge * edge * (1 - y / 60))))
        self.beam = pygame.transform.smoothscale(small, (170, 560))
        self.beams = [{"x": 250 + i * 560, "par": 0.85, "ph": i * 2.1} for i in range(4)]
        self.leaves = [{"x": random.uniform(0, GW), "y": random.uniform(-100, GH), "ph": random.uniform(0, 6.28),
                        "sp": random.uniform(28, 48), "size": random.uniform(6, 9), "col": random.choice([(120, 190, 70), (190, 200, 60), (230, 170, 60)])}
                       for _ in range(6)]
        self.flash = 0.0

    def on_solved(self, mark, scene):
        self.flash = 1.0                                            # a quick warm flash: the magic comes back

    def update(self, dt, scene):
        self.flash = max(0.0, self.flash - dt * 1.6)
        for lf in self.leaves:
            lf["ph"] += dt * 1.6
            lf["y"] += lf["sp"] * dt
            lf["x"] += math.sin(lf["ph"]) * 30 * dt
            if lf["y"] > GH + 20:
                lf["y"], lf["x"] = -20, random.uniform(0, GW)

    def behind(self, surf, cam, scene):
        for b in self.beams:
            sx = (b["x"] - cam * b["par"]) % (GW + 500) - 250
            img = self.beam.copy()
            img.set_alpha(int(150 + 90 * math.sin(scene.t * 0.5 + b["ph"])))
            surf.blit(img, (sx - 85, -30))
        if self.flash > 0:
            fl = pygame.Surface((GW, GH), pygame.SRCALPHA)
            fl.fill((255, 245, 200, int(70 * self.flash)))
            surf.blit(fl, (0, 0))

    def front(self, surf, cam, scene):
        for lf in self.leaves:
            s = lf["size"]
            c, sn = math.cos(lf["ph"] * 1.3), math.sin(lf["ph"] * 1.3)
            pts = [(lf["x"] + c * s * 1.4, lf["y"] + sn * s * 1.4), (lf["x"] - sn * s * 0.6, lf["y"] + c * s * 0.6),
                   (lf["x"] - c * s * 1.4, lf["y"] - sn * s * 1.4), (lf["x"] + sn * s * 0.6, lf["y"] - c * s * 0.6)]
            pygame.draw.polygon(surf, lf["col"], pts)


class Butterflies(Ambient):
    """Magic butterflies that really fly: they flutter all over the screen, swoop up and down,
    fly away from the girl when she comes close, and there are always some near her.
    One golden butterfly waits near the next question to show the way."""
    COLORS = [((255, 120, 190), (255, 220, 240)), ((90, 180, 255), (200, 235, 255)), ((255, 200, 50), (255, 240, 170)),
              ((170, 110, 240), (225, 200, 255)), ((255, 140, 70), (255, 215, 170)), ((90, 210, 140), (200, 245, 215))]

    def __init__(self, x0, x1, n=3, y0=150, y1=480):
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.items = [self.new(random.uniform(x0, x1), i) for i in range(n)]
        self.guide = {"x": 0.0, "y": 200.0, "ph": 0.0}
        self.shown = n
        self.spark = 0.0

    def new(self, x, i):
        return {"x": x, "y": random.uniform(self.y0, self.y1), "ph": random.uniform(0, 6.28), "i": i,
                "sp": random.uniform(55, 95), "dir": random.choice([-1, 1]), "col": self.COLORS[i % len(self.COLORS)],
                "size": random.uniform(10, 14), "turn": random.uniform(1.5, 4.0), "vy": 0.0, "scare": 0.0}

    def update(self, dt, scene):
        g, cam = scene.girl, scene.cam_x
        self.shown = len(self.items)                           # always just a few, never a swarm
        self.spark -= dt
        for i, b in enumerate(self.items[:self.shown]):
            b["ph"] += dt * 11
            b["turn"] -= dt
            if self.spark <= 0 and random.random() < 0.5:             # a tiny trail of light behind her wings
                scene.particles.append(Particle(b["x"], b["y"] + 4, random.uniform(-10, 10), random.uniform(8, 24),
                                                0.9, b["col"][1], random.uniform(2, 3.5), 0))
            if b["turn"] <= 0:                                  # change direction now and then
                b["turn"] = random.uniform(1.5, 4.0)
                b["dir"] = random.choice([-1, -1, 1, 1, 1])
                b["vy"] = random.uniform(-70, 70)
            dx, dy = b["x"] - g.x, b["y"] - (g.y - 80)
            d = math.hypot(dx, dy)
            speed = b["sp"]
            if d < 170:                                         # she is close: fly away fast
                f = (170 - d) / 170
                b["x"] += dx / max(d, 1) * 330 * f * dt
                b["y"] += dy / max(d, 1) * 260 * f * dt - 60 * f * dt
                speed *= 1.8
            b["x"] += b["dir"] * speed * dt
            b["y"] += (b["vy"] + math.sin(b["ph"] * 0.45 + i) * 60) * dt           # soft up and down swoops
            if b["y"] < self.y0 - 40:
                b["vy"] = abs(b["vy"]) + 30
            if b["y"] > self.y1:
                b["vy"] = -abs(b["vy"]) - 30
            if b["x"] < cam - 260 or b["x"] > cam + GW + 260:   # left the screen: come back in from the side she is walking to
                ahead = random.random() < 0.7
                b["x"] = cam + (GW + random.uniform(40, 220) if ahead else -random.uniform(40, 220))
                b["dir"] = -1 if ahead else 1
                b["y"] = random.uniform(self.y0, self.y1)
        if self.spark <= 0:
            self.spark = 0.22
        gd = self.guide
        gd["ph"] += dt
        nxt = next((m for m in scene.marks if m.active), None)
        tx, ty = (nxt.x - 70, nxt.y - 150) if nxt else (scene.PORTAL_GLOW[0] - 90, scene.PORTAL_GLOW[1] - 120)
        if gd["x"] == 0.0:
            gd["x"], gd["y"] = scene.girl.x + 160, 200.0
        gd["x"] += (tx + math.sin(gd["ph"] * 1.7) * 26 - gd["x"]) * min(1.0, dt * 1.1)
        gd["y"] += (ty + math.sin(gd["ph"] * 2.3) * 18 - gd["y"]) * min(1.0, dt * 1.1)

    @staticmethod
    def draw_one(surf, x, y, size, cols, ph, facing=1):
        """Wings are polygons that open and close, with a dark edge and a bright spot."""
        main, light = cols
        s = size
        flap = abs(math.cos(ph))                               # 1 = wings open, 0 = closed
        w = s * (0.18 + 0.95 * flap)
        edge = (max(0, main[0] - 110), max(0, main[1] - 110), max(0, main[2] - 110))
        for side in (-1, 1):
            fore = [(x, y - s * 0.1), (x + side * w * 0.9, y - s * 1.15), (x + side * w * 1.35, y - s * 0.55),
                    (x + side * w * 1.1, y + s * 0.15), (x + side * w * 0.2, y + s * 0.1)]
            hind = [(x, y + s * 0.05), (x + side * w * 1.0, y + s * 0.2), (x + side * w * 0.8, y + s * 0.95),
                    (x + side * w * 0.2, y + s * 0.8)]
            pygame.draw.polygon(surf, main, fore)
            pygame.draw.polygon(surf, light, hind)
            pygame.draw.polygon(surf, edge, fore, 2)
            pygame.draw.polygon(surf, edge, hind, 2)
            if flap > 0.35:
                pygame.draw.circle(surf, WHITE, (int(x + side * w * 0.85), int(y - s * 0.5)), max(2, int(s * 0.16)))
        pygame.draw.ellipse(surf, (60, 35, 75), (int(x - s * 0.12), int(y - s * 0.55), max(3, int(s * 0.24)), int(s * 1.25)))
        pygame.draw.line(surf, (60, 35, 75), (int(x), int(y - s * 0.5)), (int(x - s * 0.3), int(y - s * 0.95)), 2)
        pygame.draw.line(surf, (60, 35, 75), (int(x), int(y - s * 0.5)), (int(x + s * 0.3), int(y - s * 0.95)), 2)

    def front(self, surf, cam, scene):
        for b in self.items[:self.shown]:
            sx = b["x"] - cam
            if -40 < sx < GW + 40:
                k = 0.75 + 0.25 * math.sin(b["ph"] * 0.3 + b["i"])           # the light breathes softly
                halo = glow_dot(30, b["col"][1]).copy()
                halo.set_alpha(int(150 * k))
                surf.blit(halo, (sx - 30, b["y"] - 30))
                self.draw_one(surf, sx, b["y"], b["size"] + 2, b["col"], b["ph"])
        gd = self.guide
        sx = gd["x"] - cam
        if -80 < sx < GW + 80 and scene.state in ("play", "cast"):
            surf.blit(glow_dot(40, (255, 235, 120)), (sx - 40, gd["y"] - 40))
            self.draw_one(surf, sx, gd["y"], 15, ((255, 195, 40), (255, 235, 140)), gd["ph"] * 1.4)


class FlowerBloom(Ambient):
    """After every right answer a patch of flowers grows along the path."""
    COLORS = [(255, 105, 180), (255, 210, 60), (170, 110, 240), (255, 150, 60), (120, 200, 255), (255, 255, 255)]

    def __init__(self):
        self.patches = []                                  # each: {"age": seconds, "flowers": [...]}

    def on_solved(self, mark, scene):
        fl = []
        for i in range(18):
            x = mark.x + random.uniform(-300, 300)
            fl.append({"x": x, "y": scene.ground_at(x) + random.uniform(2, 14), "h": random.uniform(28, 52),
                       "col": random.choice(self.COLORS), "r": random.uniform(8, 12),
                       "delay": i * 0.06 + random.uniform(0, 0.2)})
        self.patches.append({"age": 0.0, "flowers": fl})
        burst(scene.particles, mark.x, scene.ground_at(mark.x) - 40, [(255, 200, 240), GOLD, WHITE], 26, 260, 1.0, 8, 60)

    def update(self, dt, scene):
        for p in self.patches:
            p["age"] += dt

    def behind(self, surf, cam, scene):
        for p in self.patches:
            for f in p["flowers"]:
                sx = f["x"] - cam
                if not -30 < sx < GW + 30:
                    continue
                k = clamp((p["age"] - f["delay"]) / 0.8, 0, 1)
                if k <= 0:
                    continue
                s = (1 - (1 - k) ** 3) * (1 + 0.18 * math.sin(k * math.pi))
                sway = math.sin(scene.t * 2 + f["x"] * 0.05) * 3 * k
                top = (sx + sway, f["y"] - f["h"] * s)
                pygame.draw.line(surf, (50, 150, 70), (sx, f["y"]), top, 4)
                pygame.draw.ellipse(surf, (70, 175, 90), (int(sx + 1), int(f["y"] - f["h"] * s * 0.45), int(14 * s), int(7 * s)))
                r = max(2, int(f["r"] * s))
                for j in range(6):
                    a = j / 6 * math.tau + sway * 0.05
                    pygame.draw.circle(surf, f["col"], (int(top[0] + math.cos(a) * r * 0.95),
                                                         int(top[1] + math.sin(a) * r * 0.95)), max(2, int(r * 0.62)))
                pygame.draw.circle(surf, GOLD, (int(top[0]), int(top[1])), max(2, int(r * 0.5)))


class BounceMushrooms(Ambient):
    """Magic mushrooms on the path: jump on one and it throws her high into the air."""
    H = 46

    def __init__(self, xs):
        self.xs = xs
        self.squash = {x: 0.0 for x in xs}
        self.rects = []

    def update(self, dt, scene):
        g = scene.girl
        if not self.rects:                                       # created once, when the ground is known
            for x in self.xs:
                top = scene.ground_at(x) - self.H
                self.rects.append((x - 36, x + 36, top))
            scene.platforms.extend(self.rects)
        for x in self.xs:
            self.squash[x] = max(0.0, self.squash[x] - dt * 2.6)
        for x0, x1, top in self.rects:
            if g.on_ground and abs(g.y - top) <= 2.5 and x0 <= g.x <= x1 and scene.state == "play":
                g.vy, g.on_ground, g.coyote = -JUMP_SPEED * 1.32, False, 0
                scene.bouncing = True
                self.squash[(x0 + x1) / 2] = 1.0
                scene.app.audio.play("jump")
                burst(scene.particles, g.x, top, [GOLD, WHITE, (255, 150, 200)], 16, 260, 0.8, 8, 200)

    def behind(self, surf, cam, scene):
        for x in self.xs:
            sx = x - cam
            if not -100 < sx < GW + 100:
                continue
            base = scene.ground_at(x) + 2
            k = self.squash[x]
            sq = 1 - 0.28 * math.sin(k * math.pi) if k else 1.0
            surf.blit(glow_dot(62, (255, 140, 170)).copy(), (sx - 62, base - self.H - 40))
            stem = pygame.Rect(0, 0, 30, 34)
            stem.midbottom = (int(sx), int(base))
            pygame.draw.rect(surf, (250, 232, 205), stem, border_radius=12)
            pygame.draw.rect(surf, (215, 190, 160), stem, 3, border_radius=12)
            cw, ch = 84, int(46 * sq)
            cap = pygame.Rect(0, 0, cw, ch)
            cap.midbottom = (int(sx), int(base - 22 - (46 - ch)))
            pygame.draw.ellipse(surf, (190, 35, 70), cap.move(0, 4))
            pygame.draw.ellipse(surf, (235, 65, 95), cap)
            pygame.draw.ellipse(surf, (255, 130, 150), (cap.left + 12, cap.top + 5, 34, max(4, ch // 4)))
            pygame.draw.ellipse(surf, WHITE, cap, 3)
            for dx, dy, r in ((-24, 0.55, 7), (2, 0.3, 8), (24, 0.6, 6), (-4, 0.72, 5)):
                pygame.draw.circle(surf, WHITE, (int(sx + dx), int(cap.top + ch * dy)), r)
            if scene.t % 4 < 0.5 and k == 0:                     # a little hint: it winks with a sparkle
                draw_star(surf, WHITE, (int(sx + 30), int(cap.top - 6)), 6, scene.t)


class GlowLayer(Ambient):
    """Soft pulsing glow on spots that already exist in the picture (mushrooms, crystals).
    The glow gets stronger when she walks by, and bubbles / sparkles float up."""

    def __init__(self, spots, color, spark, base=0.30, bubbles=True, twinkle=False, boost_from=None):
        self.spots = spots                                 # (x, y, w, h) centres in world pixels
        self.color, self.spark = color, spark
        self.base = base
        self.bubbles = bubbles
        self.twinkle = twinkle
        self.boost_from = boost_from                       # spots with x >= this shine extra at the end

    def strength(self, scene):
        return self.base + 0.08 * scene.solved + 0.30 * scene.finale

    def update(self, dt, scene):
        if not self.bubbles:
            return
        gx = scene.girl.x
        for x, y, w, h in self.spots:
            if abs(x - gx) < 230 and random.random() < dt * 2.2:
                scene.particles.append(Particle(x + random.uniform(-w / 3, w / 3), y - h * 0.3,
                                                random.uniform(-14, 14), -random.uniform(40, 85), 1.6,
                                                self.spark, random.uniform(3, 6), -15))

    def behind(self, surf, cam, scene):
        gx, st = scene.girl.x, self.strength(scene)
        for i, (x, y, w, h) in enumerate(self.spots):
            sx = x - cam
            if not -200 < sx < GW + 200:
                continue
            near = clamp(1 - abs(x - gx) / 320, 0, 1)
            pulse = 0.65 + 0.35 * math.sin(scene.t * 2.3 + i * 1.7)
            extra = 1.0
            if self.boost_from and x >= self.boost_from:
                extra = 1 + 0.6 * scene.finale
            r = int(max(w, h) * (0.95 + 0.5 * scene.finale) * extra)
            r = max(14, min(r, 150))
            a = int(255 * clamp((st + 0.45 * near) * pulse * extra, 0, 1))
            gl = glow_dot(r, self.color).copy()
            gl.set_alpha(a)
            surf.blit(gl, (sx - r, y - r))
            if self.twinkle and math.sin(scene.t * 3.1 + i * 2.3) > 0.82:
                draw_star(surf, WHITE, (int(sx), int(y - h * 0.2)), 4 + 6 * (math.sin(scene.t * 3.1 + i * 2.3) - 0.82) / 0.18)


class PortalRays(Ambient):
    """When the last question is solved, beams of light turn around the exit and it opens."""

    def __init__(self, size=560, rays=12):
        self.img = pygame.Surface((size, size), pygame.SRCALPHA)
        c = size // 2
        for i in range(rays):
            a0 = i / rays * math.tau
            a1 = a0 + math.tau / rays * 0.42
            pts = [(c, c), (c + math.cos(a0) * c, c + math.sin(a0) * c), (c + math.cos(a1) * c, c + math.sin(a1) * c)]
            pygame.draw.polygon(self.img, (255, 245, 190, 30), pts)
        self.cache = {}

    def update(self, dt, scene):
        if scene.finale > 0 and random.random() < dt * 6:
            px, py = scene.PORTAL_GLOW
            scene.particles.append(Particle(px + random.uniform(-90, 90), py + random.uniform(20, 160),
                                            random.uniform(-20, 20), -random.uniform(60, 130), 1.5,
                                            random.choice([GOLD, WHITE, (170, 230, 255)]), random.uniform(3, 7), 0))

    def behind(self, surf, cam, scene):
        if scene.finale <= 0:
            return
        px, py = scene.PORTAL_GLOW
        ang = int(scene.t * 18) % 360
        key = ang // 2
        img = self.cache.get(key)
        if img is None:
            img = pygame.transform.rotate(self.img, key * 2)
            self.cache[key] = img
        img = img.copy()
        img.set_alpha(int(255 * clamp(scene.finale, 0, 1)))
        surf.blit(img, img.get_rect(center=(int(px - cam), int(py))))


# ---------------------------------------------------------------------------
#  WORLD 2 - the city of shapes
# ---------------------------------------------------------------------------
class FloatingShapes(Ambient):
    """Shapes drift slowly through the sky behind the houses."""
    KINDS = ["Circle", "Square", "Triangle", "Rectangle", "Square", "Triangle", "Circle", "Rectangle"]

    def __init__(self, n=6, y0=40, y1=250):
        self.items = [{"k": self.KINDS[i % len(self.KINDS)], "x": random.uniform(0, 3000), "y": random.uniform(y0, y1),
                       "r": random.uniform(11, 18), "sp": random.uniform(14, 34), "par": random.uniform(0.18, 0.4),
                       "ph": random.uniform(0, 6.28), "spin": random.uniform(-0.8, 0.8)} for i in range(n)]

    def behind(self, surf, cam, scene):
        span = GW + 260
        for it in self.items:
            sx = (it["x"] - cam * it["par"] + scene.t * it["sp"]) % span - 130
            sy = it["y"] + math.sin(scene.t * 0.9 + it["ph"]) * 16
            ang = scene.t * it["spin"] + it["ph"]
            col = SHAPE_COLORS[it["k"]]
            r = it["r"]
            if it["k"] == "Circle":
                pygame.draw.circle(surf, shade(col, 0.75), (int(sx + 2), int(sy + 3)), int(r))
                pygame.draw.circle(surf, col, (int(sx), int(sy)), int(r))
                pygame.draw.circle(surf, WHITE, (int(sx), int(sy)), int(r), 3)
            else:
                pts = shape_points(it["k"], sx, sy, r, ang)
                pygame.draw.polygon(surf, shade(col, 0.75), [(x + 2, y + 3) for x, y in pts])
                pygame.draw.polygon(surf, col, pts)
                pygame.draw.polygon(surf, WHITE, pts, 3)


def draw_emblem(surf, emb, c, k):
    """The golden circle / square / triangle carved on the stones of Shape City."""
    gold = (255, 226, 130)
    if emb == "Circle":
        pygame.draw.circle(surf, gold, (int(c[0]), int(c[1]) + 1), int(k * 1.1), 3)
    elif emb == "Square":
        pygame.draw.rect(surf, gold, (c[0] - k, c[1] - k + 1, k * 2, k * 2), 3)
    else:
        pygame.draw.polygon(surf, gold, [(c[0], c[1] - k * 1.2), (c[0] + k * 1.2, c[1] + k * 0.9),
                                         (c[0] - k * 1.2, c[1] + k * 0.9)], 3)


class Coins(Ambient):
    """Little golden stars floating in arcs above the hard parts of the road.  Each one is a few extra points."""

    def __init__(self, arcs, value=15):
        self.value = value
        self.coins = []
        for (x0, x1, y, rise, n) in arcs:             # an arc from x0 to x1, n coins, highest point `rise` above y
            for i in range(n):
                t = i / max(1, n - 1)
                self.coins.append([x0 + (x1 - x0) * t, y - 4 * rise * t * (1 - t), False, random.uniform(0, 6.28)])

    def update(self, dt, scene):
        g = scene.girl
        for c in self.coins:
            if not c[2] and abs(c[0] - g.x) < 46 and abs(c[1] - (g.y - 70)) < 62:
                c[2] = True
                scene.keeper.points += self.value
                scene.keeper.popup("+%d" % self.value, c[0] - scene.cam_x, c[1] - 30, GOLD)
                scene.app.audio.play("pop")
                burst(scene.particles, c[0], c[1], [GOLD, WHITE], 8, 160, 0.6, 6, 80)

    def behind(self, surf, cam, scene):
        for x, y, got, ph in self.coins:
            sx = x - cam
            if got or not -30 < sx < GW + 30:
                continue
            bob = math.sin(scene.t * 3 + ph) * 4
            surf.blit(glow_dot(20, (255, 230, 120)), (sx - 20, y + bob - 20))
            draw_star(surf, (255, 190, 40), (sx, y + bob + 1), 12, 0.0)
            draw_star(surf, GOLD, (sx, y + bob), 10, math.sin(scene.t * 2 + ph) * 0.15)


class SkyBlock:
    """A block that floats left and right.  She can ride it and collect the star on top (bonus points)."""
    W, H = 120, 26

    def __init__(self, cx, top, reach, speed, color, phase=0.0, size=None, emb=None, star=True):
        self.cx, self.top, self.reach, self.speed, self.color, self.phase = cx, top, reach, speed, color, phase
        self.x, self.dx = float(cx), 0.0
        self.got = not star                       # no star = a plain stepping stone
        self.emb = emb                            # golden city symbol drawn on a stone block
        if size:
            self.W, self.H = size

    def rect(self):
        return self.x - self.W / 2, self.x + self.W / 2, self.top


class SkyBlocks(Ambient):
    """Optional bonus blocks above the road: they move, she can jump on them, and each carries a star."""

    def __init__(self, blocks):
        self.blocks = blocks
        self.registered = False

    def update(self, dt, scene):
        if not self.registered:
            scene.movers.extend(self.blocks)
            self.registered = True
        g = scene.girl
        for b in self.blocks:
            x0, x1, top = b.rect()
            riding = g.on_ground and abs(g.y - top) <= 2.5 and x0 <= g.x <= x1
            nx = b.cx + math.sin(scene.t * b.speed + b.phase) * b.reach
            b.dx, b.x = nx - b.x, nx
            if riding:
                g.x += b.dx
            if not b.got and math.hypot(g.x - b.x, (g.y - 70) - (b.top - 78)) < 58:
                b.got = True
                scene.keeper.points += 100
                scene.keeper.popup("BONUS +100", b.x - scene.cam_x, b.top - 100, GOLD)
                scene.app.audio.play("pop")
                burst(scene.particles, b.x, b.top - 78, [GOLD, WHITE, PINK_LIGHT], 22, 280, 0.9, 9, 200)

    def behind(self, surf, cam, scene):
        for b in self.blocks:
            sx = b.x - cam
            if not -120 < sx < GW + 120:
                continue
            body = pygame.Rect(int(sx - b.W / 2), int(b.top), b.W, b.H)
            if b.emb:                                                  # stone stepping block with a golden symbol
                pygame.draw.rect(surf, shade(b.color, 0.55), body.move(0, 6), border_radius=10)
                pygame.draw.rect(surf, b.color, body, border_radius=10)
                pygame.draw.rect(surf, WHITE, body, 3, border_radius=10)
                pygame.draw.line(surf, (255, 255, 255), (body.left + 10, body.top + 6), (body.right - 10, body.top + 6), 3)
                draw_emblem(surf, b.emb, body.center, min(b.W, b.H) * 0.22)
                continue
            surf.blit(glow_dot(70, b.color).copy(), (sx - 70, b.top - 40))
            pygame.draw.rect(surf, shade(b.color, 0.7), body.move(0, 5), border_radius=12)
            pygame.draw.rect(surf, b.color, body, border_radius=12)
            pygame.draw.rect(surf, WHITE, body, 3, border_radius=12)
            pygame.draw.line(surf, (255, 255, 255), (body.left + 14, body.top + 6), (body.right - 14, body.top + 6), 3)
            if not b.got:
                bob = math.sin(scene.t * 3 + b.phase) * 5
                surf.blit(glow_dot(36, (255, 235, 120)), (sx - 36, b.top - 78 + bob - 36))
                draw_star(surf, (255, 190, 40), (sx, b.top - 76 + bob), 20, 0.0)
                draw_star(surf, GOLD, (sx, b.top - 78 + bob), 17, math.sin(scene.t * 2) * 0.12)


class CityBuilder(Ambient):
    """Solved obstacles do not just vanish: their shapes fly away and build a small house, tower or castle."""

    def __init__(self, plans):
        self.plans = plans                      # per question: (x, base_y, kind)
        self.built = []                         # {"pieces": [...], "age": s}

    @staticmethod
    def pieces(kind, x, by):
        """(shape, colour, centre x, centre y, w, h) of every piece of a building."""
        if kind == "house":
            return [("rect", (255, 105, 180), x, by - 32, 74, 64), ("tri", (255, 200, 60), x, by - 82, 96, 42),
                    ("circle", (120, 200, 255), x, by - 40, 26, 26), ("rect", (110, 220, 150), x + 24, by - 17, 16, 34)]
        if kind == "tower":
            return [("rect", (170, 110, 240), x, by - 55, 52, 110), ("tri", (255, 150, 60), x, by - 128, 70, 46),
                    ("circle", (255, 235, 130), x, by - 78, 22, 22), ("rect", (120, 200, 255), x, by - 22, 20, 30)]
        return [("rect", (255, 150, 60), x, by - 36, 150, 72), ("rect", (170, 110, 240), x - 62, by - 82, 34, 84),
                ("rect", (170, 110, 240), x + 62, by - 82, 34, 84), ("tri", (255, 105, 180), x - 62, by - 138, 46, 36),
                ("tri", (255, 105, 180), x + 62, by - 138, 46, 36), ("circle", (120, 200, 255), x, by - 44, 30, 30),
                ("rect", (110, 220, 150), x, by - 18, 30, 36)]

    def on_solved(self, mark, scene):
        x, by, kind = self.plans[min(mark.index, len(self.plans) - 1)]
        pcs = []
        for i, (shape, col, cx, cy, w, h) in enumerate(self.pieces(kind, x, by)):
            pcs.append({"shape": shape, "col": col, "tx": cx, "ty": cy, "w": w, "h": h, "sx": mark.x + random.uniform(-40, 40),
                        "sy": mark.y + random.uniform(-60, 20), "delay": i * 0.18})
        self.built.append({"pieces": pcs, "age": 0.0, "x": x, "by": by})
        scene.app.audio.play("build")

    def update(self, dt, scene):
        for b in self.built:
            b["age"] += dt
            if b["age"] > 1.7 and not b.get("pop"):                  # the last piece clicks into place
                b["pop"] = True
                burst(scene.particles, b["x"], b["by"] - 60, [GOLD, WHITE, PINK_LIGHT, (150, 220, 255)], 24, 240, 0.9, 8, 120)

    def behind(self, surf, cam, scene):
        for b in self.built:
            for p in b["pieces"]:
                k = clamp((b["age"] - p["delay"]) / 0.9, 0, 1)
                if k <= 0:
                    continue
                e = 1 - (1 - k) ** 3
                x = lerp(p["sx"], p["tx"], e) - cam
                y = lerp(p["sy"], p["ty"], e) - math.sin(k * math.pi) * 60
                if not -150 < x < GW + 150:
                    continue
                w, h = p["w"] * (0.5 + 0.5 * e), p["h"] * (0.5 + 0.5 * e)
                col = p["col"]
                if p["shape"] == "rect":
                    r = pygame.Rect(0, 0, int(w), int(h))
                    r.center = (int(x), int(y))
                    pygame.draw.rect(surf, col, r, border_radius=4)
                    pygame.draw.rect(surf, WHITE, r, 3, border_radius=4)
                elif p["shape"] == "tri":
                    pts = [(x - w / 2, y + h / 2), (x + w / 2, y + h / 2), (x, y - h / 2)]
                    pygame.draw.polygon(surf, col, pts)
                    pygame.draw.polygon(surf, WHITE, pts, 3)
                else:
                    pygame.draw.circle(surf, col, (int(x), int(y)), max(2, int(w / 2)))
                    pygame.draw.circle(surf, WHITE, (int(x), int(y)), max(2, int(w / 2)), 3)
            if b["age"] > 2.2:                                   # little glow so the new house is easy to see
                surf.blit(glow_dot(60, (255, 240, 170)).copy(), (b["x"] - cam - 60, b["by"] - 150))


# ---------------------------------------------------------------------------
#  WORLD 3 - the cave
# ---------------------------------------------------------------------------
class BatFlock(Ambient):
    """Bats that really fly: there are always several of them in the cave, flapping across the screen,
    and a bigger flock bursts out when she passes certain places."""
    KEEP = 2                                    # bats that always fly around her (only a few!)

    def __init__(self, zones):
        self.zones = list(zones)                # world x where a flock appears
        self.done = set()
        self.bats = []
        self.filled = False

    def make(self, x, y, direction):
        return {"x": x, "y": y, "dir": direction, "sp": random.uniform(120, 230), "ph": random.uniform(0, 6.28),
                "s": random.uniform(11, 16), "base": y, "swoop": random.uniform(0, 6.28), "amp": random.uniform(25, 80)}

    def update(self, dt, scene):
        g, cam = scene.girl, scene.cam_x
        if not self.filled:                                      # start with bats already flying on screen
            self.filled = True
            for i in range(self.KEEP):
                d = random.choice([-1, 1])
                self.bats.append(self.make(cam + random.uniform(0, GW), random.uniform(95, 260), d))
        for z in self.zones:
            if z not in self.done and g.x >= z:
                self.done.add(z)
                for i in range(2):                               # two more bats swoop in from ahead
                    bat = self.make(g.x + 520 + i * 70, random.uniform(80, 230), -1)
                    bat["flock"] = True                      # flock bats disappear once they have flown past
                    self.bats.append(bat)
        for b in self.bats:
            b["ph"] += dt * 17
            b["swoop"] += dt * random.uniform(1.0, 1.6)
            b["x"] += b["dir"] * b["sp"] * dt
            b["y"] = b["base"] + math.sin(b["swoop"]) * b["amp"]
        keep = []
        for b in self.bats:
            if b["x"] < cam - 350 or b["x"] > cam + GW + 350:      # left the screen: re-enter from a side
                if len(self.bats) > self.KEEP and b.get("flock"):
                    continue
                b["dir"] = random.choice([-1, 1])
                b["x"] = cam + (-250 if b["dir"] > 0 else GW + 250)
                b["base"] = random.uniform(95, 260)
                b["sp"] = random.uniform(120, 230)
            keep.append(b)
        self.bats = keep[:self.KEEP + 2]

    def front(self, surf, cam, scene):
        for b in self.bats:
            sx = b["x"] - cam
            if not -80 < sx < GW + 80:
                continue
            s, y, f = b["s"], b["y"], math.sin(b["ph"])        # f: +1 wings up, -1 wings down
            body, edge = (30, 18, 48), (110, 80, 160)
            R = int(s * 3.4)                                   # soft violet light around the bat so it stands out
            halo = glow_dot(R, (170, 120, 255)).copy()
            halo.set_alpha(int(95 + 25 * math.sin(b["ph"] * 0.25)))
            surf.blit(halo, (sx - R, y - R))
            for side in (-1, 1):
                up = f * s * 1.25
                sh = (sx + side * s * 0.25, y - s * 0.1)             # shoulder
                el = (sx + side * s * 1.2, y - s * 0.55 - up * 0.55)   # elbow
                tip = (sx + side * s * 2.7, y - s * 0.2 - up * 1.0)   # wing tip
                pts = [sh, el, tip,
                       (sx + side * s * 2.15, y + s * 0.45 - up * 0.2),   # scalloped back edge
                       (sx + side * s * 1.65, y + s * 0.2 - up * 0.1),
                       (sx + side * s * 1.2, y + s * 0.7 - up * 0.05),
                       (sx + side * s * 0.7, y + s * 0.35),
                       (sx + side * s * 0.25, y + s * 0.5)]
                pygame.draw.polygon(surf, body, pts)
                pygame.draw.polygon(surf, edge, pts, 2)
                pygame.draw.line(surf, edge, el, (sx + side * s * 1.5, y + s * 0.3), 2)
            pygame.draw.ellipse(surf, body, (int(sx - s * 0.32), int(y - s * 0.45), int(s * 0.64), int(s * 1.1)))
            pygame.draw.circle(surf, body, (int(sx), int(y - s * 0.5)), max(3, int(s * 0.3)))
            for side in (-1, 1):                                       # pointy ears and red eyes
                pygame.draw.polygon(surf, body, [(sx + side * s * 0.12, y - s * 0.7), (sx + side * s * 0.34, y - s * 1.0),
                                                 (sx + side * s * 0.4, y - s * 0.62)])
                pygame.draw.circle(surf, (255, 90, 90), (int(sx + side * s * 0.13), int(y - s * 0.52)), 2)
                surf.blit(glow_dot(6, (255, 70, 70)), (sx + side * s * 0.13 - 6, y - s * 0.52 - 6))


class WaterFx(Ambient):
    """A river that really flows and waterfalls that really pour.
    River: two layers of ripple lines drifting at different speeds, slow light patches, sparkles, rings where the fall lands.
    Waterfalls: layers of falling streaks and foam lumps (soft at the sides), a pulsing splash of foam and spray at the bottom."""

    def __init__(self, river, falls):
        self.river = river                      # (x0, x1, y0, y1) of the water she crosses
        self.falls = falls                      # [(x0, x1, y0, y1)] where the water pours down
        w, h = river[1] - river[0], river[3] - river[2]
        self.w, self.h = w, h
        self.rlayer = pygame.Surface((w, h), pygame.SRCALPHA)
        self.flayers = [pygame.Surface((f[1] - f[0], f[3] - f[2]), pygame.SRCALPHA) for f in falls]
        self.rows = []
        for layer, (n, speed) in enumerate(((h // 11, 1.0), (h // 17, 1.9))):      # slow back ripples, faster front ripples
            for k in range(n):
                depth = (k + random.random()) / n
                self.rows.append({"y": depth * h, "depth": depth, "off": random.uniform(0, w),
                                  "sp": (16 + 40 * depth) * speed * random.uniform(0.8, 1.2),
                                  "len": random.uniform(36, 90) * (0.55 + depth), "ph": random.uniform(0, 6.28)})
        self.patches = [{"x": random.uniform(0, w), "y": random.uniform(h * 0.15, h * 0.9), "w": random.uniform(90, 190),
                         "sp": random.uniform(9, 22), "ph": random.uniform(0, 6.28)} for _ in range(5)]
        self.streaks = []
        self.lumps = []
        for f in falls:
            fw, fh = f[1] - f[0], f[3] - f[2]
            n = max(14, fw // 5)
            self.streaks.append([{"x": random.uniform(0, fw), "sp": random.uniform(300, 520), "off": random.uniform(0, 900),
                                  "len": random.uniform(40, 150), "a": random.randint(70, 175), "w": random.choice([1, 2, 2, 3, 4])}
                                 for _ in range(n)])
            self.lumps.append([{"x": random.uniform(0, fw), "sp": random.uniform(190, 330), "off": random.uniform(0, 900),
                                "r": random.uniform(2, 5)} for _ in range(max(6, fw // 14))])
        self.glints = []
        self.rings = []
        self.ring_t = 0.0

    def update(self, dt, scene):
        x0, x1, y0, y1 = self.river
        on_screen = x0 - 80 < scene.cam_x + GW and x1 + 80 > scene.cam_x
        if on_screen and random.random() < dt * 7:
            self.glints.append([random.uniform(x0, x1), random.uniform(y0 + 10, y1 - 10), 0.0])
        self.glints = [[x, y, a + dt] for x, y, a in self.glints if a < 0.9]
        self.ring_t -= dt
        if on_screen and self.ring_t <= 0:                       # rings spread where the big fall lands in the river
            self.ring_t = 0.55
            for f in self.falls:
                if f[3] >= 380 and f[1] - f[0] > 60:
                    self.rings.append([(f[0] + f[1]) / 2 + random.uniform(-18, 18), f[3] + random.uniform(6, 22), 0.0])
        self.rings = [[x, y, a + dt] for x, y, a in self.rings if a < 2.4]

    def behind(self, surf, cam, scene):
        x0, x1, y0, y1 = self.river
        t = scene.t
        w, h = self.w, self.h
        if x1 - cam > -50 and x0 - cam < GW + 50:
            lay = self.rlayer
            lay.fill((0, 0, 0, 0))
            for p in self.patches:                                       # soft light drifting over the water
                px = (p["x"] + t * p["sp"]) % (w + p["w"]) - p["w"] / 2
                al = int(16 + 9 * math.sin(t * 0.8 + p["ph"]))
                pygame.draw.ellipse(lay, (190, 245, 255, al), (px - p["w"] / 2, p["y"] - 9, p["w"], 18))
            for r in self.rows:
                ln = r["len"]
                x = (r["off"] + t * r["sp"]) % (w + ln) - ln                  # the water flows to the right
                a = int(55 + 125 * r["depth"])
                pts = [(x + i * ln / 7, r["y"] + math.sin(t * 2.4 + i * 0.9 + r["ph"]) * (1.0 + 1.6 * r["depth"])) for i in range(8)]
                pygame.draw.lines(lay, (215, 248, 255, a), False, pts, 1 + (r["depth"] > 0.55) + (r["depth"] > 0.85))
            surf.blit(lay, (x0 - cam, y0))
            for gx, gy, age in self.glints:                              # little sparkles on the water
                k = math.sin(age / 0.9 * math.pi)
                if k > 0.15:
                    draw_star(surf, WHITE, (int(gx - cam), int(gy)), 3 + 7 * k, 0.0)
        for gx, gy, age in self.rings:                                   # rings that spread and fade
            k = min(1.0, age / 2.4)
            rw = 24 + k * 190
            rh = rw * 0.17
            ring = pygame.Surface((int(rw * 2) + 6, int(rh * 2) + 6), pygame.SRCALPHA)
            pygame.draw.ellipse(ring, (225, 250, 255, int(150 * (1 - k) ** 1.5)), (3, 3, int(rw * 2), int(rh * 2)), 2)
            surf.blit(ring, (gx - cam - rw - 3, gy - rh - 3))
        for (fx0, fx1, fy0, fy1), lay, sts, lumps in zip(self.falls, self.flayers, self.streaks, self.lumps):
            if fx1 - cam < -50 or fx0 - cam > GW + 50:
                continue
            lay.fill((0, 0, 0, 0))
            fw, fh = fx1 - fx0, fy1 - fy0
            for st in sts:
                u = st["x"] / fw
                fade = min(1.0, u * 6, (1 - u) * 6)                          # soft sides, so it does not look like a box
                y = (st["off"] + t * st["sp"]) % (fh + st["len"]) - st["len"]
                x = st["x"] + math.sin(t * 3 + st["off"]) * 1.2
                pygame.draw.line(lay, (232, 250, 255, int(st["a"] * fade)), (int(x), int(y)), (int(x), int(y + st["len"])), st["w"])
            for lp in lumps:                                                 # lumps of foam falling inside the water
                u = lp["x"] / fw
                y = (lp["off"] + t * lp["sp"]) % (fh + 20) - 10
                pygame.draw.circle(lay, (245, 253, 255, int(150 * min(1.0, u * 6, (1 - u) * 6))), (int(lp["x"]), int(y)), int(lp["r"]))
            surf.blit(lay, (fx0 - cam, fy0))
            if fy1 >= 380:                                                   # splash at the bottom of the big fall
                cx = (fx0 + fx1) / 2 - cam
                k = 0.5 + 0.5 * math.sin(t * 5.3)
                glow = pygame.transform.smoothscale(glow_dot(90, (215, 250, 255)), (int(fw * 1.5), 80))
                glow.set_alpha(int(120 + 60 * k))
                surf.blit(glow, (cx - fw * 0.75, fy1 - 42))
                for i in range(9):                                           # spray jumping out of the foam
                    ph = t * (2.2 + (i % 4) * 0.45) + i * 1.7
                    bx = cx + math.sin(i * 12.9) * fw * 0.48 + math.sin(ph) * 6
                    by = fy1 - 4 - abs(math.sin(ph)) * (10 + (i % 3) * 9)
                    pygame.draw.circle(surf, (240, 252, 255), (int(bx), int(by)), 2 + (i % 3))


class Mist(Ambient):
    """Water spray where the waterfalls hit the river."""

    def __init__(self, points):
        self.points = points                    # (x, y) in world pixels

    def update(self, dt, scene):
        cam = scene.cam_x
        for x, y in self.points:
            if -100 < x - cam < GW + 100 and random.random() < dt * 20:
                scene.particles.append(Particle(x + random.uniform(-45, 45), y, random.uniform(-25, 25), -random.uniform(50, 130),
                                                random.uniform(0.8, 1.5), random.choice([(200, 240, 255), WHITE, (150, 220, 250)]),
                                                random.uniform(3, 7), 120))


class GlowFish(Ambient):
    """Glowing fish jump out of the river now and then and fall back with a little splash."""
    COLORS = [(110, 235, 255), (255, 150, 225), (255, 225, 120)]

    def __init__(self, x0, x1, water_y, n=3):
        self.x0, self.x1, self.y = x0, x1, water_y
        self.sprites = {}
        self.fish = [self.new(1.0 + i * 1.7) for i in range(n)]

    def new(self, wait):
        return {"wait": wait, "t": -1.0, "dur": random.uniform(1.0, 1.3), "x": 0.0, "dir": 1,
                "h": random.uniform(90, 140), "col": random.choice(self.COLORS)}

    def sprite(self, col):
        if col not in self.sprites:
            s = pygame.Surface((70, 34), pygame.SRCALPHA)
            dark = tuple(int(c * 0.55) for c in col)
            pygame.draw.polygon(s, dark, [(2, 17), (22, 3), (22, 31)])                    # tail
            pygame.draw.ellipse(s, col, (14, 5, 54, 24))                                  # body
            pygame.draw.ellipse(s, (255, 255, 255), (22, 8, 34, 8))                       # shiny back
            pygame.draw.polygon(s, dark, [(34, 8), (46, 0), (50, 9)])                     # fin
            pygame.draw.circle(s, (30, 30, 60), (58, 15), 3)                              # eye
            pygame.draw.circle(s, WHITE, (59, 14), 1)
            self.sprites[col] = s
        return self.sprites[col]

    def update(self, dt, scene):
        for f in self.fish:
            if f["t"] < 0:
                f["wait"] -= dt
                if f["wait"] <= 0:
                    f["t"], f["dir"] = 0.0, random.choice([-1, 1])
                    f["x"] = random.uniform(self.x0 + 100, self.x1 - 100)
                    burst(scene.particles, f["x"], self.y, [WHITE, f["col"]], 10, 160, 0.6, 5, 260)
            else:
                f["t"] += dt
                u = f["t"] / f["dur"]
                if int(u * 12) != int((u - dt / f["dur"]) * 12):                          # a sparkle trail
                    x, y = self.pos(f, u)
                    scene.particles.append(Particle(x, y, random.uniform(-20, 20), random.uniform(-10, 30), 0.6, f["col"], 4, 60))
                if u >= 1:
                    x, _ = self.pos(f, 1.0)
                    burst(scene.particles, x, self.y, [WHITE, f["col"]], 12, 180, 0.7, 5, 280)
                    scene.app.audio.play("splash") if scene.x_visible(x) else None
                    f.update(self.new(random.uniform(2.0, 4.5)))

    def pos(self, f, u):
        return f["x"] + f["dir"] * 90 * u, self.y - 4 * f["h"] * u * (1 - u)

    def front(self, surf, cam, scene):
        for f in self.fish:
            if f["t"] < 0:
                continue
            u = min(1.0, f["t"] / f["dur"])
            x, y = self.pos(f, u)
            sx = int(x - cam)
            if not -80 < sx < GW + 80:
                continue
            dy = -4 * f["h"] * (1 - 2 * u) / f["dur"]
            dx = abs(90 / f["dur"])
            ang = math.degrees(math.atan2(-dy, dx))
            img = self.sprite(f["col"])
            if f["dir"] < 0:
                img = pygame.transform.flip(img, True, False)
                ang = -ang
            surf.blit(glow_dot(46, f["col"]), (sx - 46, int(y) - 46))
            img = pygame.transform.rotate(img, ang)
            surf.blit(img, img.get_rect(center=(sx, int(y))))
