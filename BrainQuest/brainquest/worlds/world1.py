# -*- coding: utf-8 -*-
"""World 1 - Magic Forest (math questions)."""
from ..settings import *
from ..helpers import *
from ..effects import *
from ..ui import *
from ..audio import *
from ..entities import *
from ..questions import *
from ..game_scene import *
from .. import ambient as amb


# ---------------------------------------------------------------------------
#  WORLD 1 - MAGIC FOREST  (level layout, in pixels of the 660-px-high world)
# ---------------------------------------------------------------------------
# The 3 pictures are placed one after the other. Each one starts at:
P1, P2, P3 = 0, 1053, 2727

# Ground line the girl walks on: (x, y)
GROUND = [(P1 + 0, 572), (P1 + 1149, 572),
          (P2 + 0, 562), (P2 + 600, 560), (P2 + 900, 548), (P2 + 1794, 548),
          (P3 + 0, 556), (P3 + 1642, 556)]

# The wooden bridge sags a little.  (x, y) = where her feet go along the middle of the logs;
# it is cut into short steps so she follows the bridge up and down smoothly.
_BRIDGE_PTS = [(P2 + 545, 320), (P2 + 600, 326), (P2 + 650, 332), (P2 + 730, 336), (P2 + 800, 330),
               (P2 + 850, 322), (P2 + 900, 318)]


def _bridge_steps(pts, step=30):
    out = []
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        for x0 in range(xa, xb, step):
            x1 = min(xb, x0 + step)
            ym = ya + (yb - ya) * ((x0 + x1) / 2 - xa) / (xb - xa)
            out.append((x0, x1 + 1, int(round(ym))))
    return out


BRIDGE = _bridge_steps(_BRIDGE_PTS)

# Places she can stand on: (x_left, x_right, top_y)
PLATFORMS = [
    # picture 1: stone steps, then the 3 stone walls
    (P1 + 858, P1 + 912, 487), (P1 + 820, P1 + 870, 465), (P1 + 780, P1 + 835, 447),
    (P1 + 780, P1 + 928, 303),            # left wall
    (P1 + 925, P1 + 1050, 350),           # middle wall  (question 1)
    (P1 + 1050, P2 + 175, 202),           # tall wall (continues into picture 2)
    # picture 2: walls, wooden bridge, flower hill, long stone wall
    (P2 + 165, P2 + 355, 368),
    (P2 + 355, P2 + 545, 305),
    *BRIDGE,                              # wooden bridge: she walks along the MIDDLE of the logs (question 2)
    (P2 + 900, P2 + 1240, 310),           # flower hill (walks at the same level as the bridge)
    (P2 + 1240, P3, 385),                 # long stone wall (walks along the middle of the wall)
    (P2 + 380, P2 + 455, 535), (P2 + 440, P2 + 515, 505),
    (P2 + 495, P2 + 575, 478), (P2 + 545, P2 + 600, 450),        # left stairs
    (P2 + 1170, P2 + 1250, 498), (P2 + 1265, P2 + 1340, 478), (P2 + 1365, P2 + 1455, 458),
    (P2 + 1425, P2 + 1535, 435), (P2 + 1520, P2 + 1610, 400),    # right stairs
    # picture 3: stone wall at the start, then stairs down
    (P3 + 0, P3 + 165, 382),              # walk on the wall's stone ledge  (question 3)
    (P3 + 505, P3 + 570, 450), (P3 + 455, P3 + 540, 480),
    (P3 + 405, P3 + 475, 508), (P3 + 355, P3 + 430, 532),
    (P3 + 150, P3 + 250, 418), (P3 + 220, P3 + 330, 447), (P3 + 295, P3 + 380, 468),   # stairs down
]

# Glowing question marks: (x, platform top under it)
# Red mushrooms that are painted in the picture (x, y, width, height) - they glow and sparkle when she walks by
MUSHROOM_SPOTS = [(100, 429, 103, 65), (730, 440, 94, 62), (906, 416, 89, 64), (1436, 436, 129, 73),
                  (1722, 470, 143, 81), (2016, 175, 104, 57), (2170, 118, 141, 80), (2226, 211, 87, 37),
                  (3340, 473, 127, 75), (3755, 406, 108, 79)]

QUESTION_MARKS = [(P1 + 988, 350), (P2 + 720, 336), (P3 + 85, 382)]
START_X = 120
PORTAL_X = P3 + 1340        # walking in here wins the world
PORTAL_GLOW = (P3 + 1400, 360)



class World1Scene(GameScene):
    """World 1 - Magic Forest: butterflies, magic mushroom, cursed tree (math questions)."""
    WORLD_NO = 1
    WORLD_FILE = "world1.jpg"
    WIN_IMG, LOSE_IMG = "win", "lose"
    GROUND, PLATFORMS, QUESTION_MARKS = GROUND, PLATFORMS, QUESTION_MARKS
    START_X, PORTAL_X, PORTAL_GLOW = START_X, PORTAL_X, PORTAL_GLOW
    STORY = ("The forest has lost its magic!", "Solve 3 puzzles to bring it back to life.")
    REVIVE = ["The flowers are waking up!", "Butterflies are coming back!", "The forest is magical again! Go to the gate!"]
    HINT = "Climb up and touch the glowing ? to continue!"
    TIP = "LEFT / RIGHT to walk  -  SPACE to jump  -  find the glowing  ?"

    def __init__(self, app):
        super().__init__(app)
        self.ambient = [
            amb.SunLight(),                                       # sunbeams, falling leaves, a warm flash after each answer
            amb.GlowLayer(MUSHROOM_SPOTS, (255, 150, 130), (255, 225, 150), base=0.30),
            amb.FlowerBloom(),
            amb.BounceMushrooms([P1 + 330, P3 + 820]),
            amb.PortalRays(),
            amb.Butterflies(60, P3 + 1500, n=3),
        ]
