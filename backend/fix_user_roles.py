"""تحديث أدوار المستخدمين"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from config import get_connection_string
import pyodbc

conn = pyodbc.connect(get_connection_string())
cur = conn.cursor()

# تحقق من الأدوار الموجودة في PM_Roles
cur.execute("SELECT CardGuide, RoleCode, RoleName FROM PM_Roles")
roles = {r[1]: str(r[0]) for r in cur.fetchall()}
print("أدوار PM_Roles:", list(roles.keys()))

# إذا لم توجد أدوار، أضفها
if not roles:
    for code, name, level in [('PARTNER', 'شريك', 1), ('DIRECTOR', 'مدير قطاع', 2), 
                                ('MANAGER', 'مدير', 3), ('SENIOR', 'محاسب أول', 4),
                                ('JUNIOR', 'محاسب', 5)]:
        cur.execute("INSERT INTO PM_Roles (RoleCode, RoleName, RoleLevel) VALUES (?, ?, ?)", 
                    (code, name, level))
    conn.commit()
    cur.execute("SELECT CardGuide, RoleCode FROM PM_Roles")
    roles = {r[1]: str(r[0]) for r in cur.fetchall()}
    print("تم إنشاء الأدوار:", list(roles.keys()))

# تحديث أدوار المستخدمين
user_roles = {
    'ahmed': 'PARTNER',
    'admin': 'PARTNER',
    'sara': 'SENIOR',
    'omar': 'JUNIOR',
}
for username, role_code in user_roles.items():
    role_guide = roles.get(role_code)
    if role_guide:
        cur.execute("UPDATE PM_Users SET RoleGuide = ? WHERE UserName = ?", (role_guide, username))
        print(f"  ✅ {username} → {role_code}")

conn.commit()
conn.close()
print("\n✅ تم تحديث أدوار المستخدمين!")
