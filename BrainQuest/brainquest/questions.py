# -*- coding: utf-8 -*-
"""Questions: math (world 1), shapes (world 2) and riddles (world 3)."""
from .settings import *
from .rules import Rules
from .helpers import *
from .worlds.shape_art import SHAPE_SIDES


class Deck:
    """Shuffled pools: every question is used once before any comes back."""
    _decks = {}

    @classmethod
    def draw(cls, key, pool):
        deck = cls._decks.get(key)
        if not deck:
            deck = list(pool)
            random.shuffle(deck)
            cls._decks[key] = deck
        return deck.pop()


class Question:
    """World 1 (forest): numbers.  The LEVEL (Rules.level) decides how hard the questions are:
    EASY = small numbers, NORMAL = medium, HARD = big numbers and 2-step sums.  Each level has its own kinds of question."""

    def __init__(self, tier):
        tier = max(0, min(2, tier))
        self.lines = None
        ans, text, opts = getattr(self, "k_%s_%d" % (random.choice(self.KINDS[tier]), tier))()
        self.options = list(opts)
        random.shuffle(self.options)
        self.answer = ans
        self.text = text
        self.time_left = float(Rules.time())
        self.last_tick = None
        self.result = None           # None / "right" / "wrong" / "timeout"
        self.result_timer = 0.0
        self.open_timer = 0.0

    KINDS = {0: ["add", "add", "sub", "big", "small", "next", "missing"],
             1: ["add", "sub", "times", "big", "next", "missing"],
             2: ["add", "sub", "times", "twostep", "next", "missing"]}

    # ----- EASY: numbers up to about 15 ---------------------------------------------
    def k_add_0(self):
        a, b = random.randint(1, 9), random.randint(1, 5)
        return a + b, f"{a} + {b} = ?", self.near(a + b, 3)

    def k_sub_0(self):
        a = random.randint(4, 12)
        b = random.randint(1, a - 2)
        return a - b, f"{a} - {b} = ?", self.near(a - b, 3)

    def k_big_0(self):
        return self.compare(1, 20, True)

    def k_small_0(self):
        return self.compare(1, 20, False)

    def k_next_0(self):
        step = random.choice([1, 1, 2])
        a = random.randint(1, 6)
        return a + 3 * step, f"{a} , {a + step} , {a + 2 * step} , ?", self.near(a + 3 * step, 3)

    def k_missing_0(self):
        a = random.randint(1, 6)
        return a + 1, f"{a} , ? , {a + 2} , {a + 3}", self.near(a + 1, 3)

    # ----- NORMAL: numbers up to about 30, the times tables of 2 to 5 -------------------
    def k_add_1(self):
        a, b = random.randint(8, 20), random.randint(3, 12)
        return a + b, f"{a} + {b} = ?", self.near(a + b, 5)

    def k_sub_1(self):
        a = random.randint(12, 30)
        b = random.randint(3, a - 3)
        return a - b, f"{a} - {b} = ?", self.near(a - b, 5)

    def k_times_1(self):
        a, b = random.randint(2, 5), random.randint(2, 5)
        return a * b, f"{a} x {b} = ?", self.near(a * b, 6)

    def k_big_1(self):
        return self.compare(5, 40, random.random() < 0.5)

    def k_next_1(self):
        step = random.choice([2, 5, 10])
        a = random.randint(1, 4) * step
        return a + 3 * step, f"{a} , {a + step} , {a + 2 * step} , ?", self.near(a + 3 * step, step)

    def k_missing_1(self):
        step = random.choice([2, 5])
        a = random.randint(1, 6) * step
        return a + step, f"{a} , ? , {a + 2 * step} , {a + 3 * step}", self.near(a + step, step)

    # ----- HARD: big numbers, the times tables up to 9, sums with two steps -------------------
    def k_add_2(self):
        a, b = random.randint(20, 60), random.randint(15, 39)
        return a + b, f"{a} + {b} = ?", self.near(a + b, 10)

    def k_sub_2(self):
        a = random.randint(40, 95)
        b = random.randint(12, a - 10)
        return a - b, f"{a} - {b} = ?", self.near(a - b, 10)

    def k_times_2(self):
        a, b = random.randint(3, 9), random.randint(4, 9)
        return a * b, f"{a} x {b} = ?", self.near(a * b, 10)

    def k_twostep_2(self):
        a, b = random.randint(10, 30), random.randint(5, 15)
        c = random.randint(2, a + b - 5)
        if random.random() < 0.5:
            return a + b - c, f"{a} + {b} - {c} = ?", self.near(a + b - c, 8)
        return a - c + b if a > c else a + b - c, f"{a} - {c} + {b} = ?" if a > c else f"{a} + {b} - {c} = ?", \
            self.near(a - c + b if a > c else a + b - c, 8)

    def k_next_2(self):
        step = random.choice([3, 4, 6, 7, 8, 9])
        a = random.randint(1, 5) * step
        return a + 3 * step, f"{a} , {a + step} , {a + 2 * step} , ?", self.near(a + 3 * step, step)

    def k_missing_2(self):
        step = random.choice([3, 4, 6, 7])
        a = random.randint(1, 5) * step
        return a + step, f"{a} , ? , {a + 2 * step} , {a + 3 * step}", self.near(a + step, step)

    # ----- helpers --------------------------------------------------------------------
    def compare(self, lo, hi, biggest):
        opts = set()
        while len(opts) < 4:
            opts.add(random.randint(lo, hi))
        self.lines = ["Which number is", "the BIGGEST?" if biggest else "the SMALLEST?"]
        return (max(opts) if biggest else min(opts)), " ".join(self.lines), opts

    @staticmethod
    def near(ans, spread):
        """The right answer plus 3 different wrong ones that are close to it (never negative)."""
        opts = {ans}
        spread = max(3, spread)
        while len(opts) < 4:
            d = ans + random.choice([-1, 1]) * random.randint(1, spread)
            if d >= 0:
                opts.add(d)
        return opts




