import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "asset-pipeline"))
from stage_codeine import camera_orbit_from_blender_view


class CameraOrbitTests(unittest.TestCase):
    def test_png_camera_direction_maps_to_model_viewer_orbit(self):
        direction = [0.276172399520874, -0.9205746054649353, 0.276172399520874]
        self.assertEqual(camera_orbit_from_blender_view(direction), "16.7deg 74.0deg 100%")

    def test_blender_front_maps_to_gltf_front(self):
        self.assertEqual(camera_orbit_from_blender_view([0, -1, 0]), "0.0deg 90.0deg 100%")

    def test_zero_direction_is_rejected(self):
        with self.assertRaises(ValueError):
            camera_orbit_from_blender_view([0, 0, 0])


if __name__ == "__main__":
    unittest.main()
