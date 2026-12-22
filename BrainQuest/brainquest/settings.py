# -*- coding: utf-8 -*-
"""Constants, colours and file paths shared by the whole game."""
import os
import sys
import math
import json
import random
import bisect
import collections

import pygame


# ---------------------------------------------------------------------------
#  SETTINGS  (easy to change)
# ---------------------------------------------------------------------------
WINDOW_CAPTION = "Brain Quest - رحلة العقل"
GW, GH = 1173, 660          # window size for the game and the wide screens
FPS = 60

QUESTION_TIME = 20          # seconds for each question (0 = no timer)
WALK_SPEED = 250            # pixels / second
RUN_SPEED = 380
JUMP_SPEED = 920            # jump power (about 200 px high)
GRAVITY = 2100
MAX_FALL = 1100
GIRL_SCALE = 0.60           # size of the girl on screen

PINK = (255, 105, 180)
PINK_DARK = (214, 51, 132)
PINK_LIGHT = (255, 192, 220)
WHITE = (255, 255, 255)
PURPLE = (140, 70, 200)
GOLD = (255, 210, 60)
GREEN = (60, 200, 90)
RED = (235, 60, 75)
ORANGE = (255, 150, 40)

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG = os.path.join(BASE, "assets", "images")
SND = os.path.join(BASE, "assets", "sounds")
SAVE_FILE = os.path.join(BASE, "save.json")
