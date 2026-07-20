from pathlib import Path
import re

UI = Path(r"D:\AUDUITING OFFICE\ui")


def hero(icon, title, subtitle, label="وحدة النظام"):
    return f"""  <header class="page-hero">
    <div class="page-hero-inner">
      <motion class="page-hero-icon">{icon}</motion>
      <motion class="page-hero-body">
        <div class="page-hero-label">{label}</motion>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </motion>
    </motion>
  </header>
""".replace("<motion", "<div").replace("</motion>", "</div>")


MODULES = {
    "pm-clients": ("🏢", "العملاء", "إدارة بيانات العملاء والمخاطر والتواصل"),
    "pm-employees": ("👥", "الموظفون", "سجل الموظفين وربطهم بمراكز التكلفة"),
    "pm-cost-centers": ("💰", "مراكز التكلفة", "تعريف وإدارة مراكز التكلفة بالمكتب"),
    "pm-contracts": ("📋", "العقود", "عقود العملاء وربطها بالخدمات"),
    "pm-documents": ("📁", "المستندات والأرشيف", "أرشفة المستندات وروابط التخزين"),
    "pm-email": ("📧", "رسائل المتابعة", "تحويل رسائل المتابعة إلى مهام"),
    "pm-missions": ("🚗", "البعثات الميدانية", "تسجيل ومتابعة الزيارات الميدانية"),
    "pm-users": ("👤", "المستخدمون والصلاحيات", "إدارة الحسابات والأدوار والصلاحيات"),
    "pm-correspondence": ("📥", "المراسلات والتوجيه", "وارد خدمة العملاء، التوجيه، المهام، والصادر"),
    "pm-client-requests": ("📬", "طلبات العملاء", "متابعة طلبات العملاء الداخلية"),
    "pm-task-templates": ("📊", "خصائص المهام", "قوالب وخصائص المهام المتكررة"),
}

for slug, (icon, title, subtitle) in MODULES.items():
    path = UI / "modules" / slug / "index.html"
    text = path.read_text(encoding="utf-8")
    if "page-hero" in text:
        continue
    block = hero(icon, title, subtitle)
    text = re.sub(r"\s*<h1>[\s\S]*?</h1>\s*(?:<p[^>]*>[\s\S]*?</p>\s*)?", "\n", text, count=1)
    if '<div class="page">' in text:
        text = text.replace('<div class="page">', '<div class="page">\n' + block, 1)
    elif '<div class="container">' in text:
        text = text.replace('<motion class="container">', '<motion class="container">', 1)
        text = text.replace('<div class="container">', '<div class="container">\n' + block, 1)
    else:
        text = text.replace(
            '<body class="module-page">',
            '<body class="module-page">\n<div class="page">\n' + block,
            1,
        )
    path.write_text(text, encoding="utf-8")
    print("patched", slug)

for slug in ("pm-invoicing", "pm-expenses", "pm-approvals"):
    path = UI / "modules" / slug / "index.html"
    text = path.read_text(encoding="utf-8")
    text = text.replace('class="header"', 'class="page-hero header"', 1)
    path.write_text(text, encoding="utf-8")

for slug in ("pm-tasks", "pm-reminders"):
    path = UI / "modules" / slug / "index.html"
    text = path.read_text(encoding="utf-8")
    if "page-hero" not in text:
        text = text.replace("<header>", '<header class="page-hero">', 1)
        path.write_text(text, encoding="utf-8")

settings = UI / "app_settings.html"
text = settings.read_text(encoding="utf-8")
if "page-hero" not in text:
    text = text.replace(
        "    <h1>⚙️ إعدادات النظام</h1>\n    <p class=\"subtitle\">إدارة إعدادات المكتب والنظام والتهيئة (للمطورين فقط)</p>",
        hero("⚙️", "إعدادات النظام", "إدارة إعدادات المكتب والنظام والتهيئة (للمطورين فقط)", "الإعدادات").rstrip() + "\n",
    )
    settings.write_text(text, encoding="utf-8")

expenses = UI / "modules" / "pm-expenses" / "index.html"
text = expenses.read_text(encoding="utf-8")
text = text.replace(
    '<button class="btn" style="width: auto; background: #dc3545;"',
    '<button class="btn btn-reject"',
)
expenses.write_text(text, encoding="utf-8")

dashboard = UI / "dashboard.html"
text = dashboard.read_text(encoding="utf-8")
if "page-hero" not in text:
    text = text.replace(
        "    <h1>🏢 لوحة التحكم المركزية</h1>",
        hero("🏢", "لوحة التحكم المركزية", "مؤشرات الأداء والملفات النشطة", "لوحة التحكم").rstrip() + "\n",
    )
    dashboard.write_text(text, encoding="utf-8")

print("complete")
