import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class DocsSyncTests(unittest.TestCase):
    """The browser demo in docs/ runs a copy of the package. Refresh it with: python scripts/sync_demo.py"""

    def test_demo_copy_matches_the_package(self):
        copy = ROOT / "docs" / "srt_check"
        if not copy.exists():
            self.skipTest("no demo copy")
        for source in (ROOT / "srt_check").glob("*.py"):
            if source.name in ("cli.py", "__main__.py"):
                continue
            target = copy / source.name
            self.assertTrue(target.exists(), f"missing docs/srt_check/{source.name}")
            self.assertEqual(source.read_text(), target.read_text(), f"{source.name} differs; run scripts/sync_demo.py")


if __name__ == "__main__":
    unittest.main()
