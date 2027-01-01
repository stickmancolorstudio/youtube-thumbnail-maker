import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from PIL import Image

import thumbnail_maker as tm


class TestParseTitle(unittest.TestCase):
    def test_highlight_markers(self):
        self.assertEqual(tm.parse_title("10 SAAL *BERMUDA* MEIN"),
                         [("10", False), ("SAAL", False),
                          ("BERMUDA", True), ("MEIN", False)])

    def test_lowercase_becomes_upper(self):
        self.assertEqual(tm.parse_title("hello world"),
                         [("HELLO", False), ("WORLD", False)])

    def test_empty_title_rejected(self):
        with self.assertRaises(ValueError):
            tm.make_thumbnail("   ")


class TestMakeThumbnail(unittest.TestCase):
    def test_youtube_size(self):
        img = tm.make_thumbnail("BIG *SECRET* REVEALED", badge="PART 3")
        self.assertEqual(img.size, (1280, 720))

    def test_reel_and_square_sizes(self):
        self.assertEqual(tm.make_thumbnail("HELLO", size_name="reel").size,
                         (1080, 1920))
        self.assertEqual(tm.make_thumbnail("HELLO", size_name="square").size,
                         (1080, 1080))

    def test_all_themes_render(self):
        for theme in tm.THEMES:
            img = tm.make_thumbnail("TEST *TITLE*", theme=theme)
            self.assertEqual(img.size, (1280, 720), theme)

    def test_unknown_theme_and_size_rejected(self):
        with self.assertRaises(ValueError):
            tm.make_thumbnail("HI", theme="nope")
        with self.assertRaises(ValueError):
            tm.make_thumbnail("HI", size_name="nope")

    def test_long_title_still_fits(self):
        img = tm.make_thumbnail(
            "THIS IS A VERY LONG THUMBNAIL TITLE WITH MANY WORDS INSIDE IT")
        self.assertEqual(img.size, (1280, 720))

    def test_background_photo(self):
        with tempfile.TemporaryDirectory() as tmp:
            bg = os.path.join(tmp, "bg.png")
            Image.new("RGB", (400, 900), (200, 100, 50)).save(bg)
            img = tm.make_thumbnail("PHOTO *BG*", bg_path=bg)
            self.assertEqual(img.size, (1280, 720))

    def test_title_pixels_present(self):
        # White text on the dark midnight theme: some near-white pixels exist.
        img = tm.make_thumbnail("HELLO WORLD", theme="midnight")
        bright = sum(1 for px in img.resize((320, 180)).getdata()
                      if px[0] > 240 and px[1] > 240 and px[2] > 240)
        self.assertGreater(bright, 50)


class TestBatchAndSlug(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(tm.slugify("10 SAAL *BERMUDA* MEIN!"),
                         "10-saal-bermuda-mein")

    def test_batch(self):
        with tempfile.TemporaryDirectory() as tmp:
            batch = os.path.join(tmp, "batch.json")
            with open(batch, "w", encoding="utf-8") as fh:
                json.dump([
                    {"title": "FIRST *VIDEO*", "badge": "PART 1"},
                    {"title": "SECOND VIDEO", "theme": "sunset",
                     "size": "square", "out": "second.png"},
                ], fh)
            made = tm.run_batch(batch, tmp)
            self.assertEqual(len(made), 2)
            for path in made:
                self.assertTrue(os.path.exists(path))
            self.assertEqual(Image.open(made[1]).size, (1080, 1080))


if __name__ == "__main__":
    unittest.main()
