"""Motion prompts for AI clips: what moves in the scene, and one gentle camera move."""
import unittest

from tests import _env  # noqa: F401

from app.recipes import motion
from app.recipes.motion import motion_prompt


class MotionPrompts(unittest.TestCase):
    def test_keeps_the_picture_prompt_first(self):
        p = motion_prompt("A clear stream glistening under morning light.", seed=1)
        self.assertTrue(p.startswith("A clear stream glistening under morning light. "))

    def test_names_what_moves(self):
        self.assertIn("water flowing", motion_prompt("A serene riverbank at dawn", 1))
        self.assertIn("water flowing", motion_prompt("A clear stream glistening under morning light", 1))
        self.assertIn("flames flickering", motion_prompt("Villagers sitting around a bonfire", 1))
        self.assertIn("fireflies glowing", motion_prompt("Fireflies over a dark meadow", 1))
        self.assertIn("waves rolling", motion_prompt("A vast ocean at dawn", 1))

    def test_whole_words_only(self):
        """'streaming' sunlight isn't water, and 'tea leaves' don't steam."""
        p = motion_prompt("Sunlight streaming through a window", 1)
        self.assertNotIn("water", p)
        self.assertNotIn("steam", motion_prompt("A farmer picking tea leaves on a hillside", 1))

    def test_people_get_calm_motion_and_a_steady_camera(self):
        p = motion_prompt("Devotees in white clothes praying at a riverbank", 3)
        self.assertIn(motion.PERSON_MOTION, p)
        self.assertTrue(any(c in p for c in motion.CAMERA_PEOPLE))
        self.assertIn("water flowing", p)             # people first, then one more thing that moves

    def test_at_most_two_motions(self):
        p = motion_prompt("Rain over a forest river with clouds, fire and birds", 1)
        tail = p.split(". ", 1)[1].split(". ")[0]
        self.assertLessEqual(len(tail.split(", ")), 3)   # two motions (one of them may contain a comma)

    def test_default_when_nothing_matches(self):
        self.assertIn(motion.DEFAULT_MOTION, motion_prompt("An abstract diagram of a molecule", 1))

    def test_camera_follows_the_seed(self):
        self.assertEqual(motion_prompt("A mountain valley", 7), motion_prompt("A mountain valley", 7))
        cams = {motion_prompt("A mountain valley", s).split(". ")[-1] for s in range(20)}
        self.assertGreater(len(cams), 2)                # different scenes get different moves
        self.assertTrue(all(any(c in x for c in motion.CAMERA) for x in cams))


if __name__ == "__main__":
    unittest.main()
