# -*- coding: utf-8 -*-
"""All the story and lesson texts of the game in one place (simple English, short lines)."""

TITLES = {1: "WORLD 1  -  THE MAGIC FOREST", 2: "WORLD 2  -  SHAPE CITY", 3: "WORLD 3  -  THE MYSTERY CAVE"}

# what the girl says before each world: the story that makes the game a journey
STORIES = {
    1: ["Hello! Look, I found a magic picture.",
        "Oh no! It broke into 9 pieces",
        "and they flew to 3 magical worlds!",
        "",
        "Will you help me find them?",
        "Answer the questions and the way will open!"],
    2: ["Great job! We have 3 pieces now.",
        "Next is Shape City.",
        "Its bridge is broken and a big ball",
        "is blocking the road.",
        "",
        "Be brave and jump over the stones!"],
    3: ["Only 3 pieces are left!",
        "They are deep inside the Mystery Cave.",
        "Crystals and a river block the way.",
        "",
        "Think carefully before you answer.",
        "A clever mind can open any door!"],
}

# the lesson of each world, shown when you win it
LESSONS = {1: "Numbers help us every day!",
           2: "Big things are built from simple shapes!",
           3: "Think first, then answer. Clever minds win!"}

# THE END: what the finished picture means (the lines the girl says, and the lesson of the whole journey)
ENDINGS = {
    "map": (["I followed the treasure map", "through 3 worlds.", "Numbers, shapes and riddles", "were the road.", "The real treasure was never gold.", "It is what we learned!"],
            "Knowledge is the real treasure."),
    "key": (["Every right answer", "turned the magic key a little.", "Now it can open", "the biggest door of all:", "your own clever mind!"],
            "Learning opens every door."),
    "trophy": (["3 worlds and 3 guardians!", "It was hard sometimes,", "but I did not give up.", "The trophy is not for winning.", "It is for never stopping to learn!"],
               "Never stop learning."),
}
