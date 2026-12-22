# -*- coding: utf-8 -*-
"""Score rules for one run of a world: points per answer, streak, time bonus, stars."""
from .settings import *
from .rules import Rules

BASE_POINTS = 100
SPEED_POINTS = 200                 # most you can get for answering instantly (less as the timer runs down)
STREAK_STEP = 0.25                 # every correct answer in a row adds +25 %
STREAK_MAX = 2.0
TIME_PAR = 80                      # finish the world faster than this (seconds of walking) = bonus
TIME_BONUS_PER_SECOND = 6


class Result:
    """What the win screen shows."""

    def __init__(self, answers, time_bonus, seconds, best_streak, helps=0):
        self.answers = answers              # points from the 3 answers
        self.time_bonus = time_bonus
        self.seconds = seconds
        self.best_streak = best_streak
        self.total = answers + time_bonus
        self.stars = max(1, 3 - helps)       # 3 stars, and every helper you use takes one away (never below 1)
        self.next_star = 0
        self.level = Rules.level
        self.helps = helps
        self.new_best = False
        self.world_no = 1


class ScoreKeeper:
    """Counts points while a world is played."""

    def __init__(self):
        self.points = 0
        self.streak = 0
        self.best_streak = 0
        self.seconds = 0.0                  # time spent walking (thinking time does not count)
        self.popups = []                    # floating "+250" texts: [text, x, y, age, colour]
        self.helps = 0                      # helpers used in this world
        self.fastest_ok = False

    def snapshot(self):
        """What must be remembered to continue a half-played world."""
        return {"points": self.points, "streak": self.streak, "best_streak": self.best_streak,
                "seconds": round(self.seconds, 1), "helps": self.helps, "fastest_ok": self.fastest_ok}

    def restore(self, d):
        self.points, self.streak = int(d.get("points", 0)), int(d.get("streak", 0))
        self.best_streak, self.seconds = int(d.get("best_streak", 0)), float(d.get("seconds", 0))
        self.helps, self.fastest_ok = int(d.get("helps", 0)), bool(d.get("fastest_ok", False))

    def tick(self, dt, counting=True):
        if counting:
            self.seconds += dt
        for p in self.popups:
            p[3] += dt
        self.popups = [p for p in self.popups if p[3] < 1.6]

    def multiplier(self):
        return min(STREAK_MAX, 1.0 + STREAK_STEP * self.streak)

    def right(self, time_left, penalty=0):
        """A correct answer.  Returns the points it was worth (helpers cost points)."""
        frac = min(1.0, max(0.0, time_left) / Rules.time())      # extra seconds never raise the score
        base = BASE_POINTS + int(SPEED_POINTS * frac)
        pts = max(50, int(base * self.multiplier() * Rules.cur()["mult"]) - penalty)
        if penalty == 0 and Rules.time() - time_left <= 3:        # answered within 3 seconds, no help
            self.fastest_ok = True
        self.points += pts
        self.streak += 1
        self.best_streak = max(self.best_streak, self.streak)
        return pts

    def finish(self):
        bonus = int(max(0, TIME_PAR - self.seconds) * TIME_BONUS_PER_SECOND * Rules.cur()["mult"])
        return Result(self.points, bonus, self.seconds, self.best_streak, self.helps)

    def popup(self, text, x, y, color=GOLD):
        self.popups.append([text, x, y, 0.0, color])
