#!/usr/bin/env python3
"""Preview the local writing step with text, without a microphone."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src/bin"))
from mitthu_features import romanize_for_mode

if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or "कल meeting है।"
    print(romanize_for_mode(text, "hinglish"))