class ShapeQuestion:
    """Shape questions (world 2): only circle, square, rectangle and triangle - their names, sides and corners.
    Each question is a random kind taken from the kinds of its level, so every game is different."""
    SHAPES = ["Circle", "Square", "Rectangle", "Triangle"]
    CORNERS = {"Circle": 0, "Triangle": 3, "Square": 4, "Rectangle": 4}

    def __init__(self, level):
        self.shape = None
        self.lines = None
        self.picture = None
        self.options = list(self.SHAPES)
        self.hard = level >= 2
        self.easy = level <= 0
        kinds = {0: ["name", "name", "count", "round", "nocorner"],                                  # EASY
                 1: ["sides", "sides", "corners", "corners", "three_sides", "different", "count"],   # NORMAL
                 2: ["describe", "describe", "next", "three_corners", "sides_text", "corners_text", "different"]}[max(0, min(level, 2))]   # HARD
        ans = getattr(self, "k_" + random.choice(kinds))()
        random.shuffle(self.options)
        self.answer = ans
        self.time_left = float(Rules.time())
        self.last_tick = None
        self.result = None
        self.result_timer = 0.0
        self.open_timer = 0.0
        self.hidden = []
        self.penalty = 0

    # ----- level 0 -----------------------------------------------------------
    def k_name(self):                                     # what shape is this?
        self.shape = random.choice(self.SHAPES)
        self.text = "What shape is this?"
        return self.shape

    def k_count(self):                                    # count one kind of shape in a row
        target = random.choice(self.SHAPES)
        ban = {"Square": "Rectangle", "Rectangle": "Square"}.get(target)       # a square is also a kind of rectangle: do not mix them
        others = [s for s in self.SHAPES if s != target and s != ban]
        k = random.randint(1, 3 if self.easy else 4)
        row = [target] * k + [random.choice(others) for _ in range(random.randint(1, 4 - k) if self.easy else random.randint(2, 6 - k))]
        random.shuffle(row)
        self.picture = ("pattern", row)
        self.text = "How many %ss?" % target
        self.options = [str(n) for n in random.sample(range(1, 7), 4)]
        if str(k) not in self.options:
            self.options[0] = str(k)
        return str(k)

    def k_round(self):
        self.lines = ["Which shape is ROUND?"]
        self.text = self.lines[0]
        return "Circle"

    def k_nocorner(self):
        self.lines = ["Which shape has", "NO corners?"]
        self.text = " ".join(self.lines)
        return "Circle"

    # ----- level 1 -----------------------------------------------------------
    def k_sides(self):                                    # how many sides does this shape have?
        self.shape = random.choice(["Triangle", "Square", "Rectangle"])
        self.text = "How many SIDES?"
        self.options = ["2", "3", "4", "5"]
        return str(SHAPE_SIDES[self.shape])

    def k_corners(self):                                  # how many corners does this shape have?
        self.shape = random.choice(self.SHAPES)
        self.text = "How many CORNERS?"
        self.options = ["0", "3", "4", "5"]
        return str(self.CORNERS[self.shape])

    def k_three_sides(self):
        self.lines = ["Which shape has", "3 sides?"]
        self.text = " ".join(self.lines)
        return "Triangle"

    def k_different(self):                                # which one is different?
        a, b = random.sample(self.SHAPES, 2)
        pos = random.randint(0, 3)
        row = [a] * 4
        row[pos] = b
        self.picture = ("shapes", row)
        self.text = "Which one is DIFFERENT?"
        self.options = ["1", "2", "3", "4"]
        return str(pos + 1)

    # ----- level 2 -----------------------------------------------------------
    def k_describe(self):                                 # describe the shape
        ans, self.lines = random.choice([
            ("Circle", ["Which shape is ROUND", "and has no corners?"]),
            ("Triangle", ["Which shape has", "3 sides?"]),
            ("Square", ["Which shape has", "4 EQUAL sides?"]),
            ("Rectangle", ["Which shape has 2 long", "and 2 short sides?"]),
        ])
        self.text = " ".join(self.lines)
        return ans

    def k_next(self):                                     # what comes next in the pattern?
        a, b = random.sample(self.SHAPES, 2)
        if random.random() < 0.5:
            row, ans = [a, b, a, b, None], a
        else:
            c = random.choice([s for s in self.SHAPES if s not in (a, b)])
            row, ans = [a, b, c, a, b, None], c
        self.picture = ("pattern", row)
        self.text = "What comes next?"
        return ans

    def k_three_corners(self):
        self.lines = ["Which shape has", "3 corners?"]
        self.text = " ".join(self.lines)
        return "Triangle"

    def k_sides_text(self):                               # a word question: how many sides has a ...?
        name = random.choice(["Triangle", "Square", "Rectangle"])
        self.lines = ["How many sides", "has a %s?" % name.upper()]
        self.text = " ".join(self.lines)
        self.options = ["2", "3", "4", "5"]
        return str(SHAPE_SIDES[name])

    def k_corners_text(self):
        name = random.choice(self.SHAPES)
        self.lines = ["How many corners", "has a %s?" % name.upper()]
        self.text = " ".join(self.lines)
        self.options = ["0", "3", "4", "5"]
        return str(self.CORNERS[name])


