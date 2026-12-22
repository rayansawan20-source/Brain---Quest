# -*- coding: utf-8 -*-
"""The guardian's puzzle: at the end of every world a guardian blocks the exit.
You do not answer a question - you SOLVE A PUZZLE with the mouse:
    world 1: tap the numbers from the smallest to the biggest
    world 2: watch the shapes, then tap them in the same order
    world 3: put the letters in order to make the word
The LEVEL (EASY / NORMAL / HARD) decides how big the puzzle is.
A puzzle uses the same fields as a normal question (time_left, result, open_timer ...),
so the game scene treats both the same way."""
from .settings import *
from .rules import Rules
from .helpers import *
from .questions import Deck
from .worlds.shape_art import draw_shape, SHAPE_COLORS


class BossPuzzle:
    puzzle = True
    boss = True
    title = "GUARDIAN'S PUZZLE"

    def __init__(self, tier):
        self.tier = max(0, min(2, tier))
        self.options = []
        self.answer = None
        self.hidden = []
        self.penalty = 0
        self.picture = None
        self.shape = None
        self.lines = []
        self.text = ""
        self.time_left = float(Rules.time())
        self.last_tick = None
        self.result = None            # None / "right" / "timeout"
        self.result_timer = 0.0
        self.open_timer = 0.0
        self.shake = {}               # tile -> seconds of shaking
        self.sfx = []                 # sound names the scene should play
        self.tiles = []

    # ----- shared helpers ------------------------------------------------------
    def update(self, dt):
        for k in list(self.shake):
            self.shake[k] -= dt
            if self.shake[k] <= 0:
                del self.shake[k]

    def click(self, pos, panel):
        if self.result or self.open_timer < 0.3:
            return
        self.layout(panel)
        for i, r in enumerate(self.tiles):
            if r.collidepoint(pos):
                self.tap(i)
                return

    def solved_now(self):
        return False

    def done_sound(self):
        """A right tile: a soft note.  The last right tile: the happy arpeggio and the puzzle is solved."""
        if self.solved_now():
            self.result = "right"
            self.sfx.append("puzzle_win")
        else:
            self.sfx.append("puzzle_ok")

    def wobble(self, i):
        return int(math.sin(self.shake[i] * 50) * 8) if i in self.shake else 0

    def draw_tile(self, surf, rect, color, label, size, mouse, enabled=True, edge=WHITE):
        hover = enabled and rect.collidepoint(mouse) and not self.result
        r = rect.inflate(8, 8) if hover else rect
        pygame.draw.rect(surf, tuple(int(c * 0.65) for c in color), r.move(0, 6), border_radius=18)
        pygame.draw.rect(surf, color, r, border_radius=18)
        pygame.draw.rect(surf, edge, r, 4, border_radius=18)
        if label is not None:
            draw_text(surf, label, size, r.center, WHITE, (60, 20, 70), 3)

    def draw_help(self, surf, panel, lines):
        for i, ln in enumerate(lines):
            draw_text(surf, ln, 30 if i == 0 else 24, (panel.centerx - 20, panel.top + 96 + i * 34), WHITE, PINK_DARK, 3)


