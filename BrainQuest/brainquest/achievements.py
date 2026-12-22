# -*- coding: utf-8 -*-
"""Badges: small goals that give a reason to play again.  Checked when a world is cleared."""
from .progress import WORLD_COUNT


class Achievement:
    def __init__(self, key, title, desc, color):
        self.key, self.title, self.desc, self.color = key, title, desc, color


ALL = [
    Achievement("forest", "FOREST EXPLORER", "Clear the Magic Forest", (90, 200, 110)),
    Achievement("city", "SHAPE MASTER", "Clear the Shape City", (255, 150, 60)),
    Achievement("cave", "CAVE HERO", "Clear the Mystery Cave", (150, 110, 230)),
    Achievement("lightning", "LIGHTNING", "Answer in 3 seconds", (255, 205, 40)),
    Achievement("nohelp", "NO HELP", "Clear a world without helpers", (90, 170, 255)),
    Achievement("three", "SUPER STAR", "Get 3 stars in a world", (255, 190, 40)),
    Achievement("stars", "STAR COLLECTOR", "Get 9 stars in total", (255, 120, 180)),
    Achievement("puzzle", "PUZZLE MASTER", "Collect all 9 pieces", (230, 100, 200)),
    Achievement("brave", "BRAVE", "Clear a world on HARD", (230, 70, 70)),
]
BY_KEY = {a.key: a for a in ALL}


def check_world(progress, result, keeper, used_help):
    """Called after a world was cleared.  Returns the list of newly earned achievements."""
    got = []

    def give(key):
        if key not in progress.badges:
            progress.badges.append(key)
            got.append(BY_KEY[key])

    give(["forest", "city", "cave"][result.world_no - 1])
    if keeper.fastest_ok:
        give("lightning")
    if not used_help:
        give("nohelp")
    if result.stars >= 3:
        give("three")
    if sum(progress.stars(w) for w in range(1, WORLD_COUNT + 1)) >= 9:
        give("stars")
    if progress.piece_count() >= 9:
        give("puzzle")
    if result.level == 2:
        give("brave")
    return got
