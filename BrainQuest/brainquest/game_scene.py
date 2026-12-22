# -*- coding: utf-8 -*-
"""GameScene: the base class of every playable world (physics, questions, HUD)."""
from .settings import *
from .helpers import *
from .effects import *
from .ui import *
from .audio import *
from .scene import *
from .entities import *
from .questions import *
from .scoring import ScoreKeeper
from .rules import Rules
from .picture_art import draw_picture
from . import achievements
from .worlds.shape_art import draw_shape
from .puzzles import make_boss_puzzle
from .guardian import Guardian

NO_KEYS = collections.defaultdict(bool)          # "no key is pressed" (used while a saved world is rebuilt)


class GameScene(Scene):
    """Base class of every playable world.  A world subclasses this and sets the layout below."""
    WORLD_NO = 0
    WORLD_FILE = "world1.jpg"
    WIN_IMG, LOSE_IMG = "win", "lose"
    GROUND = [(0, 500), (5000, 500)]          # (x, y) line the girl walks on
    PLATFORMS = []                            # (x0, x1, top) one-way platforms
    QUESTION_MARKS = []                       # (x, top) of each glowing ?
    START_X, PORTAL_X, PORTAL_GLOW = 120, 4000, (4060, 360)
    BOSS = 3                                  # index of the big question (the normal ones are 0, 1, 2)
    BOSS_BEFORE_EXIT = 340                    # how far in front of the exit the girl stops
    GUARDIAN_FROM_EXIT = 170                  # how far in front of the exit the guardian stands
    MUSIC = "stage_music"                     # music file (assets/sounds) played in this world
    SHOW_MARKS = True                         # draw the glowing ? (a world can hide it)
    FIREFLIES = True                          # little floating lights
    PETALS = True                             # falling pink petals (forest / city)
    STORY = None                              # two short lines shown at the start of the world
    REVIVE = []                               # message after the 1st, 2nd and 3rd right answer
    HINT = "Touch the glowing ? to continue!"
    TIP = "LEFT / RIGHT to walk  -  SPACE to jump  -  find the glowing  ?"

    def __init__(self, app):
        super().__init__(app)
        app.world_cls = type(self)
        self.platforms = list(self.PLATFORMS)
        self.movers = []             # moving platforms (objects with rect() and dx)
        self.ambient = []            # living-world effects (see ambient.py)
        self.finale = 0.0            # 0 -> 1 after the last question: the exit lights up
        self.bouncing = False        # thrown up by a magic mushroom (no short hop)
        self.world = app.world_img(self.WORLD_FILE)
        self.world_w = self.world.get_width()
        self.ground_x = [x for x, _ in self.GROUND]
        self.ground_y = [y for _, y in self.GROUND]
        self.marks = [QuestionMark(x, top, i) for i, (x, top) in enumerate(self.QUESTION_MARKS)]
        self.girl = Girl(self.START_X, self.ground_at(self.START_X))
        self.girl_frames = app.girl_frames()
        self.cam_x = 0.0
        self.particles = []
        self.state = "play"          # play, question, cast, clear, dead
        self.state_timer = 0.0
        self.question = None
        self.q_buttons = []
        self.current = None
        self.solved = 0
        self.flying = []             # puzzle pieces flying to the counter
        self.paused = False
        self.debug = False
        self.jump_buffer = 0.0
        self.jump_held = False
        self.hint_timer = 0.0
        self.pause_btn = Hotspot(circle=(GW - 42, 40, 25))
        self.pause_buttons = [Button((GW // 2, 285), (300, 66), "RESUME", GREEN, 28),
                              Button((GW // 2, 370), (300, 66), "RESTART", ORANGE, 28),
                              Button((GW // 2, 455), (300, 66), "MENU", PINK, 28)]
        self.fireflies = [[random.uniform(0, self.world_w), random.uniform(100, 520),
                           random.uniform(0, 6.28), random.uniform(0.5, 1.5)] for _ in range(55)]
        self.petals = [[random.uniform(0, GW), random.uniform(0, GH), random.uniform(20, 45),
                        random.uniform(0, 6.28)] for _ in range(16)]
        self.puzzle_small = scale_to_height(app.puzzle, 34)
        self.puzzle_ghost = self.puzzle_small.copy()
        self.puzzle_ghost.fill((90, 60, 90, 110), special_flags=pygame.BLEND_RGBA_MULT)
        self.shadow = pygame.Surface((90, 22), pygame.SRCALPHA)
        pygame.draw.ellipse(self.shadow, (0, 0, 0, 80), self.shadow.get_rect())
        self.panel = rounded_panel((700, 440), (255, 228, 242), (255, 160, 208), 40, WHITE, 6)
        self.fade_white = 0.0
        self.keeper = ScoreKeeper()   # points, combo and time for the stars
        # the BIG question after the 3 normal ones: it waits in front of the exit
        self.boss_x = self.PORTAL_X - self.BOSS_BEFORE_EXIT
        self.boss = QuestionMark(self.boss_x, self.ground_at(self.boss_x) - 20, self.BOSS)
        self.boss_done = False
        gx = self.PORTAL_X - self.GUARDIAN_FROM_EXIT                       # the guardian stands in front of her, near the exit
        self.guardian = Guardian(self.WORLD_NO, gx, self.ground_at(gx))
        self.help_half = True         # 50:50 helper - once per world
        self.help_time = True         # +5 seconds helper - once per world
        self.guardian_seen = False
        self.fast_forward = False     # True while a saved world is being rebuilt (no keys, no sounds)
        cp = app.save.checkpoint
        self.resume_cp = cp if (app.resume and cp and cp.get("world") == self.WORLD_NO) else None
        app.resume = False
        app.audio.music(self.MUSIC)

    # ----- world geometry --------------------------------------------------
    def x_visible(self, x):
        return -60 < x - self.cam_x < GW + 60

    def ground_at(self, x):
        xs, ys = self.ground_x, self.ground_y
        i = bisect.bisect_right(xs, x)
        if i <= 0:
            return ys[0]
        if i >= len(xs):
            return ys[-1]
        t = (x - xs[i - 1]) / max(1e-6, xs[i] - xs[i - 1])
        return lerp(ys[i - 1], ys[i], t)

    def all_platforms(self):
        """Fixed platforms plus the ones that move."""
        return self.platforms + [m.rect() for m in self.movers] if self.movers else self.platforms

    def floor_below(self, x, y):
        """Highest surface at or below y."""
        best = self.ground_at(x)
        for x0, x1, top in self.all_platforms():
            if x0 <= x <= x1 and y - 2 <= top < best:
                best = top
        return best

    # ----- input -------------------------------------------------------------
    def event(self, e):
        m = self.app.mouse
        if self.paused:
            if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
                self.paused = False
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
                if self.pause_buttons[0].hit(m):
                    self.app.audio.play("click")
                    self.paused = False
                elif self.pause_buttons[1].hit(m):
                    self.app.audio.play("click")
                    self.app.save.checkpoint = None           # RESTART = start the world again
                    self.app.change(type(self))
                elif self.pause_buttons[2].hit(m):
                    self.app.audio.play("click")
                    self.app.change("menu")
            return
        if e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE and self.state in ("play", "question"):
                self.paused = True
                self.app.audio.play("click")
            elif e.key == pygame.K_F1:
                self.debug = not self.debug
            elif e.key in (pygame.K_SPACE, pygame.K_UP, pygame.K_w):
                self.jump_buffer = 0.14
            elif self.state == "question":
                keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4]
                kps = [pygame.K_KP1, pygame.K_KP2, pygame.K_KP3, pygame.K_KP4]
                if e.key == pygame.K_5:
                    self.use_half()
                elif e.key == pygame.K_6:
                    self.use_time()
                elif e.key in keys:
                    self.answer(keys.index(e.key))
                elif e.key in kps:
                    self.answer(kps.index(e.key))
        elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.pause_btn.hit(m) and self.state in ("play", "question"):
                self.paused = True
                self.app.audio.play("click")
                return
            if self.state == "question":
                if getattr(self.question, "puzzle", False):            # the guardian's puzzle: tap the tiles
                    self.question.click(m, self.panel.get_rect(center=(GW // 2, GH // 2 + 10)))
                    return
                for i, b in enumerate(self.q_buttons):
                    if b.hit(m) and i not in self.question.hidden:
                        self.answer(i)
                if self.help_btns[0].hit(m):
                    self.use_half()
                elif self.help_btns[1].hit(m):
                    self.use_time()

    # ----- questions ---------------------------------------------------------
    def open_question(self, mark):
        self.state = "question"
        self.current = mark
        self.question = self.new_question(mark.index)
        self.question.hidden = []     # answers removed by 50:50
        self.question.penalty = 0     # points spent on helpers
        g = self.girl
        self.help_btns = [Button((GW // 2 - 215, 622), (420, 46), "[5]  REMOVE 2 WRONG ANSWERS  (-1 star)", (90, 170, 255), 18),
                          Button((GW // 2 + 215, 622), (420, 46), "[6]  ADD 5 SECONDS  (-1 star)", PURPLE, 18)]
        g.vx = 0
        cx, cy = GW // 2, GH // 2
        colors = [PINK, ORANGE, (90, 170, 255), PURPLE]
        pos = [(cx - 155, cy + 60), (cx + 155, cy + 60), (cx - 155, cy + 150), (cx + 155, cy + 150)]
        size = 38 if all(len(str(o)) <= 3 for o in self.question.options) else 30
        self.q_buttons = [Button(p, (270, 74), str(o), c, size)
                          for p, o, c in zip(pos, self.question.options, colors)]
        self.app.audio.play("pop")

    def use_half(self):
        """50:50 - two wrong answers disappear (costs 60 points, once per world)."""
        q = self.question
        if not q or getattr(q, "puzzle", False) or q.result or not self.help_half or q.open_timer < 0.3:
            return
        wrong = [i for i, o in enumerate(q.options) if o != q.answer]
        q.hidden = random.sample(wrong, 2)
        self.help_half = False
        q.penalty += 60
        self.keeper.helps += 1
        self.keeper.popup("-1 STAR", GW // 2, 100, RED)
        self.app.audio.play("pop")

    def use_time(self):
        """+5 seconds (costs 40 points, once per world)."""
        q = self.question
        if not q or getattr(q, "puzzle", False) or q.result or not self.help_time or q.open_timer < 0.3:
            return
        q.time_left = min(Rules.time() + 5, q.time_left + 5)
        self.help_time = False
        q.penalty += 40
        self.keeper.helps += 1
        self.keeper.popup("-1 STAR", GW // 2, 100, RED)
        self.app.audio.play("pop")

    def answer(self, idx):
        q = self.question
        if not q or q.result or q.open_timer < 0.3 or idx >= len(q.options) or idx in q.hidden:
            return
        b = self.q_buttons[idx]
        if q.options[idx] == q.answer:
            q.result = "right"
            b.flash = GREEN
            self.app.audio.play("correct")
        else:
            q.result = "wrong"
            b.flash = RED
            b.shake = 0.5
            # show the right answer in green too
            self.q_buttons[q.options.index(q.answer)].flash = GREEN
            self.girl.action = "hurt"
            self.app.audio.play("wrong")

    # ----- save in the middle of a world ---------------------------------------
    def save_checkpoint(self):
        """After every right answer the game remembers: which world, how many answers, points, helpers."""
        self.app.save.checkpoint = {"world": self.WORLD_NO, "solved": self.solved, "keeper": self.keeper.snapshot(),
                                    "half": self.help_half, "time": self.help_time}
        self.app.write_save()

    def resume_x(self, n):
        """Where the girl stands when she continues after n answers (a world can change this)."""
        if n >= 3:
            return self.boss_x - 70
        return self.marks[n - 1].gate_x + 70

    def restore(self, cp):
        """Rebuild the world as it was: the solved obstacles are gone, bridges are built, the girl stands after them."""
        n = max(1, min(3, int(cp["solved"])))
        audio, old_sfx = self.app.audio, self.app.audio.sfx_on
        audio.sfx_on = False
        for i in range(n):
            mk = self.marks[i]
            mk.state = "gone"
            self.solved += 1
            self.on_solved(mk)
            for a in self.ambient:
                a.on_solved(mk, self)
        self.keeper.restore(cp.get("keeper", {}))
        self.help_half, self.help_time = bool(cp.get("half", True)), bool(cp.get("time", True))
        x = float(self.resume_x(n))
        g = self.girl
        g.x, g.y, g.vx, g.vy = x, self.ground_at(x), 0.0, 0.0
        self.cam_x = clamp(x - GW * 0.4, 0, self.world_w - GW)
        self.guardian_seen = n >= 3
        self.fast_forward = True
        for _ in range(420):                              # 7 seconds, so every animation (bridge, house...) is finished
            self.update(1 / 60)
        self.fast_forward = False
        self.particles, self.flying = [], []
        g.vx = 0.0
        self.state = "play"
        audio.sfx_on = old_sfx
        self.app.toast("Welcome back!  %d of 3 answers are done." % n)

    # ----- hooks that other worlds change -------------------------------------
    def make_question(self, level):
        return Question(Rules.level)          # EASY / NORMAL / HARD questions

    def triggered(self, mark):
        return mark.touches(self.girl)

    def on_solved(self, mark):
        pass

    def on_wrong(self, mark):
        self.lose()

    def new_question(self, level):
        """A new question every time: it never repeats one of the last few questions of this world."""
        if level == self.BOSS:
            return make_boss_puzzle(self.WORLD_NO, Rules.level)
        recent = self.app.recent_questions.setdefault(type(self).__name__, [])
        q = self.make_question(level)
        for _ in range(12):
            if q.text + str(getattr(q, "picture", "")) + str(getattr(q, "shape", "")) not in recent:
                break
            q = self.make_question(level)
        recent.append(q.text + str(getattr(q, "picture", "")) + str(getattr(q, "shape", "")))
        del recent[:-8]
        return q

    def lose(self):
        self.state = "dead"
        self.state_timer = 0.0
        self.girl.action = "sad"
        self.question = None
        self.app.audio.stop_music()
        self.app.audio.play("lose")

    # ----- update ------------------------------------------------------------
    def update(self, dt):
        if self.paused:
            return
        if self.resume_cp is not None:                 # continue a half-played world (after the world is fully built)
            cp, self.resume_cp = self.resume_cp, None
            self.restore(cp)
        super().update(dt)
        g = self.girl
        g.anim += dt
        self.keeper.tick(dt, self.state == "play")
        self.jump_buffer = max(0.0, self.jump_buffer - dt)
        self.hint_timer = max(0.0, self.hint_timer - dt)
        keys = NO_KEYS if self.fast_forward else pygame.key.get_pressed()
        self.jump_held = keys[pygame.K_SPACE] or keys[pygame.K_UP] or keys[pygame.K_w]

        if self.state == "play":
            move = (keys[pygame.K_RIGHT] or keys[pygame.K_d]) - (keys[pygame.K_LEFT] or keys[pygame.K_a])
            run = keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]
            target = move * (RUN_SPEED if run else WALK_SPEED)
            accel = (2600 if move else 3200) if g.on_ground else 1700
            g.vx = approach(g.vx, target, accel * dt)
            if move:
                g.facing = 1 if move > 0 else -1
            if self.jump_buffer > 0 and (g.on_ground or g.coyote > 0):
                g.vy = -JUMP_SPEED
                g.on_ground = False
                g.coyote = 0
                self.jump_buffer = 0
                self.app.audio.play("jump")
                for _ in range(6):
                    self.particles.append(Particle(g.x + random.uniform(-15, 15), g.y, random.uniform(-60, 60),
                                                   random.uniform(-60, -10), 0.4, (240, 230, 210), 6, 100))
        elif self.state == "question":
            q = self.question
            q.open_timer += dt
            if getattr(q, "puzzle", False):
                q.update(dt)
                for name in q.sfx:                      # the puzzle asks for its sounds, the scene plays them
                    self.app.audio.play(name)
                q.sfx.clear()
            for b in self.q_buttons:
                b.update(dt)
            if q.result:
                q.result_timer += dt
                if q.result == "right" and q.result_timer > 0.8:
                    mult = self.keeper.multiplier()
                    pts = self.keeper.right(q.time_left, getattr(q, "penalty", 0))
                    self.keeper.popup("+%d" % pts, self.current.x - self.cam_x, self.current.y - 30)
                    if mult > 1:
                        self.keeper.popup("COMBO x%g" % mult, self.current.x - self.cam_x, self.current.y + 20, ORANGE)
                    self.state = "cast"
                    self.state_timer = 0.0
                    g.action = "cast"
                    g.facing = 1
                    if self.current.index != self.BOSS:
                        self.current.vanish(self.particles if self.SHOW_MARKS else [])
                    self.app.audio.play("magic")
                    self.question = None
                    if self.current.index == self.BOSS:                  # the boss is beaten: double points, the exit opens
                        self.keeper.points += pts
                        self.keeper.popup("DOUBLE  +%d" % pts, GW // 2, 150, GOLD)
                        self.boss_done = True
                        burst(self.particles, self.boss_x, self.current.y, [GOLD, WHITE, PINK_LIGHT, (150, 220, 255)], 80, 480, 1.4, 12, 150)
                        self.app.toast("The guardian is gone! The way is open!")
                        self.app.audio.play("guardian_gone")
                    else:
                        self.flying.append([self.current.x - self.cam_x, self.current.y, 0.0, self.solved])
                        self.solved += 1
                        self.on_solved(self.current)
                        for a in self.ambient:
                            a.on_solved(self.current, self)
                        self.save_checkpoint()
                        if self.REVIVE:
                            self.app.toast(self.REVIVE[min(self.solved, len(self.REVIVE)) - 1])
                elif q.result == "wrong" and q.result_timer > 1.1:
                    if self.current.index == self.BOSS:
                        self.question = None
                        self.lose()
                    else:
                        self.on_wrong(self.current)
            else:
                q.time_left -= dt
                sec = math.ceil(q.time_left)
                if sec <= 5 and sec != q.last_tick and q.time_left > 0:
                    q.last_tick = sec
                    self.app.audio.play("tick")
                if q.time_left <= 0:
                    q.time_left = 0
                    self.lose()
        elif self.state == "cast":
            self.state_timer += dt
            if self.state_timer > 1.0:
                g.action = None
                self.state = "play"
        elif self.state == "dead":
            self.state_timer += dt
            if self.state_timer > 1.6:
                self.app.change("lose")
        elif self.state == "clear":
            self.state_timer += dt
            if self.state_timer > 1.4:
                self.fade_white = min(1.0, (self.state_timer - 1.4) / 0.8)
            if self.state_timer > 2.3:
                nxt = min(3, self.WORLD_NO + 1)
                if self.app.save["unlocked"] < nxt:
                    self.app.just_unlocked = nxt
                result = self.keeper.finish()
                result.world_no = self.WORLD_NO
                result.new_best = self.app.save.finish_world(self.WORLD_NO, result)
                self.app.last_result = result
                earned = achievements.check_world(self.app.save, result, self.keeper, self.keeper.helps > 0)
                if earned:
                    self.app.save.save()
                    self.app.toast("NEW BADGE:  " + "  +  ".join(a.title for a in earned))
                self.app.change("win", fade=False)

        if self.state != "play":
            g.vx = approach(g.vx, 0, 3200 * dt)
        self.finale = min(1.0, self.finale + dt / 1.6) if self.solved >= 3 else 0.0
        for a in self.ambient:
            a.update(dt, self)
        self.physics(dt)

        # question marks
        self.guardian.update(dt, self.particles, self.solved >= 3, self.boss_done)
        if self.solved >= 3 and not self.guardian_seen and not self.fast_forward:
            self.guardian_seen = True
            self.app.audio.play("guardian")
        for mk in self.marks:
            mk.update(dt, self.particles if self.SHOW_MARKS else [])
            if self.state == "play" and mk.active and self.triggered(mk):
                self.open_question(mk)
        if self.state == "play" and self.solved >= 3 and not self.boss_done and g.on_ground and g.x >= self.boss_x \
                and not self.flying:
            self.open_question(self.boss)
        # blocked by a question mark that is not solved yet?
        for mk in self.marks:
            if mk.active and g.x >= mk.gate_x - 1 and self.state == "play" and self.hint_timer <= 0 \
                    and abs(g.vx) < 5 and (keys[pygame.K_RIGHT] or keys[pygame.K_d]):
                self.hint_timer = 3.0
                self.app.toast(self.HINT)

        if self.state == "play" and g.x >= self.PORTAL_X and self.solved >= 3 and self.boss_done and not self.flying:
            self.state = "clear"
            self.state_timer = 0.0
            g.action = "happy"
            g.facing = 1
            self.app.audio.stop_music(300)
            self.app.audio.play("portal")
            self.app.audio.play("win")
            burst(self.particles, self.PORTAL_GLOW[0], self.PORTAL_GLOW[1], [GOLD, PINK_LIGHT, WHITE, (150, 220, 255)],
                  90, 520, 1.6, 14, 120)

        target = clamp(g.x - GW * 0.4, 0, self.world_w - GW)
        self.cam_x = lerp(self.cam_x, target, min(1.0, dt * 6))

        self.particles = [p for p in self.particles if p.update(dt)]
        for f in self.flying:
            f[2] += dt
        arrived = [f for f in self.flying if f[2] >= 0.9]
        self.flying = [f for f in self.flying if f[2] < 0.9]
        for _ in arrived:
            self.app.audio.play("pop")
        for ff in self.fireflies:
            ff[2] += dt * ff[3]
        for p in self.petals:
            p[1] += p[2] * dt
            p[0] += math.sin(p[3] + self.t) * 20 * dt
            if p[1] > GH + 10:
                p[0], p[1] = random.uniform(0, GW), -10

    def physics(self, dt):
        g = self.girl
        nx = clamp(g.x + g.vx * dt, 30, self.world_w - 30)
        for mk in self.marks:
            if mk.active and g.x <= mk.gate_x + 1:
                nx = min(nx, mk.gate_x)
        if self.solved < 3:
            nx = min(nx, self.PORTAL_X - 5)
        elif not self.boss_done:
            nx = min(nx, self.boss_x + 20)                  # she cannot pass the boss
        if nx != g.x + g.vx * dt:
            g.vx = 0
        g.x = nx

        was_ground = g.on_ground
        g.vy += GRAVITY * dt
        if g.vy >= 0:
            self.bouncing = False
        if g.vy < 0 and not self.jump_held and not self.bouncing:
            g.vy += GRAVITY * 1.4 * dt          # short hop when the key is released
        g.vy = min(g.vy, MAX_FALL)
        ny = g.y + g.vy * dt
        landed = None
        if g.vy >= 0:
            for x0, x1, top in self.all_platforms():
                step_up = was_ground and 0 <= g.y - top <= 14      # small step up while walking
                if x0 <= g.x <= x1 and ((g.y <= top + 2 and ny >= top) or step_up):
                    if landed is None or top < landed:
                        landed = top
            gy = self.ground_at(g.x)
            if (ny >= gy and g.y <= gy + 28) or (was_ground and landed is None and 0 <= gy - g.y < 12):
                if landed is None or gy < landed:
                    landed = gy
        if landed is not None:
            if not was_ground and g.vy > 650:
                g.land_timer = 0.1
                for _ in range(10):
                    self.particles.append(Particle(g.x + random.uniform(-25, 25), landed,
                                                   random.uniform(-90, 90), random.uniform(-80, -20),
                                                   0.5, (240, 225, 200), 7, 150))
            g.y = landed
            g.vy = 0
            g.on_ground = True
            g.coyote = 0.1
        else:
            g.y = ny
            g.on_ground = False
            g.coyote = max(0.0, g.coyote - dt)
        g.land_timer = max(0.0, g.land_timer - dt)

    # ----- draw --------------------------------------------------------------
    def draw(self, surf):
        cam = int(self.cam_x)
        surf.blit(self.world, (-cam, 0))
        g = self.girl
        for a in self.ambient:
            a.behind(surf, cam, self)

        for x, y, ph, sp in (self.fireflies if self.FIREFLIES else []):
            sx = x - cam + math.sin(ph) * 20
            if -20 < sx < GW + 20:
                r = int(4 + 3 * (math.sin(ph * 3) + 1))
                surf.blit(glow_dot(r, (230, 255, 150)), (sx - r, y + math.cos(ph) * 14 - r))

        if self.solved >= 3:
            r = int(125 + math.sin(self.t * 3) * 8)                     # soft light at the exit, not a bright blob
            gl = glow_dot(r, (255, 246, 210)).copy()
            gl.set_alpha(int(105 * self.finale))
            surf.blit(gl, (self.PORTAL_GLOW[0] - cam - r, self.PORTAL_GLOW[1] - r))

        self.draw_behind(surf, cam)
        for mk in (self.marks if self.SHOW_MARKS else []):
            mk.draw(surf, cam)
        self.guardian.draw(surf, cam)

        # shadow
        fy = self.floor_below(g.x, g.y)
        k = clamp(1 - (fy - g.y) / 300, 0.3, 1)
        sh = pygame.transform.smoothscale(self.shadow, (int(90 * k), int(22 * k)))
        surf.blit(sh, (g.x - cam - sh.get_width() / 2, fy - sh.get_height() / 2))

        idx = g.frame_index()
        frames = self.girl_frames[0] if g.facing > 0 else self.girl_frames[1]
        img = frames.get(idx, frames[3])
        bob = math.sin(self.t * 3) * 1.5 if idx == 3 else 0
        if g.action == "happy":
            bob = -abs(math.sin(self.t * 6)) * 26
        if g.spin:
            # knocked over: turn around her feet
            img = pygame.transform.rotate(img, g.spin)
            surf.blit(img, img.get_rect(midbottom=(int(g.x - cam), int(g.y + 4 + abs(g.spin) * 0.25))))
        else:
            surf.blit(img, (g.x - cam - img.get_width() / 2, g.y - img.get_height() + 4 + bob))
        self.draw_front(surf, cam)
        for a in self.ambient:
            a.front(surf, cam, self)

        for p in self.particles:
            p.draw(surf, cam)
        for x, y, _, ph in (self.petals if self.PETALS else []):
            pygame.draw.ellipse(surf, (255, 190, 215), (int(x), int(y), int(9 + 3 * math.sin(ph + self.t * 3)), 6))

        if self.debug:
            self.draw_debug(surf, cam)
        self.draw_hud(surf)
        if self.state == "question" and self.question:
            self.draw_question(surf)
        if self.state == "dead":
            dim = pygame.Surface((GW, GH), pygame.SRCALPHA)
            dim.fill((40, 0, 50, int(min(1, self.state_timer / 1.2) * 150)))
            surf.blit(dim, (0, 0))
            draw_text(surf, "OH NO!", 70, (GW // 2, GH // 2 - 40))
        if self.fade_white > 0:
            w = pygame.Surface((GW, GH))
            w.fill(WHITE)
            w.set_alpha(int(self.fade_white * 255))
            surf.blit(w, (0, 0))
        if self.paused:
            self.draw_pause(surf)

    def draw_behind(self, surf, cam):
        pass

    def draw_front(self, surf, cam):
        pass

    def draw_debug(self, surf, cam):
        pygame.draw.lines(surf, (255, 0, 0), False, [(x - cam, y) for x, y in self.GROUND], 2)
        for x0, x1, top in self.all_platforms():
            pygame.draw.line(surf, (0, 120, 255), (x0 - cam, top), (x1 - cam, top), 3)
        for mk in self.marks:
            pygame.draw.line(surf, (255, 255, 0), (mk.gate_x - cam, 0), (mk.gate_x - cam, GH), 2)
        pygame.draw.line(surf, (0, 255, 0), (self.PORTAL_X - cam, 0), (self.PORTAL_X - cam, GH), 2)
        draw_text(surf, f"x={self.girl.x:.0f}  y={self.girl.y:.0f}", 20, (GW // 2, 22), WHITE, (0, 0, 0), 2)

    def slot_pos(self, i):
        return 30 + i * 48, 20

    def draw_hud(self, surf):
        panel = pygame.Surface((236, 58), pygame.SRCALPHA)
        pygame.draw.rect(panel, (255, 255, 255, 160), panel.get_rect(), border_radius=29)
        pygame.draw.rect(panel, (*PINK, 255), panel.get_rect(), 3, border_radius=29)
        surf.blit(panel, (14, 11))
        filled = self.solved - len(self.flying)
        for i in range(3):
            x, y = self.slot_pos(i)
            surf.blit(self.puzzle_small if i < filled else self.puzzle_ghost, (x + 8, y + 3))
        draw_text(surf, f"{filled}/3", 24, (212, 40), GREEN if filled >= 3 else PINK_DARK, WHITE, 2)
        for sx, sy, t, slot in self.flying:
            k = min(1.0, t / 0.9)
            ex, ey = self.slot_pos(slot)
            x = lerp(sx, ex + 25, k * k)
            y = lerp(sy, ey + 20, k) - math.sin(k * math.pi) * 120
            img = scale_to_height(self.app.puzzle, int(lerp(80, 34, k)))
            surf.blit(img, img.get_rect(center=(int(x), int(y))))
        self.draw_score(surf)
        cx, cy, r = self.pause_btn.circle
        pygame.draw.circle(surf, PINK, (cx, cy), r)
        pygame.draw.circle(surf, WHITE, (cx, cy), r, 3)
        pygame.draw.rect(surf, WHITE, (cx - 8, cy - 9, 5, 18), border_radius=2)
        pygame.draw.rect(surf, WHITE, (cx + 3, cy - 9, 5, 18), border_radius=2)
        if self.STORY and 0.4 < self.t < 7.5 and self.state in ("play", "cast"):
            k = min(clamp((self.t - 0.4) / 0.6, 0, 1), clamp(7.5 - self.t, 0, 1))
            box = pygame.Surface((640, 92), pygame.SRCALPHA)
            pygame.draw.rect(box, (255, 255, 255, 215), box.get_rect(), border_radius=30)
            pygame.draw.rect(box, (*PURPLE, 255), box.get_rect(), 4, border_radius=30)
            box.set_alpha(int(255 * k))
            surf.blit(box, (GW // 2 - 320, 112 - int((1 - k) * 20)))
            for i, ln in enumerate(self.STORY):
                draw_text(surf, ln, 25 if i else 28, (GW // 2, 140 + i * 34 - int((1 - k) * 20)), PINK_DARK if i == 0 else PURPLE,
                          None, 0, int(255 * k))
        if self.t < 7 and self.state == "play":
            a = int(255 * clamp(7 - self.t, 0, 1))
            draw_text(surf, self.TIP, 22,
                      (GW // 2, GH - 30), WHITE, PURPLE, 3, a)

    def draw_score(self, surf):
        """Score pill next to the puzzle counter, the combo badge and the floating +points."""
        k = self.keeper
        pill = pygame.Surface((196, 58), pygame.SRCALPHA)
        pygame.draw.rect(pill, (255, 255, 255, 160), pill.get_rect(), border_radius=29)
        pygame.draw.rect(pill, (*PURPLE, 255), pill.get_rect(), 3, border_radius=29)
        surf.blit(pill, (262, 11))
        draw_star(surf, GOLD, (292, 40), 14, self.t)
        draw_text(surf, "SCORE", 14, (368, 28), PURPLE, None)
        draw_text(surf, str(k.points), 26, (368, 50), PINK_DARK, WHITE, 2)
        if k.streak >= 1:
            draw_text(surf, "x%.2g" % k.multiplier(), 22, (486, 40), ORANGE, WHITE, 2)
        draw_stars_row(surf, (360, 88), max(1, 3 - k.helps), 3, 12, 34, self.t)      # stars you still keep
        for text, x, y, age, col in k.popups:
            a = int(255 * clamp(1.6 - age, 0, 1))
            draw_text(surf, text, 40 if text[0] == "+" else 26, (x, y - age * 70), col, WHITE, 3, a)

    def draw_question(self, surf):
        q = self.question
        dim = pygame.Surface((GW, GH), pygame.SRCALPHA)
        dim.fill((70, 0, 60, int(min(1, q.open_timer * 4) * 130)))
        surf.blit(dim, (0, 0))
        pop = min(1.0, q.open_timer / 0.25)
        pop = 1 - (1 - pop) ** 3
        panel = self.panel
        if pop < 1:
            panel = pygame.transform.smoothscale(panel, (max(1, int(700 * (0.5 + 0.5 * pop))),
                                                         max(1, int(440 * (0.5 + 0.5 * pop)))))
        r = panel.get_rect(center=(GW // 2, GH // 2 + 10))
        surf.blit(panel, r)
        if pop < 1:
            return
        cx, top = GW // 2, r.top
        # decorations
        for i, (dx, dy) in enumerate([(-320, -190), (320, 190), (-320, 190), (320, -190)]):
            draw_heart(surf, (255, 120, 180) if i % 2 else (255, 255, 255), (cx + dx, GH // 2 + 10 + dy),
                       14 + 2 * math.sin(self.t * 4 + i))
        draw_star(surf, GOLD, (r.left + 40, top + 40), 16, self.t)
        # ribbon title
        rib = pygame.Rect(0, 0, 330, 50)
        rib.center = (cx, top)
        pygame.draw.rect(surf, PINK_DARK, rib.move(0, 4), border_radius=25)
        pygame.draw.rect(surf, PINK, rib, border_radius=25)
        pygame.draw.rect(surf, WHITE, rib, 3, border_radius=25)
        if getattr(q, "boss", False):
            pulse = 0.5 + 0.5 * math.sin(self.t * 6)
            rib = pygame.Rect(0, 0, 400, 56)
            rib.center = (cx, top)
            pygame.draw.rect(surf, (140, 20, 40), rib.move(0, 5), border_radius=28)
            pygame.draw.rect(surf, (235, 60, 70), rib, border_radius=28)
            pygame.draw.rect(surf, (255, int(200 + 55 * pulse), 90), rib, 4, border_radius=28)
            draw_text(surf, "GUARDIAN'S PUZZLE", 30, rib.center, WHITE, (140, 20, 40), 3)
            draw_text(surf, "DOUBLE POINTS", 18, (cx, top + 44), (200, 50, 80), None)
            q.draw(surf, r, self.t, self.app.mouse)
        else:
            draw_text(surf, f"QUESTION {self.current.index + 1} OF 3", 26, rib.center, WHITE, PINK_DARK, 2)
        if getattr(q, "boss", False):
            pass
        elif getattr(q, "picture", None):
            draw_text(surf, q.text, 34, (cx - 20, top + 62), WHITE, PINK_DARK, 4)
            draw_picture(surf, q.picture, (cx, top + 172), self.t)
        elif getattr(q, "shape", None):
            draw_text(surf, q.text, 30, (cx - 20, top + 62), WHITE, PINK_DARK, 4)
            draw_shape(surf, q.shape, (cx, top + 172), 54, self.t)
        elif getattr(q, "lines", None):
            for i, ln in enumerate(q.lines):
                draw_text(surf, ln, 40, (cx - 10, top + 110 + i * 56), WHITE, PINK_DARK, 4)
        else:
            draw_text(surf, q.text, 70, (cx, top + 115), WHITE, PINK_DARK, 5)
        # timer
        if True:
            tx, ty, tr = r.right - 64, top + 64, 36
            k = q.time_left / Rules.time()
            col = GREEN if k > 0.5 else (GOLD if k > 0.25 else RED)
            pygame.draw.circle(surf, WHITE, (tx, ty), tr + 4)
            pygame.draw.circle(surf, (255, 230, 240), (tx, ty), tr)
            if k > 0:
                pts = [(tx, ty)] + [(tx + tr * math.sin(a), ty - tr * math.cos(a))
                                    for a in [i / 40 * math.tau * k for i in range(41)]]
                pygame.draw.polygon(surf, col, pts)
            pygame.draw.circle(surf, WHITE, (tx, ty), tr - 12)
            big = q.time_left <= 5 and not q.result
            draw_text(surf, str(max(0, math.ceil(q.time_left))), 30 if big and int(self.t * 4) % 2 else 24,
                      (tx, ty), RED if big else PINK_DARK, None)
        for i, b in enumerate(self.q_buttons):
            if i in q.hidden:
                continue
            br = b.draw(surf, self.app.mouse, hover_ok=q.result is None)
            draw_text(surf, str(i + 1), 16, (br.left + 24, br.top + 17), WHITE, (0, 0, 0), 2)
        if q.result is None and not getattr(q, "puzzle", False):                                  # helpers (each can be used once per world)
            draw_text(surf, "HELP  (once per world)  -  each one takes away 1 STAR", 17, (cx, 589), WHITE, (90, 20, 80), 3)
            for ok, b in zip((self.help_half, self.help_time), self.help_btns):
                if ok:
                    b.draw(surf, self.app.mouse)
        if q.result == "right":
            draw_text(surf, "GREAT JOB!", 40, (cx, r.bottom - 16), WHITE, GREEN, 4)
        elif q.result == "wrong":
            draw_text(surf, "OOPS! WRONG ANSWER", 36, (cx, r.bottom - 16), WHITE, RED, 4)

    def draw_pause(self, surf):
        dim = pygame.Surface((GW, GH), pygame.SRCALPHA)
        dim.fill((60, 0, 50, 150))
        surf.blit(dim, (0, 0))
        panel = rounded_panel((420, 400), (255, 228, 242), (255, 160, 208), 36)
        surf.blit(panel, panel.get_rect(center=(GW // 2, GH // 2 + 25)))
        draw_text(surf, "PAUSED", 48, (GW // 2, 200))
        for b in self.pause_buttons:
            b.draw(surf, self.app.mouse)


