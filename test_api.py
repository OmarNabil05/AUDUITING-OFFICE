#!/usr/bin/env python3
"""اختبار شامل لجميع API Endpoints"""
import requests
import json

api = "http://127.0.0.1:3333"

print("=" * 60)
print("🧪 اختبار جميع API Endpoints")
print("=" * 60)

endpoints = [
    ("/api/pm/clients", "العملاء", "clients"),
    ("/api/pm/tasks", "المهام", "tasks"),
    ("/api/pm/documents", "المستندات", "documents"),
    ("/api/pm/cases", "الملفات", "cases"),
    ("/api/pm/approvals/pending", "الموافقات", "items"),
    ("/api/pm/contracts", "العقود", "contracts"),
    ("/api/pm/employees", "الموظفون", "employees"),
    ("/api/pm/missions", "المأموريات", "missions"),
    ("/api/pm/cost-centers", "مراكز التكلفة", "cost_centers"),
    ("/api/pm/users", "المستخدمون", "users"),
    ("/api/pm/roles", "الأدوار", "roles"),
]

results = {}
for endpoint, name, key in endpoints:
    try:
        r = requests.get(api + endpoint, timeout=5)
        if r.status_code == 200:
            data = r.json()
            count = len(data.get(key, []))
            status = "✅" if count > 0 else "⚠️"
            print(f"{status} {name:20} → {count:3} سجل")
            results[name] = count
        else:
            print(f"❌ {name:20} → خطأ {r.status_code}")
            results[name] = 0
    except Exception as e:
        print(f"❌ {name:20} → {str(e)[:25]}")
        results[name] = 0

print("\n" + "=" * 60)
print("📊 الملخص:")
print("=" * 60)

working = sum(1 for v in results.values() if v > 0)
total = sum(results.values())

for name, count in results.items():
    status = "✅" if count > 0 else "⚠️"
    print(f"{status} {name}: {count}")

print("-" * 60)
print(f"✅ Endpoints تعمل: {working}/{len(results)}")
print(f"📊 إجمالي البيانات: {total} سجل")
print("=" * 60)
