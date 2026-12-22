# -*- coding: utf-8 -*-
"""Sound effects and music (with a mute switch)."""
from .settings import *
from .helpers import *


# ---------------------------------------------------------------------------
#  AUDIO
# ---------------------------------------------------------------------------
class Audio:
    def __init__(self):
        self.ok = pygame.mixer.get_init() is not None
        self.sounds = {}
        self.music_on = True
        self.sfx_on = True
        self.muted = False
        self.music_volume = 0.45
        self.current_music = None
        if not self.ok:
            return
        for name in ["click", "jump", "correct", "wrong", "magic", "tick",
                     "win", "lose", "portal", "pop", "puzzle_ok", "puzzle_bad", "puzzle_win", "guardian",
                     "guardian_gone"]:
            p = self._find(name)
            if p:
                try:
                    self.sounds[name] = pygame.mixer.Sound(p)
                except Exception:
                    pass
        for k, v in {"click": 0.6, "jump": 0.3, "tick": 0.5, "magic": 0.7}.items():
            if k in self.sounds:
                self.sounds[k].set_volume(v)

    def _find(self, name):
        for ext in (".ogg", ".mp3", ".wav"):
            p = os.path.join(SND, name + ext)
            if os.path.exists(p):
                return p
        return None

    def play(self, name):
        if self.ok and self.sfx_on and not self.muted and name in self.sounds:
            self.sounds[name].play()

    def music(self, name, volume=0.45):
        if not self.ok:
            return
        if name == self.current_music and pygame.mixer.music.get_busy():
            return
        self.current_music = name
        if not self.music_on:
            return
        p = self._find(name)
        if not p:
            return
        try:
            pygame.mixer.music.load(p)
            self.music_volume = volume
            pygame.mixer.music.set_volume(0 if self.muted else volume)
            pygame.mixer.music.play(-1, fade_ms=800)
        except Exception:
            pass

    def stop_music(self, fade=400):
        if self.ok:
            pygame.mixer.music.fadeout(fade)
        self.current_music = None

    def toggle_mute(self):
        self.muted = not self.muted
        if self.ok:
            pygame.mixer.music.set_volume(0 if self.muted else self.music_volume)
            if self.muted:
                pygame.mixer.stop()          # silence sounds already playing

    def toggle_music(self):
        self.music_on = not self.music_on
        if not self.ok:
            return
        if self.music_on:
            name, self.current_music = self.current_music, None
            if name:
                self.music(name)
        else:
            pygame.mixer.music.stop()

