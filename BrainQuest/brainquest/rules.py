# -*- coding: utf-8 -*-
"""Difficulty levels: how long a question lasts and how many points the stars need."""


class Rules:
    LEVELS = [
        {"name": "EASY",   "time": 30, "mult": 1.0},      # the same time for every level:
        {"name": "NORMAL", "time": 30, "mult": 1.0},      # only the questions get harder
        {"name": "HARD",   "time": 30, "mult": 1.5},
    ]
    level = 1                                   # 0 easy, 1 normal, 2 hard

    @classmethod
    def set(cls, level):
        cls.level = max(0, min(len(cls.LEVELS) - 1, int(level)))

    @classmethod
    def cur(cls):
        return cls.LEVELS[cls.level]

    @classmethod
    def bump(cls):
        """How much bigger (or smaller) the numbers of world 1 are: EASY -3, NORMAL 0, HARD +5."""
        return (-3, 0, 5)[cls.level]

    @classmethod
    def time(cls):
        return cls.cur()["time"]

    @classmethod
    def name(cls):
        return cls.cur()["name"]
