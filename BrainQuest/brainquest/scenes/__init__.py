"""All screens, registered by name so they never import each other."""
from .start import StartScene
from .menu import MenuScene
from .map import MapScene
from .end import WinScene, LoseScene
from .board import BoardScene
from .final import FinalScene
from .story import StoryScene
from .ending import EndingScene
from ..worlds.world1 import World1Scene
from ..worlds.world2 import World2Scene
from ..worlds.world3 import World3Scene

SCENES = {
    "start": StartScene, "menu": MenuScene, "map": MapScene,
    "story": StoryScene, "ending": EndingScene, "win": WinScene, "lose": LoseScene, "board": BoardScene, "final": FinalScene,
    "world1": World1Scene, "world2": World2Scene, "world3": World3Scene,
}
