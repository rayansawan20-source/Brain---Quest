# -*- coding: utf-8 -*-
"""Base class of every screen."""
from .settings import *
from .helpers import *
from .effects import *
from .ui import *


# ---------------------------------------------------------------------------
#  SCENES
# ---------------------------------------------------------------------------
class Scene:
    size = (GW, GH)

    def __init__(self, app):
        self.app = app
        self.t = 0.0

    def event(self, e):
        pass

    def update(self, dt):
        self.t += dt

    def draw(self, surf):
        pass