class RiddleQuestion:
    """Words and riddles (world 3) - never numbers.  The LEVEL decides the pool: 0 = EASY, 1 = NORMAL, 2 = HARD."""
    POOLS = {
        # EASY: very simple things you know
        0: [("Which one is", "an animal?", "Dog", ["Dog", "Car", "Table", "Door"]),
            ("Which one", "can we eat?", "Apple", ["Apple", "Chair", "Shoe", "Book"]),
            ("What colour is", "the sky?", "Blue", ["Blue", "Pink", "Black", "Brown"]),
            ("Which one", "lives in water?", "Fish", ["Fish", "Dog", "Horse", "Cow"]),
            ("Which one", "can fly?", "Bird", ["Bird", "Stone", "Bed", "Dog"]),
            ("What do you use", "to see?", "Eyes", ["Eyes", "Feet", "Nose", "Hands"]),
            ("What do you use", "to hear?", "Ears", ["Ears", "Eyes", "Feet", "Hair"]),
            ("Which one", "is a fruit?", "Banana", ["Banana", "Shoe", "Chair", "Car"]),
            ("Which one", "is hot?", "Fire", ["Fire", "Ice", "Snow", "Rain"]),
            ("Which one", "is cold?", "Ice", ["Ice", "Fire", "Sun", "Soup"]),
            ("What colour is", "a banana?", "Yellow", ["Yellow", "Blue", "Black", "Pink"]),
            ("Which one", "gives milk?", "Cow", ["Cow", "Fish", "Bird", "Cat"]),
            ("Which one", "do we wear on feet?", "Shoes", ["Shoes", "Hat", "Gloves", "Scarf"]),
            ("Which one", "do we wear on the head?", "Hat", ["Hat", "Shoes", "Socks", "Belt"]),
            ("What colour is", "grass?", "Green", ["Green", "Pink", "Black", "Red"]),
            ("Which one", "do we drink?", "Water", ["Water", "Bread", "Rice", "Cheese"]),
            ("I say meow.", "I am a ...", "Cat", ["Cat", "Cow", "Egg", "Car"]),
            ("I am hot and yellow.", "I shine in the day. I am the ...", "Sun", ["Sun", "Moon", "Ice", "Bed"]),
            ("Which one", "is a vegetable?", "Carrot", ["Carrot", "Banana", "Cake", "Milk"])],
        # NORMAL: easy riddles that need a little thinking
        1: [("I shine at night", "in the sky. I am the ...", "Moon", ["Moon", "Fish", "Tree", "Shoe"]),
            ("I have legs. You sit", "on me. I am a ...", "Chair", ["Chair", "Cloud", "Apple", "Bird"]),
            ("Bees make me.", "I am sweet. I am ...", "Honey", ["Honey", "Salt", "Soap", "Rock"]),
            ("I am white and cold.", "I fall in winter. I am ...", "Snow", ["Snow", "Sand", "Fire", "Milk"]),
            ("I have two wheels.", "You ride me. I am a ...", "Bike", ["Bike", "Boat", "Bed", "Bag"]),
            ("I quack and swim.", "I am a ...", "Duck", ["Duck", "Lion", "Frog", "Goat"]),
            ("I open doors.", "I am a ...", "Key", ["Key", "Cup", "Pen", "Hat"]),
            ("I have a long nose.", "I am big and grey. I am an ...", "Elephant", ["Elephant", "Ant", "Bird", "Fish"]),
            ("I am yellow.", "Monkeys like me. I am a ...", "Banana", ["Banana", "Stone", "Shoe", "Door"]),
            ("I have a long tail.", "I eat cheese. I am a ...", "Mouse", ["Mouse", "Horse", "Bear", "Frog"]),
            ("I am round. You kick me", "in a game. I am a ...", "Ball", ["Ball", "Book", "Bed", "Box"]),
            ("I fall from the sky", "when it is cloudy. I am ...", "Rain", ["Rain", "Sand", "Milk", "Fire"]),
            ("I have pages.", "You read me. I am a ...", "Book", ["Book", "Bone", "Boat", "Bowl"]),
            ("Which one is", "BIGGER?", "Elephant", ["Elephant", "Ant", "Bee", "Mouse"]),
            ("Which one is", "the SMALLEST?", "Ant", ["Ant", "Cow", "Horse", "Lion"]),
            ("When do we", "see the moon?", "Night", ["Night", "Morning", "Noon", "Never"]),
            ("I am red. I grow on", "trees. I am an ...", "Apple", ["Apple", "Rock", "Shoe", "Door"])],
        # HARD: opposites, patterns, missing letters, odd one out
        2: [("The opposite of", "HOT is ...", "Cold", ["Cold", "Red", "Big", "Day"]),
            ("The opposite of", "BIG is ...", "Small", ["Small", "Fast", "Wet", "Hot"]),
            ("The opposite of", "UP is ...", "Down", ["Down", "Left", "Sad", "Dark"]),
            ("The opposite of", "DAY is ...", "Night", ["Night", "Light", "Sun", "Cold"]),
            ("What comes next?", "Red , Blue , Red , ?", "Blue", ["Blue", "Green", "Pink", "Black"]),
            ("What comes next?", "Cat , Dog , Cat , ?", "Dog", ["Dog", "Bird", "Fish", "Cow"]),
            ("What comes next?", "Sun , Moon , Sun , Moon , ?", "Sun", ["Sun", "Star", "Rain", "Cloud"]),
            ("What comes next?", "A , B , C , ?", "D", ["D", "Z", "A", "M"]),
            ("What is missing?", "A , ? , C , D", "B", ["B", "Z", "M", "P"]),
            ("What is missing?", "B , C , ? , E", "D", ["D", "A", "X", "O"]),
            ("Which one is DIFFERENT?", "Cat  Dog  Car  Cow", "Car", ["Cat", "Dog", "Car", "Cow"]),
            ("Which one is DIFFERENT?", "Apple  Banana  Chair  Grape", "Chair", ["Apple", "Banana", "Chair", "Grape"]),
            ("Which one is DIFFERENT?", "Red  Blue  Dog  Green", "Dog", ["Red", "Blue", "Dog", "Green"]),
            ("Which one is DIFFERENT?", "Rose  Tulip  Table  Lily", "Table", ["Rose", "Tulip", "Table", "Lily"]),
            ("Which one is DIFFERENT?", "Milk  Water  Juice  Shoe", "Shoe", ["Milk", "Water", "Juice", "Shoe"]),
            ("Which one is DIFFERENT?", "Car  Bus  Bike  Apple", "Apple", ["Car", "Bus", "Bike", "Apple"]),
            ("Which word", "starts with B?", "Ball", ["Ball", "Cat", "Dog", "Sun"]),
            ("Which word", "starts with S?", "Sun", ["Sun", "Cat", "Hat", "Bed"]),
            ("Which word", "starts with C?", "Cat", ["Cat", "Sun", "Dog", "Bed"])],
    }

    def __init__(self, level):
        lv = min(level, 2)
        a, b, ans, opts = Deck.draw(("riddle", lv), self.POOLS[lv])
        self.shape = None
        self.lines = [ln for ln in (a, b) if ln]
        self.text = " ".join(self.lines)
        self.options = list(opts)
        random.shuffle(self.options)
        self.answer = ans
        self.time_left = float(Rules.time())
        self.last_tick = None
        self.result = None
        self.result_timer = 0.0
        self.open_timer = 0.0


