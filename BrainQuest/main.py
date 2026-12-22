# -*- coding: utf-8 -*-
"""
Brain Quest - رحلة العقل
A 2D side-scrolling math adventure made with Python + Pygame.

Run:   pip install pygame  (once)
       python main.py

Controls:
    Left / Right  (or A / D)   walk
    Hold SHIFT                 run
    SPACE / Up / W             jump (hold for a higher jump)
    1 2 3 4  or mouse          choose an answer
    ESC                        pause
    M  or the speaker button   sound on / off (mute)
    F1                         show / hide the platform lines (for editing)
"""
import sys

sys.dont_write_bytecode = True      # do not leave __pycache__ folders behind

from brainquest.app import App


def main():
    App().run()


if __name__ == "__main__":
    main()
