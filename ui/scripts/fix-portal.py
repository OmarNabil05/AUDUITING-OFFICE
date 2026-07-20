from pathlib import Path

p = Path(r"D:\AUDUITING OFFICE\ui\modules\pm-client-portal\index.html")
t = p.read_text(encoding="utf-8")
t = t.replace("<motion", "<div").replace("</motion>", "</div>")

# Close sidebar-top and scroll wrapper properly
t = t.replace(
    """      </div>

      <div class="portal-sidebar-scroll sidebar-scroll flex-1 min-h-0 overflow-y-auto">""",
    """      </div>
      </div>

      <div class="portal-sidebar-scroll sidebar-scroll flex-1 min-h-0 overflow-y-auto">""",
)

t = t.replace(
    """      <div class="status" id="statusBox">جاهز.</div>
    </aside>""",
    """      <div class="status" id="statusBox">جاهز.</div>
      </div>
    </aside>""",
)

p.write_text(t, encoding="utf-8")
print("portal html ok")
