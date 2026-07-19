"""
تشغيل جميع ملفات SQL لإنشاء جداول Practice Management
"""
import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from config import get_connection_string
import pyodbc

SQL_DIR = os.path.join(os.path.dirname(__file__), '..', 'sql')

def run_sql_file(cursor, conn, filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        sql = f.read()
    
    # تقسيم على GO (SQL Server batch separator)
    batches = [b.strip() for b in sql.split('\nGO') if b.strip() and not b.strip().startswith('--')]
    
    for batch in batches:
        if batch.strip():
            try:
                cursor.execute(batch)
                conn.commit()
            except Exception as e:
                # تجاهل الأخطاء عند وجود الجدول مسبقاً
                if 'already exists' in str(e) or '42S01' in str(e):
                    pass
                else:
                    print(f"  ⚠️ {os.path.basename(filepath)}: {str(e)[:100]}")

def main():
    try:
        conn = pyodbc.connect(get_connection_string(), timeout=10)
        cursor = conn.cursor()
        print("✅ اتصال بقاعدة البيانات ناجح\n")
        
        # قائمة ملفات SQL بالترتيب
        sql_files = sorted([
            f for f in os.listdir(SQL_DIR) 
            if f.endswith('.sql') and not f.startswith('00_') and not f == 'README.md'
        ])
        
        print(f"📁 وُجد {len(sql_files)} ملف SQL:\n")
        
        for filename in sql_files:
            filepath = os.path.join(SQL_DIR, filename)
            print(f"  ⏳ تشغيل: {filename}")
            try:
                run_sql_file(cursor, conn, filepath)
                print(f"  ✅ {filename} - تم بنجاح")
            except Exception as e:
                print(f"  ❌ {filename}: {e}")
        
        print("\n✅ اكتملت جميع ملفات SQL!")
        
        # تحقق من الجداول المُنشأة
        cursor.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_NAME LIKE 'PM_%' ORDER BY TABLE_NAME")
        pm_tables = [row[0] for row in cursor.fetchall()]
        print(f"\n📋 جداول PM الموجودة ({len(pm_tables)}):")
        for t in pm_tables:
            print(f"  - {t}")
        
        conn.close()
    except Exception as e:
        print(f"❌ خطأ: {e}")

if __name__ == '__main__':
    main()
