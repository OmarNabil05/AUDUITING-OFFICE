import re
from pathlib import Path

UI_DIR = Path(r"D:\AUDUITING OFFICE\ui")
BUILD = "20260725a"

for path in UI_DIR.rglob("*.html"):
    text = path.read_text(encoding="utf-8")
    original = text
    text = re.sub(
        r"/static/assets/app\.css(?:\?v=[^\"]*)?",
        f"/static/assets/app.css?v={BUILD}",
        text,
    )
    text = text.replace('class="module-page"', 'class="module-page glass-scroll"')
    text = text.replace('class="module-page glass-scroll glass-scroll"', 'class="module-page glass-scroll"')
    if text != original:
        path.write_text(text, encoding="utf-8")
        print("updated", path.relative_to(UI_DIR))
