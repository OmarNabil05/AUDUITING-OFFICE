from pathlib import Path

files = [
    Path(r"D:\AUDUITING OFFICE\ui\modules\pm-expenses\index.html"),
    Path(r"D:\AUDUITING OFFICE\ui\modules\pm-invoicing\index.html"),
]

replacements = [
    ('<small style="color: #999;">', '<small>'),
    ('style="text-align: center;"', 'class="loading-empty"'),
    ('style="text-align: center; color: #999;"', 'class="loading-empty"'),
    ('style="text-align: center; padding: 40px; color: #999;"', 'class="loading-empty"'),
    ('style="margin-bottom: 20px; display: flex; gap: 10px;"', 'class="filter-row"'),
    ('style="margin-bottom: 20px;"', 'class="filter-row"'),
    ('style="padding: 10px; border: 2px solid #e0e0e0; border-radius: 8px; width: 200px;"', ''),
    ('style="width: 300px; padding: 10px; border: 2px solid #e0e0e0; border-radius: 8px;"', ''),
    ('style="margin-top: 30px;"', 'class="stack-top-lg"'),
    ('style="margin-top: 15px; width: auto;"', 'class="stack-top"'),
    ('style="margin-top: 20px;"', 'class="stack-top-lg"'),
    ('style="width: auto;"', ''),
]

for path in files:
    text = path.read_text(encoding="utf-8")
    for old, new in replacements:
        text = text.replace(old, new)
    text = text.replace(' style=""', '')
    path.write_text(text, encoding="utf-8")
    print("updated", path.name)
