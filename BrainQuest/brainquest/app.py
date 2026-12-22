# -*- coding: utf-8 -*-
"""The App: window, scene switching, save file, fade and mute button."""
from .settings import *
from .helpers import *
from .effects import *
from .ui import *
from .audio import *
from .scene import *
from .progress import Progress
from .rules import Rules
from .game_scene import GameScene
from .scenes import SCENES


# ---------------------------------------------------------------------------
#  APP
# ---------------------------------------------------------------------------
class App:
    def __init__(self):
        os.environ.setdefault("SDL_VIDEO_CENTERED", "1")
        try:
            pygame.mixer.pre_init(44100, -16, 2, 512)
        except Exception:
            pass
        pygame.init()
        try:
            pygame.mixer.init()
        except Exception:
            pass
        self.win_size = (GW, GH)
        self.window = pygame.display.set_mode(self.win_size)
        pygame.display.set_caption(WINDOW_CAPTION)
        self.clock = pygame.time.Clock()
        self.audio = Audio()
        self.puzzle = load_image("ui", "puzzle.png")
        try:
            pygame.display.set_icon(pygame.transform.smoothscale(self.puzzle, (32, 27)))
        except Exception:
            pass
        self._screens = {}
        self._world = {}
        self.world_cls = None             # the world being played (set by the world scene)
        self.just_unlocked = 0
        self.recent_questions = {}        # the last questions of each world, so they do not repeat
        self.resume = False              # True = the next world continues from the saved checkpoint
        self.story_world = 1             # which world the story screen is telling about
        self._girl = None
        self.save = Progress.load()       # open worlds, puzzle pieces, scores (save.json)
        Rules.set(self.save.difficulty)   # easy / normal / hard from the saved settings
        self.highlight = None             # (name, score) just put on the top-5 board
        self.last_result = None           # score card of the world that was just cleared
        self.mouse = None
        self.running = True
        self.next_scene = None
        self.fade = 0.0
        self.fade_dir = 0
        self.toast_text = ""
        self.toast_timer = 0.0
        self.scene = SCENES["start"](self)

    # ----- mute button (top corner of every screen) ---------------------------
    def mute_center(self):
        w = self.win_size[0]
        if isinstance(self.scene, GameScene):
            return w - 100, 40              # next to the pause button
        return w - 42, 40

    def mute_hit(self, pos):
        cx, cy = self.mute_center()
        return pos is not None and (pos[0] - cx) ** 2 + (pos[1] - cy) ** 2 <= 26 * 26

    def draw_mute(self, surf):
        cx, cy = self.mute_center()
        hover = self.mute_hit(self.mouse)
        r = 27 if hover else 25
        pygame.draw.circle(surf, (190, 40, 120), (cx + 2, cy + 3), r)
        pygame.draw.circle(surf, PINK if not self.audio.muted else (170, 150, 170), (cx, cy), r)
        pygame.draw.circle(surf, WHITE, (cx, cy), r, 3)
        # speaker
        pygame.draw.rect(surf, WHITE, (cx - 13, cy - 6, 7, 12))
        pygame.draw.polygon(surf, WHITE, [(cx - 7, cy - 6), (cx + 2, cy - 13), (cx + 2, cy + 13), (cx - 7, cy + 6)])
        if self.audio.muted:
            pygame.draw.line(surf, WHITE, (cx + 6, cy - 6), (cx + 15, cy + 6), 3)
            pygame.draw.line(surf, WHITE, (cx + 15, cy - 6), (cx + 6, cy + 6), 3)
            pygame.draw.line(surf, RED, (cx - 17, cy + 17), (cx + 17, cy - 17), 4)
        else:
            for rr in (8, 14):
                pygame.draw.arc(surf, WHITE, (cx + 2 - rr, cy - rr, rr * 2, rr * 2), -0.9, 0.9, 3)

    # ----- window size follows the picture of each screen --------------------
    def fit_window(self):
        size = self.scene.size
        if size != self.win_size:
            self.win_size = size
            self.window = pygame.display.set_mode(size)

    # ----- assets (loaded once) ---------------------------------------------
    def screen_img(self, name, size=(GW, GH)):
        if name not in self._screens:
            img = load_image("screens", name + ".jpg", alpha=False)
            if img.get_size() != size:
                img = pygame.transform.smoothscale(img, size)
            self._screens[name] = img
        return self._screens[name]

    def world_img(self, name="world1.jpg"):
        if name not in self._world:
            img = load_image(name, alpha=False)
            if img.get_height() != GH:
                img = scale_to_height(img, GH)
            self._world = {name: img}         # keep only one big world picture in memory
        return self._world[name]

    def girl_frames(self):
        if self._girl is None:
            right, left = {}, {}
            for f in os.listdir(os.path.join(IMG, "girl")):
                # girl_NN = her normal frames,  idle_NN = standing with moving hair (100+),  blink_NN = the same with closed eyes (200+)
                names = {"girl_": (5, 0), "idle_": (5, 100), "blink_": (6, 200)}
                pre = next((p for p in names if f.startswith(p)), None)
                if pre and f.endswith(".png"):
                    i = int(f[names[pre][0]:names[pre][0] + 2]) + names[pre][1]
                    img = load_image("girl", f)
                    img = pygame.transform.smoothscale(
                        img, (int(img.get_width() * GIRL_SCALE), int(img.get_height() * GIRL_SCALE)))
                    right[i] = img
                    left[i] = pygame.transform.flip(img, True, False)
            self._girl = (right, left)
        return self._girl

    def story_frames(self):
        """The big, sharp standing girl for the story and ending screens: (open eyes, closed eyes), 12 frames each."""
        if getattr(self, "_story", None) is None:
            self._story = ([load_image("girl", "story_%02d.png" % k) for k in range(12)],
                           [load_image("girl", "storyblink_%02d.png" % k) for k in range(12)])
        return self._story

    # ----- save -------------------------------------------------------------
    def write_save(self):
        self.save.save()

    # ----- scene switching ----------------------------------------------------
    def change(self, scene_cls, fade=True):
        if self.fade_dir != 0:
            return
        if isinstance(scene_cls, str):          # scenes are switched by name, e.g. "menu", "world2"
            scene_cls = SCENES[scene_cls]
        self.next_scene = scene_cls
        if fade:
            self.fade_dir = 1
        else:
            self.scene = scene_cls(self)
            self.next_scene = None
            self.fit_window()

    def toast(self, text):
        self.toast_text = text
        self.toast_timer = 2.4

    # ----- main loop -----------------------------------------------------------
    def run(self):
        while self.running:
            self.step()
        self.write_save()
        pygame.quit()

    def step(self):
        dt = min(self.clock.tick(FPS) / 1000.0, 1 / 30)
        self.mouse = pygame.mouse.get_pos()
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                self.running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_m:
                self.audio.toggle_mute()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.mute_hit(self.mouse):
                self.audio.toggle_mute()
            elif self.fade_dir == 0:
                self.scene.event(e)
        self.scene.update(dt)
        if self.fade_dir == 1:
            self.fade += dt / 0.28
            if self.fade >= 1:
                self.fade = 1
                self.scene = self.next_scene(self)
                self.next_scene = None
                self.fade_dir = -1
                self.fit_window()
        elif self.fade_dir == -1:
            self.fade -= dt / 0.28
            if self.fade <= 0:
                self.fade = 0
                self.fade_dir = 0
        self.toast_timer = max(0.0, self.toast_timer - dt)

        surf = self.window
        self.scene.draw(surf)
        w, h = surf.get_size()
        if self.toast_timer > 0:
            t = text_surface(self.toast_text, 24, WHITE, PURPLE, 3)
            box = t.get_rect(center=(w // 2, h - 75)).inflate(40, 20)
            s = pygame.Surface(box.size, pygame.SRCALPHA)
            pygame.draw.rect(s, (255, 120, 190, 225), s.get_rect(), border_radius=box.h // 2)
            pygame.draw.rect(s, WHITE, s.get_rect(), 3, border_radius=box.h // 2)
            s.set_alpha(int(255 * min(1, self.toast_timer * 3)))
            surf.blit(s, box)
            surf.blit(t, t.get_rect(center=box.center))
        self.draw_mute(surf)
        if self.fade > 0:
            f = pygame.Surface((w, h))
            f.fill((255, 170, 210))
            f.set_alpha(int(self.fade * 255))
            surf.blit(f, (0, 0))
        pygame.display.flip()


