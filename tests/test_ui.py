"""Design rules that are easy to break by accident."""
import re
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF]")


def test_no_emoji_in_the_interface():
    files = [*APP.rglob("*.html"), *APP.rglob("*.css"), *APP.rglob("*.js"), *APP.rglob("*.py")]
    assert not [f.name for f in files if EMOJI.search(f.read_text(encoding="utf-8"))]
