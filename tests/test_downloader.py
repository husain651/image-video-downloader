import importlib.util
import queue
import tempfile
import unittest
from pathlib import Path

from PIL import Image

MODULE_PATH = Path(__file__).resolve().parents[1] / "facebook_saved_batch_gui.py"
spec = importlib.util.spec_from_file_location("downloader_app", MODULE_PATH)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DownloaderHelpersTest(unittest.TestCase):
    def test_social_site_detection(self):
        self.assertEqual(module.social_site("https://www.instagram.com/p/abc123/"), "instagram")
        self.assertEqual(module.social_site("https://www.facebook.com/reel/123/"), "facebook")
        self.assertIsNone(module.social_site("https://example.com/"))

    def test_media_url_detection(self):
        self.assertTrue(module.is_media_url("https://www.instagram.com/p/abc123/"))
        self.assertTrue(module.is_media_url("https://www.facebook.com/reel/123/"))
        self.assertFalse(module.is_media_url("https://www.instagram.com/"))

    def test_webp_image_converts_to_png(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            source = folder / "sample.webp"
            Image.new("RGB", (4, 4), (20, 40, 60)).save(source, "WEBP")
            app = module.App.__new__(module.App)
            app.q = queue.Queue()
            before = set()
            count = app._convert_new_images(folder, before, "PNG")
            target = folder / "sample.png"
            self.assertEqual(count, 1)
            self.assertTrue(target.exists())
            self.assertFalse(source.exists())
            with Image.open(target) as result:
                self.assertEqual(result.format, "PNG")

    def test_organize_moves_new_files_by_platform_and_type(self):
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            image_path = folder / "post.png"
            Image.new("RGB", (2, 2)).save(image_path, "PNG")
            app = module.App.__new__(module.App)
            app.q = queue.Queue()
            app._organize_new_files(folder, set(), "https://www.instagram.com/p/abc123/")
            self.assertTrue((folder / "Instagram" / "Images" / "post.png").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
