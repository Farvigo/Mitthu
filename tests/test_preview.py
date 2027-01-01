import subprocess
import sys
import unittest
from pathlib import Path


class PreviewTests(unittest.TestCase):
    def test_text_only(self):
        script = Path(__file__).resolve().parents[1] / "scripts/try-hinglish.py"
        for args, expected in [([], "kal meeting hai."), (["कल", "मिलते हैं"], "kal milte hain"),
                               (["Meet at 5"], "Meet at 5")]:
            result = subprocess.check_output([sys.executable, "-B", str(script), *args], text=True)
            self.assertEqual(result.strip(), expected)
