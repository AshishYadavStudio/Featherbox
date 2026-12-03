"""Motion prompts for AI clips: say what moves in this particular scene and how the camera moves.

Wan follows a prompt's motion words closely. One generic line ("subtle natural motion") for every scene
gives clips that barely move or move at random; naming the moving things the picture actually contains
(water, flames, leaves, people...) and one gentle camera move gives livelier, steadier clips at no cost.
"""
from __future__ import annotations

import random
import re

# (words that mark it in the scene's picture prompt, the motion to ask for). Earlier rows win when a
# scene matches more than two.
SUBJECTS: list[tuple[tuple[str, ...], str]] = [
    (("firefly", "fireflies"), "fireflies glowing and drifting through the air"),
    (("waterfall",), "the waterfall pouring and splashing"),
    (("wave", "waves", "ocean", "sea", "surf"), "waves rolling and foaming"),
    (("river", "rivers", "riverbank", "riverside", "stream", "streams", "creek", "brook", "rapids", "ghat",
      "ghats"),
     "water flowing over the rocks and rippling"),
    (("lake", "pond", "puddle", "reflection"), "the water surface rippling softly"),
    (("rain", "raindrops", "drizzle", "monsoon", "storm"), "rain falling"),
    (("snow", "snowfall", "blizzard"), "snow falling gently"),
    (("fire", "flame", "flames", "candle", "diya", "lamp", "bonfire", "campfire", "torch"),
     "flames flickering softly"),
    (("steam", "steaming", "boiling", "kettle", "smoke", "smoky", "incense"), "steam and smoke rising and curling"),
    (("cloud", "clouds", "sky", "mist", "misty", "fog", "foggy", "haze"), "clouds and mist drifting slowly"),
    (("star", "stars", "galaxy", "nebula", "space", "planet", "cosmos", "milky"),
     "stars twinkling, a slow cosmic drift"),
    (("bird", "birds", "eagle", "parrot", "peacock", "sparrow", "crow"), "birds moving their wings naturally"),
    (("butterfly", "butterflies", "bee", "bees", "insect", "insects", "dragonfly"),
     "wings fluttering gently"),
    (("fish", "jellyfish", "octopus", "whale", "dolphin", "underwater", "coral"),
     "the creature swimming gracefully, particles floating in the water"),
    (("cat", "dog", "tiger", "lion", "elephant", "horse", "cow", "deer", "monkey", "animal", "animals"),
     "the animal moving naturally, breathing, ears and tail twitching"),
    (("city", "street", "market", "bazaar", "traffic", "road", "crowd", "station"),
     "people and traffic moving in the background"),
    (("flag", "flags", "scarf", "saree", "sari", "dress", "cloak", "curtain", "hair"),
     "fabric and hair fluttering in the wind"),
    (("tree", "trees", "forest", "jungle", "leaf", "leaves", "grass", "field", "fields", "flower", "flowers",
      "garden", "plantation", "crops", "wheat", "rice", "bamboo"),
     "leaves and grass swaying in a light breeze"),
    (("sun", "sunrise", "sunset", "sunlight", "light", "rays", "glow", "glowing", "lantern", "neon"),
     "light shimmering and shifting softly"),
]

PEOPLE = ("man", "woman", "men", "women", "person", "people", "child", "children", "kid", "kids", "boy", "boys",
          "girl", "girls", "farmer", "farmers", "worker", "workers", "monk", "monks", "priest", "priests", "sadhu",
          "devotee", "devotees", "pilgrim", "pilgrims", "scientist", "scientists", "teacher", "student",
          "students", "villager", "villagers", "tourists", "vendor", "vendors", "family", "king", "queen",
          "soldier", "soldiers", "dancer", "dancers", "chef", "doctor", "astronaut", "mother", "father",
          "grandmother", "grandfather", "elderly")
PERSON_MOTION = "the person moving naturally and calmly, blinking and breathing"

# Gentle camera moves that image-to-video handles well. People get a steadier choice so faces hold.
CAMERA = ["slow push-in toward the subject", "slow dolly forward", "gentle pan to the right",
          "gentle pan to the left", "slow tilt up", "slow push-in with a slight drift"]
CAMERA_PEOPLE = ["static camera, very slight push-in", "slow push-in toward the subject", "static camera"]

DEFAULT_MOTION = "subtle natural motion"
QUALITY = "smooth, natural, cinematic, steady motion"


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def motion_prompt(image_prompt: str, seed: int = 0) -> str:
    """The clip prompt for one scene: its picture prompt, what moves in it, and one camera move.

    The camera move is picked from `seed`, so a scene keeps the same move when it's made again with the
    same seed, and different scenes get different moves."""
    words = _words(image_prompt)
    motions = [m for keys, m in SUBJECTS if words & set(keys)][:2]
    people = bool(words & set(PEOPLE))
    if people:
        motions = [PERSON_MOTION] + motions[:1]
    if not motions:
        motions = [DEFAULT_MOTION]
    camera = random.Random(seed).choice(CAMERA_PEOPLE if people else CAMERA)
    base = image_prompt.strip().rstrip(".")
    return f"{base}. {', '.join(motions)}. {camera}, {QUALITY}"
