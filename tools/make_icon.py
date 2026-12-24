"""Create packaging/uniscore.ico from the icon drawn in code."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from PySide6.QtWidgets import QApplication  # noqa: E402

from uniscore.app import app_icon  # noqa: E402

app = QApplication([])
out = Path(__file__).parent.parent / "packaging" / "uniscore.ico"
assert app_icon(256).toImage().save(str(out), "ICO"), "could not write icon"
print(out)
