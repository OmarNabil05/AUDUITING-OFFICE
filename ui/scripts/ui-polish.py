from pathlib import Path

ROOT = Path(r"D:\AUDUITING OFFICE\ui\modules")

inv = ROOT / "pm-invoicing" / "index.html"
text = inv.read_text(encoding="utf-8")
text = text.replace(
    '<div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 20px; margin-top: 10px;">',
    '<motion class="meta-grid cols-3">',
)
text = text.replace('<motion class="meta-grid cols-3">', '<div class="meta-grid cols-3">')
text = text.replace(
    '<small style="color: #999; margin-top: 10px;">',
    '<small class="meta-date">',
)
text = text.replace(
    '<motion style="padding: 15px; background: #f9f9f9; border-radius: 8px; margin-bottom: 10px;">',
    '<div class="payment-card">',
)
text = text.replace('<motion style="padding: 15px; background: #f9f9f9; border-radius: 8px; margin-bottom: 10px;">', '<motion class="payment-card">')
text = text.replace('<div style="padding: 15px; background: #f9f9f9; border-radius: 8px; margin-bottom: 10px;">', '<div class="payment-card">')
text = text.replace(
    '<div style="display: flex; justify-content: space-between;">',
    '<div class="payment-card-top">',
)
text = text.replace(
    '<span style="color: #999; font-size: 0.9em;">',
    '<span class="meta-date">',
)
text = text.replace(
    '<small style="color: #666;">',
    '<small class="payment-card-meta">',
)
inv.write_text(text, encoding="utf-8")
print("updated invoicing")

exp = ROOT / "pm-expenses" / "index.html"
text = exp.read_text(encoding="utf-8")
text = text.replace(
    '<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-top: 10px;">',
    '<div class="meta-grid">',
)
text = text.replace('<div style="display: flex; gap: 10px;">', '<div class="row-actions">')
text = text.replace('<div style="margin-top: 10px;">', '<div class="stack-top">')
exp.write_text(text, encoding="utf-8")
print("updated expenses")

tpl = ROOT / "pm-task-templates" / "index.html"
text = tpl.read_text(encoding="utf-8")
for old, new in [
    ('<h3 style="margin-bottom: 16px;">', '<h3 class="card-section-title">'),
    ('<strong style="display: block; margin-bottom: 12px;">', '<strong class="card-section-title">'),
    ('style="margin-top: 8px;"', 'class="stack-top"'),
    ('class="btn-primary" style="width: 100%; margin-top: 20px;"', 'class="btn-primary btn-block stack-top-lg"'),
    ('<h2 style="margin-bottom: 16px;">', '<h2 class="card-section-title">'),
    ('<div style="margin-bottom: 16px;">', '<motion class="action-bar">'),
    ('<div style="font-size: 48px; margin-bottom: 16px;">', '<span class="empty-state-icon">'),
    ('<strong style="display: block; margin-bottom: 8px;">', '<strong class="card-section-title">'),
    ('<motion style="display: flex; gap: 8px; margin-bottom: 8px;">', '<div class="step-row">'),
    (' style="width: 80px;"', ''),
    (' style="flex: 1; min-height: 40px;"', ''),
]:
    text = text.replace(old.replace('<motion', '<div'), new.replace('<motion', '<div'))
text = text.replace('<div class="action-bar">', '<div class="action-bar">', 1)
text = text.replace(
    "${template.description ? `<p style=\"color: #666; font-size: 13px; margin-bottom: 12px;\">${template.description}</p>` : ''}",
    "${template.description ? `<p class='muted small stack-top'>${template.description}</p>` : ''}",
)
text = text.replace("`<p style=\"color: #999;\">بدون خطوات</p>`", "`<p class='muted small'>بدون خطوات</p>`")
# fix empty state closing tag
text = text.replace('<span class="empty-state-icon">📋</div>', '<span class="empty-state-icon">📋</span>')
tpl.write_text(text, encoding="utf-8")
print("updated task-templates")

tasks = ROOT / "pm-tasks" / "index.html"
text = tasks.read_text(encoding="utf-8")
for old, new in [
    ('<div style="max-width: 400px;">', '<div class="form-container">'),
    ('class="btn-primary" style="width: 100%; margin-top: 20px;"', 'class="btn-primary btn-block stack-top-lg"'),
    ('style="text-align: center; font-size: 12px; color: #666; margin-bottom: 12px;"', 'class="muted small stack-top text-center"'),
    ('<div style="font-size: 13px; font-weight: 600; margin-bottom: 8px;">', '<div class="card-section-title">'),
]:
    text = text.replace(old, new)
tasks.write_text(text, encoding="utf-8")
print("updated tasks")