class NumberOrder(BossPuzzle):
    """World 1: tap the numbers from the smallest to the biggest."""

    def __init__(self, tier):
        super().__init__(tier)
        n = (4, 5, 6)[self.tier]
        lo, hi = ((1, 10), (3, 40), (10, 100))[self.tier]
        self.numbers = random.sample(range(lo, hi), n)
        self.order = sorted(self.numbers)
        self.taken = 0                 # how many you got right in a row

    def solved_now(self):
        return self.taken == len(self.order)

    def layout(self, panel):
        n = len(self.numbers)
        w, gap = 92, 14
        x0 = panel.centerx - (n * w + (n - 1) * gap) // 2 - 20
        self.tiles = [pygame.Rect(x0 + i * (w + gap), panel.top + 190, w, 110) for i in range(n)]

    def tap(self, i):
        if self.numbers[i] in self.order[:self.taken]:
            return
        if self.numbers[i] == self.order[self.taken]:
            self.taken += 1
            self.done_sound()
        else:
            self.sfx.append("puzzle_bad")
            self.taken = 0                         # a mistake: start again
            self.shake[i] = 0.4
            for k in range(len(self.numbers)):
                self.shake[k] = 0.4

    def draw(self, surf, panel, t, mouse):
        self.draw_help(surf, panel, ["Tap the numbers in order", "from the SMALLEST to the BIGGEST"])
        self.layout(panel)
        for i, r in enumerate(self.tiles):
            done = self.numbers[i] in self.order[:self.taken]
            r = r.move(self.wobble(i), 0)
            self.draw_tile(surf, r, GREEN if done else (90, 170, 255), str(self.numbers[i]), 46, mouse, not done)
            if done:
                draw_text(surf, str(self.order.index(self.numbers[i]) + 1), 20, (r.left + 16, r.top + 16), WHITE, (20, 90, 40), 2)
        draw_text(surf, "%d / %d" % (self.taken, len(self.numbers)), 26, (panel.centerx - 20, panel.top + 340), WHITE, PINK_DARK, 3)


class ShapeMemory(BossPuzzle):
    """World 2: the guardian shows shapes one by one - tap them in the same order."""
    KINDS = ["Circle", "Square", "Triangle", "Rectangle"]

    def __init__(self, tier):
        super().__init__(tier)
        n = (3, 4, 5)[self.tier]
        self.seq = [random.choice(self.KINDS) for _ in range(n)]
        self.step = (1.2, 1.0, 0.9)[self.tier]       # seconds that each shape is shown
        self.phase = "watch"
        self.clock = -0.6
        self.taken = 0
        self.last_shown = -1

    def solved_now(self):
        return self.taken == len(self.seq)

    def layout(self, panel):
        w, gap = 118, 18
        x0 = panel.centerx - (4 * w + 3 * gap) // 2 - 20
        self.tiles = [pygame.Rect(x0 + i * (w + gap), panel.top + 270, w, 110) for i in range(4)]

    def update(self, dt):
        super().update(dt)
        if self.result:
            return
        self.clock += dt
        if self.phase == "watch" and self.clock >= 0:
            k = int(self.clock / self.step)
            if k != self.last_shown and k < len(self.seq):
                self.last_shown = k
                self.sfx.append("puzzle_ok")
        if self.phase == "watch" and self.clock >= len(self.seq) * self.step:
            self.phase, self.clock, self.taken = "play", 0.0, 0
        elif self.phase == "again" and self.clock >= 1.2:
            self.phase, self.clock, self.last_shown = "watch", -0.4, -1

    def click(self, pos, panel):
        if self.phase != "play":
            return
        super().click(pos, panel)

    def tap(self, i):
        if self.KINDS[i] == self.seq[self.taken]:
            self.taken += 1
            self.done_sound()
        else:
            self.sfx.append("puzzle_bad")
            self.shake[i] = 0.4
            self.last_shown = -1
            self.phase, self.clock = "again", 0.0           # a mistake: watch it once more

    def draw(self, surf, panel, t, mouse):
        cx = panel.centerx - 20
        if self.phase == "watch":
            self.draw_help(surf, panel, ["WATCH the shapes!", "Remember the order."])
        elif self.phase == "again":
            self.draw_help(surf, panel, ["Oops! Watch again.", ""])
        else:
            self.draw_help(surf, panel, ["Now YOU tap them", "in the same order!"])
        # the stage in the middle: the shape that is shown now
        if self.phase == "watch" and self.clock >= 0:
            k = int(self.clock / self.step)
            if k < len(self.seq) and (self.clock % self.step) < self.step * 0.8:
                draw_shape(surf, self.seq[k], (cx, panel.top + 205), 44, t)
        if self.phase == "play":
            for i in range(len(self.seq)):                       # dots show your progress
                col = GREEN if i < self.taken else WHITE
                pygame.draw.circle(surf, col, (cx - (len(self.seq) - 1) * 18 + i * 36, panel.top + 205), 12)
                pygame.draw.circle(surf, PINK_DARK, (cx - (len(self.seq) - 1) * 18 + i * 36, panel.top + 205), 12, 3)
        self.layout(panel)
        for i, r in enumerate(self.tiles):
            r = r.move(self.wobble(i), 0)
            enabled = self.phase == "play"
            self.draw_tile(surf, r, (255, 235, 250) if enabled else (200, 180, 205), None, 0, mouse, enabled)
            draw_shape(surf, self.KINDS[i], r.center, 28 if self.KINDS[i] != "Rectangle" else 24, t)


