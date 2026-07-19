#!/usr/bin/env python3
"""
نظام التنبيهات والتذكيرات - يراقب المهام والمواعيد النهائية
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
import json

conn = None

def connect_db():
    global conn
    try:
        conn = pyodbc.connect(get_connection_string())
        return conn
    except:
        return None

def check_deadline_reminders():
    """تحقق من المهام التي تقترب مواعيدها"""
    conn = connect_db()
    if not conn:
        print("❌ فشل الاتصال")
        return
    
    try:
        cur = conn.cursor()
        
        # ابحث عن المهام التي تستحق التنبيه
        cur.execute("""
        SELECT 
            t.CardGuide, t.TaskName, t.DueDate, t.Status,
            c.ClientName, ISNULL(e.EmployeeName, 'بدون تخصيص')
        FROM PM_Tasks t
        LEFT JOIN PM_Clients c ON t.ClientGuide = c.CardGuide
        LEFT JOIN PM_Employees e ON t.AssignedToEmployee = e.CardGuide
        WHERE 
            t.Status IN ('pending', 'قيد الانتظار')
            AND t.DueDate IS NOT NULL
            AND CAST(t.DueDate AS DATE) BETWEEN CAST(GETDATE() AS DATE) AND DATEADD(day, 3, CAST(GETDATE() AS DATE))
        ORDER BY t.DueDate
        """)
        
        reminders = cur.fetchall()
        count = 0
        
        for task in reminders:
            task_id, task_name, due_date, status, client_name, assigned_to = task
            
            # تحقق إذا كان هناك تنبيه موجود لهذه المهمة اليوم
            cur.execute("""
            SELECT COUNT(*) FROM PM_Reminders
            WHERE TaskGuide = ? AND ReminderType = 'before_deadline' 
            AND CAST(ReminderTime AS DATE) = CAST(GETDATE() AS DATE)
            """, (task_id,))
            
            if cur.fetchone()[0] == 0:
                # أنشئ تنبيهاً جديداً
                reminder_id = str(uuid.uuid4())
                days_left = (due_date - datetime.now()).days
                
                message = f"📢 تنبيه: مهمة '{task_name}' تستحق في {days_left} أيام"
                if days_left == 0:
                    message = f"🔴 عاجل: مهمة '{task_name}' تستحق اليوم!"
                elif days_left == 1:
                    message = f"🟠 تنبيه: مهمة '{task_name}' تستحق غداً!"
                
                cur.execute("""
                INSERT INTO PM_Reminders
                (CardGuide, TaskGuide, ReminderType, ReminderTime, Message, NotifiedEmployee)
                VALUES (?, ?, ?, GETDATE(), ?, ?)
                """, (reminder_id, task_id, 'before_deadline', message, assigned_to))
                
                count += 1
                print(f"✅ تنبيه: {task_name} - {client_name}")
        
        conn.commit()
        if count > 0:
            print(f"📊 تم إنشاء {count} تنبيه(ات) جديد(ة)\n")
        
    except Exception as e:
        print(f"❌ خطأ: {str(e)}")
        conn.rollback()
    finally:
        conn.close()


def check_milestone_reminders():
    """تحقق من المهام التي اكتملت نسب معينة منها"""
    conn = connect_db()
    if not conn:
        return
    
    try:
        cur = conn.cursor()
        
        # ابحث عن المهام التي اكتملت 50% منها
        cur.execute("""
        SELECT 
            t.CardGuide, t.TaskName, t.ProgressPercentage,
            c.ClientName, ISNULL(e.EmployeeName, 'بدون تخصيص')
        FROM PM_Tasks t
        LEFT JOIN PM_Clients c ON t.ClientGuide = c.CardGuide
        LEFT JOIN PM_Employees e ON t.AssignedToEmployee = e.CardGuide
        WHERE 
            t.ProgressPercentage >= 50
            AND t.ProgressPercentage < 100
            AND t.Status IN ('pending', 'قيد الانتظار')
        """)
        
        tasks = cur.fetchall()
        count = 0
        
        for task in tasks:
            task_id, task_name, progress, client_name, assigned_to = task
            
            # تحقق إذا كان هناك تنبيه موجود
            cur.execute("""
            SELECT COUNT(*) FROM PM_Reminders
            WHERE TaskGuide = ? AND ReminderType = 'milestone'
            """, (task_id,))
            
            if cur.fetchone()[0] == 0 and progress >= 50:
                reminder_id = str(uuid.uuid4())
                message = f"🎉 إنجاز: مهمة '{task_name}' اكتملت {int(progress)}%"
                
                cur.execute("""
                INSERT INTO PM_Reminders
                (CardGuide, TaskGuide, ReminderType, ReminderTime, Message, NotifiedEmployee)
                VALUES (?, ?, ?, GETDATE(), ?, ?)
                """, (reminder_id, task_id, 'milestone', message, assigned_to))
                
                count += 1
                print(f"🎉 نسبة: {task_name} - {int(progress)}%")
        
        conn.commit()
        
    except Exception as e:
        print(f"❌ خطأ: {str(e)}")
        conn.rollback()
    finally:
        conn.close()


def check_overdue_tasks():
    """تحقق من المهام المتأخرة"""
    conn = connect_db()
    if not conn:
        return
    
    try:
        cur = conn.cursor()
        
        cur.execute("""
        SELECT 
            t.CardGuide, t.TaskName, t.DueDate, DATEDIFF(day, t.DueDate, GETDATE()) as Days_Overdue,
            c.ClientName, ISNULL(e.EmployeeName, 'بدون تخصيص')
        FROM PM_Tasks t
        LEFT JOIN PM_Clients c ON t.ClientGuide = c.CardGuide
        LEFT JOIN PM_Employees e ON t.AssignedToEmployee = e.CardGuide
        WHERE 
            CAST(t.DueDate AS DATE) < CAST(GETDATE() AS DATE)
            AND t.Status IN ('pending', 'قيد الانتظار')
        ORDER BY t.DueDate
        """)
        
        overdue = cur.fetchall()
        count = 0
        
        for task in overdue:
            task_id, task_name, due_date, days_overdue, client_name, assigned_to = task
            
            # تحقق من وجود تنبيه
            cur.execute("""
            SELECT COUNT(*) FROM PM_Reminders
            WHERE TaskGuide = ? AND ReminderType = 'overdue'
            AND CAST(ReminderTime AS DATE) >= DATEADD(day, -1, CAST(GETDATE() AS DATE))
            """, (task_id,))
            
            if cur.fetchone()[0] == 0:
                reminder_id = str(uuid.uuid4())
                message = f"🚨 متأخرة: '{task_name}' متأخرة بـ {days_overdue} يوم(أيام)"
                
                cur.execute("""
                INSERT INTO PM_Reminders
                (CardGuide, TaskGuide, ReminderType, ReminderTime, Message, NotifiedEmployee)
                VALUES (?, ?, ?, GETDATE(), ?, ?)
                """, (reminder_id, task_id, 'overdue', message, assigned_to))
                
                count += 1
                print(f"🚨 متأخرة: {task_name} - تأخر {days_overdue} يوم(أيام)")
        
        conn.commit()
        
    except Exception as e:
        print(f"❌ خطأ: {str(e)}")
        conn.rollback()
    finally:
        conn.close()


def get_pending_reminders(limit=10):
    """احصل على التنبيهات المعلقة"""
    conn = connect_db()
    if not conn:
        return []
    
    try:
        cur = conn.cursor()
        cur.execute(f"""
        SELECT TOP {limit}
            CardGuide, TaskGuide, ReminderType, Message, NotifiedEmployee, ReminderTime
        FROM PM_Reminders
        WHERE IsRead = 0
        ORDER BY ReminderTime DESC
        """)
        
        return cur.fetchall()
    except:
        return []
    finally:
        conn.close()


def run_notifications_checker():
    """تشغيل فحص التنبيهات كل ساعة"""
    print("=" * 80)
    print("🔔 نظام التنبيهات جاري التشغيل".center(80))
    print("=" * 80)
    
    # اختبر كل ساعة
    schedule.every().hour.do(check_deadline_reminders)
    schedule.every().hour.do(check_milestone_reminders)
    schedule.every().hour.do(check_overdue_tasks)
    
    print("\n⏰ التنبيهات:")
    print("  • التحقق من المواعيد المقبلة كل ساعة")
    print("  • التحقق من نسب الإنجاز كل ساعة")
    print("  • التحقق من المهام المتأخرة كل ساعة")
    print("\n🚀 النظام جاهز\n")
    
    while True:
        schedule.run_pending()
        time.sleep(60)


def start_notifications_background():
    """بدء نظام التنبيهات في الخلفية"""
    notif_thread = threading.Thread(target=run_notifications_checker, daemon=True)
    notif_thread.start()
    return notif_thread


if __name__ == "__main__":
    print("=" * 80)
    print("🔔 نظام التنبيهات والتذكيرات".center(80))
    print("=" * 80)
    
    # نفّذ الفحص مرة واحدة الآن
    print("\n📌 فحص أولي...")
    print("-" * 80)
    check_deadline_reminders()
    check_milestone_reminders()
    check_overdue_tasks()
    
    # ثم ابدأ المراقبة
    print("\n🚀 بدء مراقبة التنبيهات...")
    run_notifications_checker()
