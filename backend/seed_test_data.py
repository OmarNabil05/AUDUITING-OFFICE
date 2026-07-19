"""
بيانات تجريبية لنظام إدارة المكتب
"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from config import get_connection_string
import pyodbc
import uuid
import hashlib
from datetime import datetime, timedelta

conn = pyodbc.connect(get_connection_string())
cur = conn.cursor()

def g(): return str(uuid.uuid4())
def pw(p): return hashlib.sha256(p.encode()).hexdigest()

print("🌱 إدراج بيانات تجريبية...\n")

# 1. مراكز التكلفة
cost_centers = [
    (g(), 'CC-TAX', 'قسم الضرائب', 1),
    (g(), 'CC-AUD', 'قسم المراجعة', 2),
    (g(), 'CC-ACC', 'قسم المحاسبة', 3),
    (g(), 'CC-LEG', 'قسم الشئون القانونية', 4),
]
cc_ids = {}
for cc in cost_centers:
    try:
        cur.execute("SELECT 1 FROM PM_CostCenters WHERE CostCenterCode = ?", (cc[1],))
        if not cur.fetchone():
            cur.execute("""
                INSERT INTO PM_CostCenters (CardGuide, CostCenterCode, CostCenterName, SortOrder)
                VALUES (?, ?, ?, ?)
            """, (cc[0], cc[1], cc[2], cc[3]))
            conn.commit()
        cc_ids[cc[1]] = cc[0]
        print(f"  ✅ مركز تكلفة: {cc[2]}")
    except Exception as e:
        print(f"  ⚠️ {cc[2]}: {e}")
        cur.execute("SELECT CardGuide FROM PM_CostCenters WHERE CostCenterCode = ?", (cc[1],))
        row = cur.fetchone()
        if row: cc_ids[cc[1]] = str(row[0])

# 2. العملاء
clients = [
    (g(), 'شركة النيل للتجارة', '200-123-456', 'نجوى', 3),
    (g(), 'مؤسسة الأمل التجارية', '300-456-789', 'منى', 2),
    (g(), 'شركة الفجر للصناعة', '400-789-012', 'رامي', 4),
    (g(), 'مجموعة الهلال الدولية', '500-012-345', 'سامي', 2),
    (g(), 'شركة النجم للخدمات', '600-345-678', 'هبة', 1),
]
client_ids = []
for cl in clients:
    try:
        cur.execute("""
            IF NOT EXISTS (SELECT 1 FROM PM_Clients WHERE TaxCode = ?)
            INSERT INTO PM_Clients (CardGuide, ClientName, TaxCode, Phone, RiskScore, SLA_Days)
            VALUES (?, ?, ?, ?, ?, 7)
        """, (cl[2], cl[0], cl[1], cl[2], cl[3], cl[4]))
        conn.commit()
        client_ids.append(cl[0])
        print(f"  ✅ عميل: {cl[1]}")
    except Exception as e:
        print(f"  ⚠️ {cl[1]}: {e}")
        cur.execute("SELECT CardGuide FROM PM_Clients WHERE TaxCode = ?", (cl[2],))
        row = cur.fetchone()
        if row: client_ids.append(str(row[0]))

# 3. الموظفون
employees = [
    (g(), 'أحمد محمد السيد', 'PARTNER'),
    (g(), 'محمد علي حسن', 'MANAGER'),
    (g(), 'سارة أحمد مصطفى', 'SENIOR'),
    (g(), 'عمر خالد ابراهيم', 'SENIOR'),
    (g(), 'ليلى حسام النجار', 'JUNIOR'),
    (g(), 'كريم عبدالله فتحي', 'JUNIOR'),
]
emp_ids = {}
for emp in employees:
    try:
        cur.execute("""
            IF NOT EXISTS (SELECT 1 FROM PM_Employees WHERE EmployeeName = ?)
            INSERT INTO PM_Employees (CardGuide, EmployeeName, Role, IsActive)
            VALUES (?, ?, ?, 1)
        """, (emp[1], emp[0], emp[1], emp[2]))
        conn.commit()
        emp_ids[emp[2]] = emp_ids.get(emp[2], emp[0])  # First of each role
        print(f"  ✅ موظف: {emp[1]} ({emp[2]})")
    except Exception as e:
        print(f"  ⚠️ {emp[1]}: {e}")

# 4. المستخدمون
users = [
    (g(), 'ahmed', 'أحمد محمد السيد', 'admin123'),
    (g(), 'sara', 'سارة أحمد مصطفى', 'user123'),
    (g(), 'omar', 'عمر خالد ابراهيم', 'user123'),
]
for u in users:
    try:
        cur.execute("""
            IF NOT EXISTS (SELECT 1 FROM PM_Users WHERE UserName = ?)
            INSERT INTO PM_Users (CardGuide, UserName, FullName, PasswordHash, IsActive)
            VALUES (?, ?, ?, ?, 1)
        """, (u[1], u[0], u[1], u[2], pw(u[3])))
        conn.commit()
        print(f"  ✅ مستخدم: {u[1]} (كلمة المرور: {u[3]})")
    except Exception as e:
        print(f"  ⚠️ {u[1]}: {e}")

# 5. الملفات (Cases)
if client_ids:
    cases = [
        (g(), client_ids[0], 'ملف ضريبة القيمة المضافة 2024', 'ضريبي', 'قيد التنفيذ', 2, 30, (datetime.now() + timedelta(days=15)).strftime('%Y-%m-%d'), 5000),
        (g(), client_ids[1], 'مراجعة القوائم المالية السنوية', 'مراجعة', 'مفتوحة', 3, 45, (datetime.now() + timedelta(days=5)).strftime('%Y-%m-%d'), 8000),
        (g(), client_ids[2], 'إعداد الميزانية العمومية', 'محاسبي', 'قيد التنفيذ', 1, 21, (datetime.now() + timedelta(days=30)).strftime('%Y-%m-%d'), 3500),
        (g(), client_ids[3], 'ملف ضريبة الدخل 2023', 'ضريبي', 'مكتملة', 2, 14, (datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d'), 4200),
        (g(), client_ids[0], 'مراجعة العقود التجارية', 'قانوني', 'مفتوحة', 4, 60, (datetime.now() - timedelta(days=2)).strftime('%Y-%m-%d'), 6000),
    ]
    for case in cases:
        try:
            case_code = f"CASE-{datetime.now().strftime('%Y%m%d%H%M%S')}-{len(cases)}"
            owner = list(emp_ids.values())[0] if emp_ids else None
            cur.execute("""
                INSERT INTO PM_Cases (CaseGuide, ClientGuide, CaseCode, CaseName, CaseType, Status, RiskLevel, SLADays, DueDate, Budget, OwnerGuide)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (case[0], case[1], f"CASE-{case[0][:8]}", case[2], case[3], case[4], case[5], case[6], case[7], case[8], owner))
            conn.commit()
            print(f"  ✅ ملف: {case[2]} ({case[4]})")
        except Exception as e:
            print(f"  ⚠️ {case[2]}: {e}")

