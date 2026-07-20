from pathlib import Path

p = Path(r"D:\AUDUITING OFFICE\ui\modules\pm-expenses\index.html")
t = p.read_text(encoding="utf-8")
old = (
    '        <div class="page-hero header">\n'
    '            <h1>💸 نظام المصروفات</h1>\n'
    '            <p>تسجيل وإدارة والموافقة على المصروفات</p>\n'
    '        </div>'
)
new = (
    '        <header class="page-hero header">\n'
    '            <motion class="page-hero-inner">\n'
    '              <div class="page-hero-icon">💸</div>\n'
    '              <div class="page-hero-body">\n'
    '                <div class="page-hero-label">المالية والفوترة</div>\n'
    '                <h1>نظام المصروفات</h1>\n'
    '                <p>تسجيل وإدارة والموافقة على المصروفات</p>\n'
    '              </div>\n'
    '            </div>\n'
    '        </header>'
).replace("<motion", "<div")
p.write_text(t.replace(old, new), encoding="utf-8")
print("expenses header ok")
