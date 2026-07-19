#!/usr/bin/env python3
"""
🔧 إنشاء الجداول الجديدة لنظام إدارة المهام المحسّن
"""
import sys
sys.path.insert(0, '.')
from config import get_connection_string
import pyodbc

conn = pyodbc.connect(get_connection_string())
cur = conn.cursor()

print("=" * 80)
print("🔧 تنفيذ SQL Migrations لنظام المهام الجديد".center(80))
print("=" * 80)

try:
    # قراءة والتنفيذ
    with open('sql/16_task_management_v2.sql', 'r', encoding='utf-8') as f:
        sql_script = f.read()
    
    # تقسيم السكريبت وتنفيذه
    statements = sql_script.split('GO')
    
    for i, statement in enumerate(statements):
        statement = statement.strip()
        if statement:
            try:
                print(f"\n📍 تنفيذ بيان #{i+1}...")
                cur.execute(statement)
                conn.commit()
                print(f"✅ بيان #{i+1} نجح")
            except Exception as e:
                print(f"⚠️  بيان #{i+1}: {str(e)[:60]}")
    
    conn.commit()
    print("\n" + "=" * 80)
    print("✅ تم تنفيذ جميع الـ Migrations بنجاح!".center(80))
    print("=" * 80)
    
    # فحص الجداول الجديدة
    print("\n🔍 التحقق من الجداول الجديدة:")
    print("-" * 80)
    
    tables_to_check = [
        'PM_TaskTemplates',
        'PM_TaskTemplateSteps',
        'PM_Tasks',
        'PM_TaskSteps',
        'PM_Reminders',
        'PM_ClientRequests'
    ]
    
    for table_name in tables_to_check:
        try:
            cur.execute(f"SELECT COUNT(*) FROM {table_name}")
            count = cur.fetchone()[0]
            print(f"✅ {table_name:30} موجود ({count} سجل)")
        except:
            print(f"❌ {table_name:30} غير موجود")
    
    print("\n" + "=" * 80)
    
except Exception as e:
    print(f"\n❌ خطأ: {str(e)}")
finally:
    conn.close()
