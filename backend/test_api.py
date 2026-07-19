import requests
import json

BASE = "http://127.0.0.1:3333"

endpoints = [
    "/api/pm/cases",
    "/api/pm/clients",
    "/api/pm/employees",
    "/api/pm/contracts",
    "/api/pm/tasks",
    "/api/pm/missions",
    "/api/pm/documents",
    "/api/pm/cost-centers",
    "/api/pm/kpi/team-performance",
]

for ep in endpoints:
    try:
        response = requests.get(BASE + ep, timeout=5)
        data = response.json()
        # Check for error key
        if "error" in data:
            print(f"❌ {ep} → {data['error'][:80]}")
        else:
            key = list(data.keys())[0]
            count = len(data[key]) if isinstance(data[key], list) else data[key]
            print(f"✅ {ep} → {key}={count}")
    except Exception as e:
        print(f"❌ {ep} → {e}")