# 6. المهام (Tasks)
if client_ids:
    tasks = [
        (g(), client_ids[0], 'تحضير ملفات ضريبة القيمة المضافة', 'قيد التنفيذ', 'أحمد', 2),
        (g(), client_ids[1], 'مراجعة كشوف البنك', 'قيد المراجعة', 'سارة', 3),
        (g(), client_ids[2], 'إعداد قائمة الدخل', 'مكتملة', 'عمر', 1),
        (g(), client_ids[0], 'تقديم الإقرار الضريبي', 'مفتوحة', 'أحمد', 4),
    ]
    for t in tasks:
        try:
            cur.execute("""
                INSERT INTO PM_Tasks (CardGuide, ClientGuide, TaskTitle, Status, AssignedTo, Priority, DueDate)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (t[0], t[1], t[2], t[3], t[4], t[5], (datetime.now() + timedelta(days=7)).strftime('%Y-%m-%d')))
            conn.commit()
            print(f"  ✅ مهمة: {t[2]}")
        except Exception as e:
            print(f"  ⚠️ {t[2]}: {e}")

# 7. المستندات (Documents)
if client_ids:
    documents = [
        (g(), client_ids[0], 'الفاتورة رقم 001', 'فاتورة', 'https://drive.google.com/file/d/example1', 'أحمد'),
        (g(), client_ids[0], 'الفاتورة رقم 002', 'فاتورة', 'https://drive.google.com/file/d/example2', 'سارة'),
        (g(), client_ids[1], 'بيانات_مالية_يوليو.xlsx', 'ملف مالي', 'https://drive.google.com/file/d/example3', 'سارة'),
        (g(), client_ids[1], 'تقرير المراجعة السنوي', 'تقرير', 'https://drive.google.com/file/d/example4', 'عمر'),
        (g(), client_ids[2], 'العقد الأساسي 2024', 'عقد', 'https://drive.google.com/file/d/example5', 'أحمد'),
        (g(), client_ids[3], 'شهادة الرقم الضريبي', 'شهادة', 'https://drive.google.com/file/d/example6', 'سارة'),
    ]
    for doc in documents:
        try:
            cur.execute("""
                INSERT INTO PM_Documents (CardGuide, ClientGuide, DocumentName, DocumentType, DriveWebLink, UploadedBy)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (doc[0], doc[1], doc[2], doc[3], doc[4], doc[5]))
            conn.commit()
            print(f"  ✅ مستند: {doc[2]} ({doc[3]})")
        except Exception as e:
            print(f"  ⚠️ {doc[2]}: {e}")

conn.close()
print("\n✅ اكتملت عملية إدراج البيانات التجريبية!")
print("\n📊 ملخص:")
print(f"  - {len(cost_centers)} مراكز تكلفة")
print(f"  - {len(clients)} عملاء")
print(f"  - {len(employees)} موظفين")
print(f"  - {len(users)} مستخدمين")
print(f"  - ملفات وحالات ومهام متعددة")
