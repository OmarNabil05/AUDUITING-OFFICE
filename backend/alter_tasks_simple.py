#!/usr/bin/env python3
"""تعديل جدول PM_Tasks الموجود - محاولة مباشرة"""
import sys
sys.path.insert(0, '.')
from config import get_connection_string
import pyodbc

conn = pyodbc.connect(get_connection_string())
cur = conn.cursor()

print("=" * 80)
print("🔧 تعديل جدول PM_Tasks".center(80))
print("=" * 80)

alterations = [
    ("TaskName", "ALTER TABLE PM_Tasks ADD TaskName NVARCHAR(255)"),
    ("TaskType", "ALTER TABLE PM_Tasks ADD TaskType NVARCHAR(50) DEFAULT 'adhoc'"),
    ("TemplateGuide", "ALTER TABLE PM_Tasks ADD TemplateGuide UNIQUEIDENTIFIER"),
    ("AssignedToEmployee", "ALTER TABLE PM_Tasks ADD AssignedToEmployee UNIQUEIDENTIFIER"),
    ("ProgressPercentage", "ALTER TABLE PM_Tasks ADD ProgressPercentage DECIMAL(5,2) DEFAULT 0"),
    ("StartDate", "ALTER TABLE PM_Tasks ADD StartDate DATETIME"),
    ("CompletedDate", "ALTER TABLE PM_Tasks ADD CompletedDate DATETIME"),
    ("Description", "ALTER TABLE PM_Tasks ADD Description NVARCHAR(MAX)"),
    ("UpdatedAt", "ALTER TABLE PM_Tasks ADD UpdatedAt DATETIME DEFAULT GETDATE()"),
]

try:
    for col_name, sql_cmd in alterations:
        try:
            cur.execute(sql_cmd)
            conn.commit()
            print(f"✅ تم إضافة عمود {col_name}")
        except Exception as e:
            if "already exists" in str(e):
                print(f"⏭️  عمود {col_name} موجود بالفعل")
            else:
                print(f"❌ خطأ في {col_name}: {str(e)[:50]}")
                conn.rollback()
    
    # نسخ البيانات
    print("\n📋 نسخ البيانات القديمة...")
    try:
        cur.execute("""
        UPDATE PM_Tasks 
        SET 
            TaskName = ISNULL(TaskTitle, 'مهمة بدون عنوان'),
            TaskType = 'adhoc',
            Description = ISNULL(Notes, '')
        WHERE TaskName IS NULL
        """)
        conn.commit()
        print("✅ تم نسخ البيانات")
    except:
        pass
    
    # التحقق من النتيجة
    print("\n🔍 الأعمدة بعد التعديل:")
    print("-" * 80)
    
    cur.execute('''
    SELECT COLUMN_NAME, DATA_TYPE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_NAME = 'PM_Tasks'
    ORDER BY ORDINAL_POSITION
    ''')
    
    for col, dtype in cur.fetchall():
        print(f"✅ {col:30} {dtype}")
    
    print("\n" + "=" * 80)
    print("✅ اكتمل التعديل".center(80))
    print("=" * 80)
    
except Exception as e:
    print(f"❌ خطأ عام: {str(e)}")
finally:
    conn.close()
