#!/usr/bin/env python3
"""تعديل جدول PM_Tasks الموجود"""
import sys
sys.path.insert(0, '.')
from config import get_connection_string
import pyodbc

conn = pyodbc.connect(get_connection_string())
cur = conn.cursor()

print("=" * 80)
print("🔧 تعديل جدول PM_Tasks".center(80))
print("=" * 80)

try:
    with open('sql/17_alter_tasks_table.sql', 'r', encoding='utf-8') as f:
        sql_script = f.read()
    
    statements = sql_script.split('\n')
    combined = ""
    
    for line in statements:
        if line.strip() and not line.strip().startswith('--'):
            combined += line + "\n"
            if line.strip().endswith(';'):
                try:
                    cur.execute(combined)
                    conn.commit()
                    combined = ""
                except Exception as e:
                    if "already exists" not in str(e):
                        print(f"⚠️  {str(e)[:60]}")
                    conn.rollback()
                    combined = ""
    
    print("\n✅ تم تعديل جدول PM_Tasks بنجاح!")
    print("=" * 80)
    
    # تحقق من الأعمدة الجديدة
    print("\n🔍 التحقق من الأعمدة:")
    print("-" * 80)
    
    cur.execute('''
    SELECT COLUMN_NAME, DATA_TYPE
    FROM INFORMATION_SCHEMA.COLUMNS
    WHERE TABLE_NAME = 'PM_Tasks'
    ORDER BY ORDINAL_POSITION
    ''')
    
    for col, dtype in cur.fetchall():
        print(f"✅ {col:30} {dtype}")
    
except Exception as e:
    print(f"❌ خطأ: {str(e)}")
finally:
    conn.close()
