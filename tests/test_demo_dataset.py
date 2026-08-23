import unittest

from scripts.validate_demo_dataset import main


class DemoDatasetTests(unittest.TestCase):
    def test_demo_dataset_is_valid(self) -> None:
        self.assertEqual(main(), 0)


if __name__ == "__main__":
    unittest.main()