class WordBuild(BossPuzzle):
    """World 3: put the letters in the right order to make the word (a clue helps)."""
    WORDS = {0: [("CAT", "A pet that says meow"), ("DOG", "A pet that says woof"), ("SUN", "It shines in the sky"),
                 ("HAT", "You wear it on your head"), ("PIG", "A pink farm animal"), ("COW", "It gives us milk"),
                 ("BEE", "It makes honey"), ("EGG", "A hen lays it")],
             1: [("STAR", "It shines at night"), ("MOON", "It is in the night sky"), ("FISH", "It lives in water"),
                 ("TREE", "It has leaves and a trunk"), ("BIRD", "It can fly and sing"), ("CAKE", "A sweet food for a party"),
                 ("BOOK", "You read it"), ("RAIN", "Water from the clouds"), ("FROG", "It jumps and says ribbit"),
                 ("GOLD", "A shiny yellow treasure")],
             2: [("CASTLE", "A king lives in it"), ("FLOWER", "It grows in a garden"), ("DRAGON", "A big animal with fire"),
                 ("PLANET", "Earth is one of them"), ("ROCKET", "It flies to space"), ("BRIDGE", "You cross a river on it"),
                 ("WINTER", "The coldest season"), ("CRYSTAL", "A shiny stone in a cave")]}

    def __init__(self, tier):
        super().__init__(tier)
        self.word, self.clue = Deck.draw("word%d" % self.tier, self.WORDS[self.tier])
        letters = list(self.word)
        for _ in range(20):
            random.shuffle(letters)
            if "".join(letters) != self.word:
                break
        self.letters = letters
        self.used = []                    # indexes of the tiles you have already used

    def solved_now(self):
        return len(self.used) == len(self.word)

    def layout(self, panel):
        n = len(self.letters)
        w, gap = 74, 12
        x0 = panel.centerx - (n * w + (n - 1) * gap) // 2 - 20
        self.tiles = [pygame.Rect(x0 + i * (w + gap), panel.top + 280, w, 88) for i in range(n)]

    def tap(self, i):
        if i in self.used:
            return
        if self.letters[i] == self.word[len(self.used)]:
            self.used.append(i)
            self.done_sound()
        else:
            self.sfx.append("puzzle_bad")
            self.shake[i] = 0.4
            self.used = []                # a mistake: start the word again

    def draw(self, surf, panel, t, mouse):
        self.draw_help(surf, panel, ["Make the word!", self.clue])
        cx = panel.centerx - 20
        n = len(self.word)
        for i in range(n):                                          # the empty boxes for the word
            r = pygame.Rect(0, 0, 60, 70)
            r.center = (cx - (n - 1) * 36 + i * 72, panel.top + 205)
            pygame.draw.rect(surf, (255, 240, 250), r, border_radius=14)
            pygame.draw.rect(surf, GREEN if i < len(self.used) else PINK_DARK, r, 4, border_radius=14)
            if i < len(self.used):
                draw_text(surf, self.word[i], 40, r.center, GREEN, WHITE, 3)
        self.layout(panel)
        for i, r in enumerate(self.tiles):
            used = i in self.used
            r = r.move(self.wobble(i), 0)
            self.draw_tile(surf, r, (200, 190, 205) if used else PURPLE, None if used else self.letters[i], 44, mouse, not used)


PUZZLES = {1: NumberOrder, 2: ShapeMemory, 3: WordBuild}


def make_boss_puzzle(world_no, tier):
    return PUZZLES[world_no](tier)
