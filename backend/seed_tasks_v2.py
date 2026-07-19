#!/usr/bin/env python3
"""
🧪 بيانات اختبار لنظام المهام الجديد
"""
import sys
sys.path.insert(0, '.')
from config import get_connection_string
import pyodbc
import uuid
from datetime import datetime, timedelta

conn = pyodbc.connect(get_connection_string())
cur = conn.cursor()

print("=" * 80)
print("🌱 إضافة بيانات اختبار لنظام المهام".center(80))
print("=" * 80)

try:
    # احصل على أول موظف وعميل
    cur.execute("SELECT TOP 1 CardGuide FROM PM_Employees")
    emp_id = cur.fetchone()[0]
    
    cur.execute("SELECT TOP 1 CardGuide FROM PM_Clients")
    client_id = cur.fetchone()[0]
    
    print(f"\n✅ موظف اختبار: {emp_id}")
    print(f"✅ عميل اختبار: {client_id}")
    
    # ============================================================
    # 1. إضافة قوالب المهام الاعتيادية
    # ============================================================
    print("\n" + "-" * 80)
    print("1️⃣ إضافة قوالب المهام الاعتيادية:")
    print("-" * 80)
    
    templates = [
        {
            "name": "رفع إقرار القيمة المضافة",
            "recurrence": "monthly",
            "day": 28,
            "desc": "رفع إقرار ضريبة القيمة المضافة"
        },
        {
            "name": "رفع الإقرار الضريبي الشهري",
            "recurrence": "monthly",
            "day": 5,
            "desc": "تقديم الإقرار الضريبي الشهري"
        },
        {
            "name": "تقرير الكسب الشهري",
            "recurrence": "monthly",
            "day": 10,
            "desc": "تحضير تقرير الكسب الشهري"
        },
        {
            "name": "مراجعة الحسابات ربع سنوية",
            "recurrence": "quarterly",
            "day": 1,
            "desc": "مراجعة شاملة للحسابات كل 3 أشهر"
        }
    ]
    
    template_ids = []
    
    for template in templates:
        template_id = str(uuid.uuid4())
        template_ids.append(template_id)
        
        cur.execute("""
            INSERT INTO PM_TaskTemplates 
            (CardGuide, TemplateName, Description, RecurrenceType, RecurrenceDay, IsActive, CreatedBy)
            VALUES (?, ?, ?, ?, ?, 1, ?)
        """, (template_id, template['name'], template['desc'], template['recurrence'], template['day'], 'admin'))
        
        print(f"✅ قالب: {template['name']}")
    
    conn.commit()
    
    # ============================================================
    # 2. إضافة خطوات القوالب
    # ============================================================
    print("\n" + "-" * 80)
    print("2️⃣ إضافة خطوات قوالب المهام:")
    print("-" * 80)
    
    # خطوات لـ "رفع إقرار VAT"
    vat_steps = [
        ("تجهيز البيانات من النظام", 30),
        ("التحقق من الأرقام", 40),
        ("رفع على موقع الضريبة", 30)
    ]
    
    for step_num, (step_desc, weight) in enumerate(vat_steps, 1):
        step_id = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_TaskTemplateSteps
            (CardGuide, TemplateGuide, StepNumber, StepDescription, WeightPercentage)
            VALUES (?, ?, ?, ?, ?)
        """, (step_id, template_ids[0], step_num, step_desc, weight))
        print(f"  └─ خطوة {step_num}: {step_desc} ({weight}%)")
    
    conn.commit()
    
    # ============================================================
    # 3. إضافة مهام متكررة (recurring)
    # ============================================================
    print("\n" + "-" * 80)
    print("3️⃣ إضافة مهام متكررة:")
    print("-" * 80)
    
    recurring_tasks = [
        {
            "name": "رفع إقرار VAT — يوليو",
            "template": template_ids[0],
            "client": client_id,
            "due": datetime.now() + timedelta(days=10)
        },
        {
            "name": "رفع الإقرار الضريبي — يوليو",
            "template": template_ids[1],
            "client": client_id,
            "due": datetime.now() + timedelta(days=5)
        }
    ]
    
    for task in recurring_tasks:
        task_id = str(uuid.uuid4())
        
        cur.execute("""
            INSERT INTO PM_Tasks
            (CardGuide, TaskName, TaskTitle, TaskType, TemplateGuide, ClientGuide, 
             AssignedToEmployee, Status, ProgressPercentage, DueDate, AssignedTo)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (task_id, task['name'], task['name'], 'recurring', task['template'], task['client'],
              emp_id, 'pending', 0, task['due'], 'system'))
        
        print(f"✅ مهمة: {task['name']}")
    
    conn.commit()
    
    # ============================================================
    # 4. إضافة مهام غير اعتيادية (ad-hoc) مع خطوات
    # ============================================================
    print("\n" + "-" * 80)
    print("4️⃣ إضافة مهام غير اعتيادية مع خطوات:")
    print("-" * 80)
    
    adhoc_task_id = str(uuid.uuid4())
    
    cur.execute("""
        INSERT INTO PM_Tasks
        (CardGuide, TaskName, TaskTitle, TaskType, ClientGuide, AssignedToEmployee, 
         Status, ProgressPercentage, DueDate, Description, AssignedTo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (adhoc_task_id, "مراجعة ضرائب ملف سعيد عاطف", "مراجعة ضرائب ملف سعيد عاطف", 
          'adhoc', client_id, emp_id,
          'pending', 0, datetime.now() + timedelta(days=15),
          "مراجعة شاملة لملف العميل سعيد عاطف", 'system'))
    
    print(f"✅ مهمة: مراجعة ضرائب ملف سعيد عاطف")
    
    # خطوات المهمة
    adhoc_steps = [
        ("حجز موعد", 5),
        ("تحضير ملف المراجعة", 10),
        ("تحضير المستندات", 15),
        ("مراجعتي للمستند", 20),
        ("مراجعة مديري", 15),
        ("تنفيذ التعديلات", 15),
        ("تقرير عن ما تم", 5),
        ("تواريخ المتابعة", 10),
        ("قفل المهمة", 5)
    ]
    
    for step_num, (step_desc, weight) in enumerate(adhoc_steps, 1):
        step_id = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_TaskSteps
            (CardGuide, TaskGuide, StepNumber, StepDescription, WeightPercentage)
            VALUES (?, ?, ?, ?, ?)
        """, (step_id, adhoc_task_id, step_num, step_desc, weight))
        print(f"  └─ خطوة {step_num}: {step_desc} ({weight}%)")
    
    conn.commit()
    
    # ============================================================
    # 5. إضافة تذكيرات
    # ============================================================
    print("\n" + "-" * 80)
    print("5️⃣ إضافة تذكيرات:")
    print("-" * 80)
    
    reminders_data = [
        {
            "type": "before_deadline",
            "msg": "بقيت 3 أيام للموعد النهائي",
            "time": datetime.now() + timedelta(days=3)
        },
        {
            "type": "milestone",
            "msg": "تذكير: اكتمل 50% من المهمة",
            "time": datetime.now() + timedelta(days=7)
        }
    ]
    
    for reminder in reminders_data:
        reminder_id = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_Reminders
            (CardGuide, TaskGuide, ReminderType, ReminderTime, Message, NotifiedEmployee)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (reminder_id, adhoc_task_id, reminder['type'], reminder['time'], 
              reminder['msg'], emp_id))
        print(f"✅ تذكير: {reminder['msg']}")
    
    conn.commit()
    
    # ============================================================
    # 6. إضافة طلبات عملاء
    # ============================================================
    print("\n" + "-" * 80)
    print("6️⃣ إضافة طلبات من العملاء:")
    print("-" * 80)
    
    client_requests = [
        {
            "type": "document",
            "desc": "أريد آخر إقرار ضريبي لعام 2025",
            "priority": 1
        },
        {
            "type": "consultation",
            "desc": "أريد استشارة حول الإقرار المبدئي",
            "priority": 2
        },
        {
            "type": "analysis",
            "desc": "تحليل الالتزامات الضريبية للسنة القادمة",
            "priority": 2
        }
    ]
    
    for request in client_requests:
        req_id = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_ClientRequests
            (CardGuide, ClientGuide, RequestType, Description, Status, Priority, CanBeConvertedToTask)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (req_id, client_id, request['type'], request['desc'], 'pending', 
              request['priority'], 1))
        print(f"✅ طلب: {request['desc']}")
    
    conn.commit()
    
    print("\n" + "=" * 80)
    print("✅ تم إضافة جميع بيانات الاختبار بنجاح!".center(80))
    print("=" * 80)
    
    # ملخص
    print("\n📊 ملخص البيانات المضافة:")
    print("-" * 80)
    
    cur.execute("SELECT COUNT(*) FROM PM_TaskTemplates")
    print(f"📌 قوالب المهام: {cur.fetchone()[0]}")
    
    cur.execute("SELECT COUNT(*) FROM PM_TaskTemplateSteps")
    print(f"📌 خطوات القوالب: {cur.fetchone()[0]}")
    
    cur.execute("SELECT COUNT(*) FROM PM_Tasks WHERE TaskType='recurring'")
    print(f"📌 مهام متكررة: {cur.fetchone()[0]}")
    
    cur.execute("SELECT COUNT(*) FROM PM_Tasks WHERE TaskType='adhoc'")
    print(f"📌 مهام غير اعتيادية: {cur.fetchone()[0]}")
    
    cur.execute("SELECT COUNT(*) FROM PM_TaskSteps")
    print(f"📌 خطوات المهام: {cur.fetchone()[0]}")
    
    cur.execute("SELECT COUNT(*) FROM PM_Reminders")
    print(f"📌 التذكيرات: {cur.fetchone()[0]}")
    
    cur.execute("SELECT COUNT(*) FROM PM_ClientRequests")
    print(f"📌 طلبات العملاء: {cur.fetchone()[0]}")
    
    print("\n" + "=" * 80)
    
except Exception as e:
    print(f"\n❌ خطأ: {str(e)}")
    import traceback
    traceback.print_exc()
finally:
    conn.close()
