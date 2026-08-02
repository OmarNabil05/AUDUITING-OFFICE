#!/usr/bin/env python3
"""
مجدول المهام المتكررة - ينشئ مهام تلقائياً بناءً على القوالس
"""
import sys
sys.path.insert(0, '.')
from config import get_connection_string
import pyodbc
from datetime import datetime, timedelta
import uuid
import schedule
import time
import threading

conn = None

def connect_db():
    global conn
    try:
        conn = pyodbc.connect(get_connection_string())
        return conn
    except:
        return None

def create_recurring_tasks():
    """إنشاء مهام متكررة من القوالس"""
    conn = connect_db()
    if not conn:
        print("❌ فشل الاتصال بقاعدة البيانات")
        return
    
    try:
        cur = conn.cursor()
        # Ensure ownership column exists
        try:
            cur.execute("""
IF COL_LENGTH('PM_TaskTemplates', 'OwnerEmployeeGuide') IS NULL
    ALTER TABLE PM_TaskTemplates ADD OwnerEmployeeGuide UNIQUEIDENTIFIER NULL;
""")
            conn.commit()
        except Exception:
            pass

        # Active templates that belong to a specific employee
        cur.execute("""
        SELECT CardGuide, TemplateName, RecurrenceType, RecurrenceDay,
               CAST(OwnerEmployeeGuide AS NVARCHAR(36))
        FROM PM_TaskTemplates
        WHERE IsActive = 1 AND OwnerEmployeeGuide IS NOT NULL
        """)
        
        templates = cur.fetchall()
        count = 0
        
        for template in templates:
            template_id, template_name, recurrence_type, recurrence_day, owner_emp = template
            
            # احسب الموعد المستقبلي
            due_date = calculate_next_date(recurrence_type, recurrence_day)
            
            # تحقق إذا كانت هناك مهمة موجودة للفترة الحالية
            cur.execute("""
            SELECT COUNT(*) FROM PM_Tasks
            WHERE TemplateGuide = ? AND CAST(CreatedAt AS DATE) = CAST(GETDATE() AS DATE)
            """, (template_id,))
            
            if cur.fetchone()[0] == 0:
                # أنشئ مهمة جديدة للمالك فقط
                task_id = str(uuid.uuid4())
                assignee_name = None
                if owner_emp:
                    cur.execute("SELECT EmployeeName FROM PM_Employees WHERE CardGuide = ?", (owner_emp,))
                    erow = cur.fetchone()
                    if erow:
                        assignee_name = erow[0]
                
                cur.execute("""
                INSERT INTO PM_Tasks
                (CardGuide, TaskName, TaskTitle, TaskType, TemplateGuide, Status, 
                 ProgressPercentage, DueDate, Description, AssignedTo, AssignedToEmployee,
                 TaskSource, CreatedByEmployee)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, N'SELF', ?)
                """, (task_id, template_name, template_name, 'recurring', template_id,
                      'pending', 0, due_date,
                      f'مهمة متكررة من قالس: {template_name}',
                      assignee_name or 'scheduler',
                      owner_emp,
                      owner_emp))
                
                # انسخ خطوات القالب
                cur.execute("""
                SELECT StepNumber, StepDescription, WeightPercentage
                FROM PM_TaskTemplateSteps
                WHERE TemplateGuide = ?
                ORDER BY StepNumber
                """, (template_id,))
                
                steps = cur.fetchall()
                for step in steps:
                    step_id = str(uuid.uuid4())
                    cur.execute("""
                    INSERT INTO PM_TaskSteps
                    (CardGuide, TaskGuide, StepNumber, StepDescription, WeightPercentage)
                    VALUES (?, ?, ?, ?, ?)
                    """, (step_id, task_id, step[0], step[1], step[2]))
                
                count += 1
                print(f"✅ تم إنشاء مهمة: {template_name} → {assignee_name or owner_emp}")
        
        conn.commit()
        print(f"\n📊 تم إنشاء {count} مهام متكررة جديدة")
        
    except Exception as e:
        print(f"❌ خطأ: {str(e)}")
        conn.rollback()
    finally:
        conn.close()


def calculate_next_date(recurrence_type, recurrence_day):
    """حساب الموعد التالي بناءً على نوع التكرار"""
    today = datetime.now()
    
    if recurrence_type == 'daily':
        return today + timedelta(days=1)
    
    elif recurrence_type == 'weekly':
        days_ahead = recurrence_day - today.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        return today + timedelta(days=days_ahead)
    
    elif recurrence_type == 'monthly':
        if today.month == 12:
            next_month = today.replace(year=today.year + 1, month=1, day=recurrence_day)
        else:
            next_month = today.replace(month=today.month + 1, day=recurrence_day)
        return next_month
    
    elif recurrence_type == 'quarterly':
        quarter_months = [(1, 1), (4, 1), (7, 1), (10, 1)]
        for q_month, q_day in quarter_months:
            next_date = today.replace(month=q_month, day=q_day)
            if next_date > today:
                return next_date
        # إذا لم نجد تاريخاً في السنة، استخدم السنة التالية
        return today.replace(year=today.year + 1, month=1, day=1)
    
    elif recurrence_type == 'yearly':
        next_year = today.replace(year=today.year + 1, day=recurrence_day if recurrence_day <= 28 else 28)
        return next_year
    
    return today + timedelta(days=1)


def run_scheduler():
    """تشغيل المجدول في خيط منفصل"""
    # اختبر كل يوم في منتصف الليل
    schedule.every().day.at("00:01").do(create_recurring_tasks)
    
    print("🚀 مجدول المهام جاهز")
    print("⏰ سيتم فحص المهام المتكررة يومياً في 00:01")
    
    while True:
        schedule.run_pending()
        time.sleep(60)


def start_scheduler_background():
    """بدء المجدول في الخلفية"""
    scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    return scheduler_thread


if __name__ == "__main__":
    print("=" * 80)
    print("🕐 مجدول المهام المتكررة".center(80))
    print("=" * 80)
    
    # نفّذ مرة واحدة الآن
    print("\n📌 اختبار فوري...")
    create_recurring_tasks()
    
    # ثم ابدأ المجدول
    print("\n🚀 بدء المجدول...")
    run_scheduler()
