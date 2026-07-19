"""إضافة البيانات التجريبية الناقصة"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))

from config import get_connection_string
import pyodbc
import uuid
from datetime import datetime, timedelta

conn = pyodbc.connect(get_connection_string())
cur = conn.cursor()

print("🌱 إضافة بيانات تجريبية إضافية...\n")

# === الأدوار (PM_Roles) ===
print("🎭 إنشاء الأدوار:")
roles = [
    ('PARTNER', 'شريك', 'Partner', 1),
    ('DIRECTOR', 'مدير', 'Director', 2),
    ('MANAGER', 'مسؤول', 'Manager', 3),
    ('SENIOR', 'أول', 'Senior', 4),
    ('JUNIOR', 'مساعد', 'Junior', 5),
]
role_ids = {}
for code, name_ar, name_en, sort in roles:
    try:
        cur.execute("SELECT 1 FROM PM_Roles WHERE RoleCode = ?", (code,))
        if not cur.fetchone():
            g = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO PM_Roles (CardGuide, RoleCode, RoleName, RoleNameEn, SortOrder)
                VALUES (?, ?, ?, ?, ?)
            """, (g, code, name_ar, name_en, sort))
            conn.commit()
            role_ids[code] = g
            print(f"  ✅ {name_ar} ({code})")
        else:
            cur.execute("SELECT CardGuide FROM PM_Roles WHERE RoleCode = ?", (code,))
            role_ids[code] = str(cur.fetchone()[0])
    except Exception as e:
        print(f"  ⚠️ {name_ar}: {e}")

# === الأدوار (PM_Missions) — المأموريات ===
print("\n🚗 إضافة المأموريات:")

# احصل على IDs العملاء
cur.execute("SELECT TOP 5 CardGuide FROM PM_Clients")
client_ids = [str(r[0]) for r in cur.fetchall()]

missions = [
    ('1', 'مصلحة الضرائب بالقاهرة', 'مراجعة ضريبية'),
    ('2', 'وزارة المالية', 'إقرار سنوي'),
    ('3', 'البنك المركزي', 'فحص مالي'),
    ('4', 'مصلحة التسجيل', 'توثيق عقود'),
    ('5', 'الجمارك', 'فحص تصدير'),
]

for i, (num, authority, desc) in enumerate(missions):
    try:
        g = str(uuid.uuid4())
        client_id = client_ids[i % len(client_ids)] if client_ids else None
        mission_date = (datetime.now() + timedelta(days=i)).strftime('%Y-%m-%d')
        
        cur.execute("""
            INSERT INTO PM_Missions (CardGuide, ClientGuide, MissionNumber, Authority, MissionDate, Status)
            VALUES (?, ?, ?, ?, ?, N'قيد التنفيذ')
        """, (g, client_id, num, authority, mission_date))
        conn.commit()
        print(f"  ✅ مأمورية {num}: {authority}")
    except Exception as e:
        print(f"  ⚠️ المأمورية {num}: {e}")

# === العقود (PM_Contracts) ===
print("\n📄 إضافة العقود:")

contracts = [
    ('2024/001', 'خدمات مراجعة سنوية', 50000, 'EGP'),
    ('2024/002', 'استشارات ضريبية', 35000, 'EGP'),
    ('2024/003', 'إعداد إقرارات', 28000, 'EGP'),
    ('2024/004', 'تدقيق قوائم مالية', 45000, 'EGP'),
    ('2024/005', 'استشارات قانونية', 40000, 'EGP'),
]

for i, (contract_num, service, amount, currency) in enumerate(contracts):
    try:
        g = str(uuid.uuid4())
        client_id = client_ids[i % len(client_ids)] if client_ids else None
        start_date = datetime.now().strftime('%Y-%m-%d')
        end_date = (datetime.now() + timedelta(days=365)).strftime('%Y-%m-%d')
        
        cur.execute("""
            INSERT INTO PM_Contracts (CardGuide, ClientGuide, ContractNumber, StartDate, EndDate, ServiceType, Amount, CurrencyCode)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (g, client_id, contract_num, start_date, end_date, service, amount, currency))
        conn.commit()
        print(f"  ✅ عقد {contract_num}: {service} - {amount} {currency}")
    except Exception as e:
        print(f"  ⚠️ العقد {contract_num}: {e}")

# === GPS Log (PM_GpsLog) ===
print("\n📍 إضافة سجلات GPS:")

try:
    # احصل على IDs الموظفين
    cur.execute("SELECT TOP 3 CardGuide FROM PM_Employees")
    emp_ids = [str(r[0]) for r in cur.fetchall()]
    
    # احصل على IDs المأموريات
    cur.execute("SELECT TOP 3 CardGuide FROM PM_Missions")
    mission_ids = [str(r[0]) for r in cur.fetchall()]
    
    gps_entries = [
        (emp_ids[0], mission_ids[0], 30.0444, 31.2357, 'check-in'),  # Cairo
        (emp_ids[1], mission_ids[1], 30.0896, 31.3421, 'check-in'),  # Giza
        (emp_ids[2], mission_ids[2], 30.1234, 31.5678, 'check-out'), # Alexandria
    ]
    
    for emp_id, mission_id, lat, lng, event in gps_entries:
        try:
            g = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO PM_GpsLog (CardGuide, EmployeeGuide, MissionGuide, GPS_Lat, GPS_Long, EventType)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (g, emp_id, mission_id, lat, lng, event))
            conn.commit()
            print(f"  ✅ GPS {event}: ({lat:.4f}, {lng:.4f})")
        except Exception as e:
            pass
except Exception as e:
    print(f"  ⚠️ خطأ في GPS: {e}")

conn.close()
print("\n✅ اكتملت إضافة البيانات التجريبية الإضافية!")
