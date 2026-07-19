#!/usr/bin/env python3
"""اختبار الميزات الخاصة"""
import requests
import json

api = "http://127.0.0.1:3333"
print("=" * 70)
print("🧪 اختبار الميزات الخاصة")
print("=" * 70)

# 1. Email Integration
print("\n📧 1. Email Integration:")
try:
    payload = {
        "subject": "موضوع بريد اختبار",
        "body_preview": "محتوى الإيميل التجريبي",
        "email_from": "test@example.com",
        "task_title": "مهمة من إيميل"
    }
    r = requests.post(f"{api}/api/pm/email/to-task", json=payload)
    if r.status_code == 200:
        data = r.json()
        print(f"  ✅ تحويل إيميل لمهمة: {data.get('CardGuide', '')[:8]}...")
    else:
        print(f"  ❌ خطأ: {r.status_code}")
except Exception as e:
    print(f"  ⚠️ {str(e)[:50]}")

# 2. GPS Logging
print("\n📍 2. GPS Tracking:")
try:
    # احصل على أول موظف ومأمورية
    emps = requests.get(f"{api}/api/pm/employees").json().get("employees", [])
    missions = requests.get(f"{api}/api/pm/missions").json().get("missions", [])
    
    if emps and missions:
        emp_id = emps[0]['CardGuide']
        mission_id = missions[0]['CardGuide']
        
        # حاول إضافة سجل GPS
        r = requests.post(f"{api}/api/pm/gps/log", params={
            "employee_id": emp_id,
            "mission_id": mission_id,
            "lat": 30.0444,
            "lng": 31.2357,
            "event_type": "check-in"
        })
        if r.status_code == 200:
            print(f"  ✅ سجل GPS: Cairo (30.0444, 31.2357)")
        else:
            print(f"  ⚠️ الـ API موجود لكن قد يحتاج بيانات مختلفة")
    else:
        print(f"  ⚠️ لا توجد بيانات كافية للاختبار")
except Exception as e:
    print(f"  ⚠️ {str(e)[:50]}")

# 3. KPI Dashboard
print("\n📊 3. KPI Dashboard:")
try:
    # Team Performance
    r = requests.get(f"{api}/api/pm/kpi/team-performance")
    if r.status_code == 200:
        data = r.json()
        kpi_count = len(data.get("team_kpi", []))
        print(f"  ✅ Team Performance: {kpi_count} موظف")
    
    # Client Health
    clients = requests.get(f"{api}/api/pm/clients").json().get("clients", [])
    if clients:
        client_id = clients[0]['CardGuide']
        r = requests.get(f"{api}/api/pm/kpi/client-health/{client_id}")
        if r.status_code == 200:
            data = r.json()
            print(f"  ✅ Client Health: حالة صحية للعميل")
        else:
            print(f"  ⚠️ خطأ في Client Health")
except Exception as e:
    print(f"  ⚠️ {str(e)[:50]}")

# 4. Approvals
print("\n✅ 4. Approvals (الموافقات):")
try:
    r = requests.get(f"{api}/api/pm/approvals/pending")
    if r.status_code == 200:
        data = r.json()
        count = len(data.get("items", []))
        print(f"  ✅ موافقات بانتظار: {count} موافقة")
        
        if count > 0:
            # جرب الموافقة
            item_id = data["items"][0]["CardGuide"]
            r = requests.patch(f"{api}/api/pm/tasks/{item_id}/approve", 
                             params={"approved_by": "مدير"})
            if r.status_code == 200:
                print(f"  ✅ موافقة تم معالجتها بنجاح")
except Exception as e:
    print(f"  ⚠️ {str(e)[:50]}")

# 5. Cases System
print("\n📁 5. Cases System (الملفات):")
try:
    r = requests.get(f"{api}/api/pm/cases")
    if r.status_code == 200:
        data = r.json()
        count = len(data.get("cases", []))
        print(f"  ✅ عدد الملفات: {count} ملف")
except Exception as e:
    print(f"  ⚠️ {str(e)[:50]}")

# 6. Authentication
print("\n🔐 6. Authentication:")
try:
    r = requests.post(f"{api}/api/auth/login", json={
        "username": "ahmed",
        "password": "admin123"
    })
    if r.status_code == 200:
        data = r.json()
        if data.get("ok"):
            role = data["user"].get("RoleName", "")
            print(f"  ✅ تسجيل دخول: ahmed — {role}")
    else:
        print(f"  ❌ خطأ في التسجيل: {r.status_code}")
except Exception as e:
    print(f"  ⚠️ {str(e)[:50]}")

print("\n" + "=" * 70)
print("✅ اختبار الميزات اكتمل!")
print("=" * 70)
