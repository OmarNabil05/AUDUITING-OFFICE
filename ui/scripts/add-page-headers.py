#!/usr/bin/env python3
"""Inject page-hero headers into module HTML files."""
from pathlib import Path

UI = Path(__file__).resolve().parents[1]

HEADERS = {
    "pm-clients": ("🏢", "العملاء", "إدارة بيانات العملاء والمخاطر والتواصل"),
    "pm-employees": ("👥", "الموظفون", "سجل الموظفين وربطهم بمراكز التكلفة"),
    "pm-cost-centers": ("💰", "مراكز التكلفة", "تعريف وإدارة مراكز التكلفة بالمكتب"),
    "pm-contracts": ("📋", "العقود", "عقود العملاء وربطها بالخدمات"),
    "pm-documents": ("📁", "المستندات والأرشيف", "أرشفة المستندات وروابط التخزين"),
    "pm-email": ("📧", "رسائل المتابعة", "تحويل رسائل المتابعة إلى مهام"),
    "pm-missions": ("🚗", "البعثات الميدانية", "تسجيل ومتابعة الزيارات الميدانية"),
    "pm-users": ("👤", "المستخدمون والصلاحيات", "إدارة الحسابات والأدوار والصلاحيات"),
}

HERO = '''  <header class="page-hero">
    <div class="page-hero-inner">
      <div class="page-hero-icon">{icon}</motion>
      <motion class="page-hero-body">
        <div class="page-hero-label">وحدة النظام</div>
        <h1>{title}</h1>
        <p>{subtitle}</p>
      </motion>
    </motion>
  </header>
'''


def hero(icon, title, subtitle):
    return HERO.format(icon=icon, title=title, subtitle=subtitle)
    # .replace("<motion", "<motion").replace("</motion>", "</motion>")
    # repeated part so i left it out 


def main():
    for slug, (icon, title, subtitle) in HEADERS.items():
        path = UI / "modules" / slug / "index.html"
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        if "page-hero" in text:
            continue
        marker = '<body class="module-page">'
        if marker not in text:
            continue
        block = hero(icon, title, subtitle).replace("<motion", "<div").replace("</motion>", "</div>")
        insert = marker + "\n" + block
        if "<div class=\"page\">" in text:
            insert += "\n  <div class=\"page\">"
            text = text.replace(marker + "\n  <div class=\"page\">", insert, 1)
        elif "<motion class=\"container\">" in text:
            pass
        else:
            text = text.replace(marker, insert + "\n", 1)
        path.write_text(text, encoding="utf-8")
        print("updated", path.name)


if __name__ == "__main__":
    main()
