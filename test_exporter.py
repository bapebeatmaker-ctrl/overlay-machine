import os
import unittest

from PIL import Image
from exporter import DiskBackedFrames


class TestDiskBackedFrames(unittest.TestCase):

    def test_frame_storage(self):
        frames = DiskBackedFrames()

        try:
            original = Image.new(
                "RGBA",
                (32, 32),
                (255, 0, 0, 128)
            )

            frames.append(original)

            self.assertEqual(len(frames), 1)

            restored = frames[0]

            self.assertEqual(restored.size, (32, 32))
            self.assertEqual(
                restored.getpixel((0, 0)),
                (255, 0, 0, 128)
            )

        finally:
            frames.close()

    def test_negative_index(self):
        frames = DiskBackedFrames()

        try:
            frames.append(
                Image.new("RGBA", (16, 16), (0, 255, 0, 255))
            )

            self.assertEqual(
                frames[-1].getpixel((0, 0)),
                (0, 255, 0, 255)
            )

        finally:
            frames.close()

    def test_temporary_folder_cleanup(self):
        frames = DiskBackedFrames()
        folder = frames.folder

        frames.append(
            Image.new("RGBA", (8, 8), (0, 0, 0, 0))
        )

        self.assertTrue(os.path.isdir(folder))

        frames.close()

        self.assertFalse(os.path.exists(folder))


if __name__ == "__main__":
    unittest.main()
