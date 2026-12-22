# -*- coding: utf-8 -*-
"""Everything the game remembers between runs: open worlds, puzzle pieces, scores, top-5 board."""
from .settings import *

PIECES_PER_WORLD = 3
WORLD_COUNT = 3
BOARD_SIZE = 5
NAME_MAX = 10


class Progress:
    """Saved in save.json.  Behaves like a small dict for the old code: progress["unlocked"]."""

    def __init__(self):
        self.unlocked = 1
        self.pieces = [False] * (PIECES_PER_WORLD * WORLD_COUNT)    # the 9 puzzle pieces
        self.best = {}          # "1" -> {"score": 1200, "stars": 3, "time": 41.5}
        self.run = [0, 0, 0]    # score of each world in the current game (new game = zeros)
        self.board = []         # [{"name": "RAYAN", "score": 3400}, ...] best first
        self.player = ""        # last name typed
        self.difficulty = 1     # 0 easy, 1 normal, 2 hard
        self.badges = []        # keys of earned achievements
        self.picture = -1       # which puzzle picture the current game builds (changes every new game)
        self.checkpoint = None  # a world that is half played: {"world": 2, "solved": 2, "keeper": {...}, ...}

    # ----- dict-like access (old code uses app.save["unlocked"]) ---------------
    def __getitem__(self, key):
        return getattr(self, key)

    def __setitem__(self, key, value):
        setattr(self, key, value)

    # ----- file ----------------------------------------------------------------
    @classmethod
    def load(cls):
        p = cls()
        try:
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
        except Exception:
            return p
        try:
            p.unlocked = max(1, min(WORLD_COUNT, int(d.get("unlocked", 1))))
            pieces = d.get("pieces")
            if isinstance(pieces, list) and len(pieces) == len(p.pieces):
                p.pieces = [bool(x) for x in pieces]
            else:                                   # an old save: worlds before the open one are finished
                for i in range((p.unlocked - 1) * PIECES_PER_WORLD):
                    p.pieces[i] = True
            p.best = d.get("best", {}) if isinstance(d.get("best"), dict) else {}
            run = d.get("run")
            if isinstance(run, list) and len(run) == WORLD_COUNT:
                p.run = [int(x) for x in run]
            board = d.get("board", [])
            p.board = [{"name": str(b["name"])[:NAME_MAX], "score": int(b["score"]), "d": int(b.get("d", 1))} for b in board
                       if isinstance(b, dict) and "name" in b and "score" in b][:BOARD_SIZE]
            p.player = str(d.get("player", ""))[:NAME_MAX]
            p.difficulty = max(0, min(2, int(d.get("difficulty", 1))))
            p.badges = [str(b) for b in d.get("badges", [])]
            p.picture = int(d.get("picture", -1))
            cp = d.get("checkpoint")
            if isinstance(cp, dict) and 1 <= int(cp.get("world", 0)) <= WORLD_COUNT and 1 <= int(cp.get("solved", 0)) <= 3:
                p.checkpoint = cp
        except Exception:
            pass
        return p

    def save(self):
        d = {"unlocked": self.unlocked, "pieces": self.pieces, "best": self.best,
             "run": self.run, "board": self.board, "player": self.player,
             "difficulty": self.difficulty, "badges": self.badges, "picture": self.picture,
             "checkpoint": self.checkpoint}
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                json.dump(d, f)
        except Exception:
            pass

    # ----- game flow -----------------------------------------------------------
    def new_game(self):
        """PLAY: back to world 1 with no pieces.  Best scores and the top-5 board stay."""
        self.unlocked = 1
        self.pieces = [False] * len(self.pieces)
        self.run = [0] * WORLD_COUNT
        self.picture += 1                      # every new game builds the NEXT picture
        self.checkpoint = None

    def piece_count(self):
        return sum(self.pieces)

    def world_pieces(self, world_no):
        a = (world_no - 1) * PIECES_PER_WORLD
        return self.pieces[a:a + PIECES_PER_WORLD]

    def stars(self, world_no):
        return int(self.best.get(str(world_no), {}).get("stars", 0))

    def best_score(self, world_no):
        return int(self.best.get(str(world_no), {}).get("score", 0))

    def best_time(self, world_no):
        return float(self.best.get(str(world_no), {}).get("time", 0))

    def finish_world(self, world_no, result):
        """A world was cleared: keep its 3 pieces and the score.  Returns True for a new best."""
        a = (world_no - 1) * PIECES_PER_WORLD
        for i in range(a, a + PIECES_PER_WORLD):
            self.pieces[i] = True
        self.run[world_no - 1] = max(self.run[world_no - 1], result.total)
        old = self.best.get(str(world_no), {})
        new_best = result.total > int(old.get("score", 0))
        if new_best:
            self.best[str(world_no)] = {"score": result.total, "stars": result.stars, "time": round(result.seconds, 1)}
        elif result.stars > int(old.get("stars", 0)):
            old["stars"] = result.stars
        self.checkpoint = None                 # the world is finished: nothing to resume
        nxt = min(WORLD_COUNT, world_no + 1)
        if nxt > self.unlocked:
            self.unlocked = nxt
        self.save()
        return new_best

    # ----- scores --------------------------------------------------------------
    def run_total(self):
        return sum(self.run)

    def qualifies(self, score):
        return score > 0 and (len(self.board) < BOARD_SIZE or score > self.board[-1]["score"])

    def add_to_board(self, name, score):
        """Insert a finished game into the top 5.  Returns its place (1..5) or 0."""
        name = (name.strip() or "PLAYER")[:NAME_MAX].upper()
        self.player = name
        self.board.append({"name": name, "score": int(score), "d": self.difficulty})
        self.board.sort(key=lambda b: -b["score"])
        self.board = self.board[:BOARD_SIZE]
        self.save()
        for i, b in enumerate(self.board):
            if b["name"] == name and b["score"] == int(score):
                return i + 1
        return 0
