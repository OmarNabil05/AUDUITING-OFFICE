from pathlib import Path

index = Path(r"D:\AUDUITING OFFICE\ui\index.html")
text = index.read_text(encoding="utf-8")

old = '''      <motion class="sidebar-top shrink-0 px-4 pt-4">'''.replace("<motion", "<div")
# read actual file content for old block
old_block = """      <div class="sidebar-top shrink-0 px-4 pt-4">
      <motion class="flex items-center justify-between lg:hidden mb-3">""".replace("<motion", "<div")

# simpler: replace known strings
text = text.replace('class="sidebar-top shrink-0 px-4 pt-4"', 'class="sidebar-brand flex-[1] min-h-0 max-h-[25%] overflow-hidden flex flex-col justify-center px-4 pt-3 pb-2 border-b border-white/[0.06]"')
text = text.replace('class="w-32 sm:w-36 mx-auto opacity-90 mb-2"', 'class="w-16 sm:w-20 mx-auto opacity-90 mb-1.5 object-contain max-h-14"')
text = text.replace('class="text-[0.7rem] text-muted leading-relaxed"', 'class="text-[0.6rem] sm:text-[0.65rem] text-muted leading-snug"')
text = text.replace('<strong class="text-text">© سير كونسلت</strong><br>\n          <small>تطوير وتصميم النظام</small><br><br>\n          <small class="text-[0.65rem]">\n            جميع الحقوق محفوظة © 2026<br>\n            سير كونسلت لتكنولوجيا المعلومات<br>\n            والاستشارات المالية\n          </small>', '<strong class="text-text text-xs">© سير كونسلت</strong><br>\n          <small>تطوير وتصميم النظام</small>')
text = text.replace('class="text-center pb-4 mb-4 border-b border-white/[0.06]"', 'class="text-center min-h-0 overflow-hidden"')
text = text.replace('mb-3">\n        <span class="font-bold">القائمة</span>', 'mb-2 shrink-0">\n        <span class="font-bold text-sm">القائمة</span>')
text = text.replace('class="w-9 h-9 rounded-lg border border-white/[0.08] bg-office-surface" aria-label="إغلاق"', 'class="w-8 h-8 rounded-lg border border-white/[0.08] bg-office-surface text-sm" aria-label="إغلاق"')
text = text.replace('class="flex-1 min-h-0 overflow-y-auto overscroll-contain px-4 pb-4 space-y-5"', 'class="sidebar-scroll flex-[3] min-h-0 overflow-y-auto overscroll-contain px-3 py-3 space-y-4"')

index.write_text(text, encoding="utf-8")
print("index ok")