class PictureQuestion:
    """Questions with a picture instead of words: count the stars / name the colour.
    Good for players who are just learning English - the answer is something you SEE."""
    COLORS = {"Red": (235, 60, 70), "Blue": (70, 140, 255), "Green": (70, 190, 90), "Yellow": (255, 210, 50),
              "Pink": (255, 120, 190), "Purple": (150, 90, 220), "Orange": (255, 150, 50)}

    def __init__(self, kind):
        self.shape = None
        self.lines = []
        if kind == "count":
            n = random.randint(1, 6)
            self.picture = ("stars", n)
            self.text = "How many stars?"
            ans = str(n)
            near = [k for k in range(1, 9) if k != n and abs(k - n) <= 3]     # close numbers, never the answer
            opts = {ans} | {str(k) for k in random.sample(near, 3)}
        else:
            name = random.choice(list(self.COLORS))
            self.picture = ("color", self.COLORS[name])
            self.text = "What colour is this?"
            ans = name
            opts = {name}
            while len(opts) < 4:
                opts.add(random.choice(list(self.COLORS)))
        self.options = list(opts)
        random.shuffle(self.options)
        self.answer = ans
        self.time_left = float(Rules.time())
        self.last_tick = None
        self.result = None
        self.result_timer = 0.0
        self.open_timer = 0.0
        self.hidden = []
        self.penalty = 0
