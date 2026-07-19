"""Full demo flow test for CS correspondence routing (1A+1B + 2C)."""
import json
import urllib.request
import urllib.error
from datetime import datetime
from config import get_connection_string
import pyodbc

BASE = "http://127.0.0.1:3333"


def req(method, path, body=None):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=30) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw)
        except Exception:
            payload = {"_raw": raw}
        return e.code, payload


def main():
    stamp = datetime.now().strftime("%H%M%S")
    steps = []

    def ok(name, cond, detail=""):
        steps.append((bool(cond), name, detail))
        print(("PASS" if cond else "FAIL"), "-", name, detail)

    # Ensure CC-CS + two employees
    code, emps_data = req("GET", "/api/pm/employees")
    emps = emps_data.get("employees") or []
    if not emps:
        for v in emps_data.values():
            if isinstance(v, list):
                emps = v
                break
    ok("Load employees", code == 200 and len(emps) >= 2, f"count={len(emps)}")
    e1, e2 = emps[0]["CardGuide"], emps[1]["CardGuide"]

    code, ac = req("GET", "/api/pm/correspondence/access-check?role_code=CS")
    cc_id = ac.get("cs_cost_center_id")
    ok("CS role access", code == 200 and ac.get("allowed") is True, str(cc_id))

    code, acj = req("GET", "/api/pm/correspondence/access-check?role_code=JUNIOR")
    ok("JUNIOR denied without CC-CS", code == 200 and acj.get("allowed") is False)

    if cc_id:
        conn = pyodbc.connect(get_connection_string(), timeout=10)
        cur = conn.cursor()
        cur.execute("UPDATE PM_Employees SET CostCenterGuide = ? WHERE CardGuide = ?", (cc_id, e1))
        conn.commit()
        conn.close()
        code, ac2 = req("GET", f"/api/pm/correspondence/access-check?role_code=JUNIOR&employee_id={e1}")
        ok("JUNIOR + CC-CS allowed", code == 200 and ac2.get("allowed") is True)

    # 1) Portal request
    code, data = req("POST", "/api/client-portal/requests", {
        "client_id": 1,
        "title": f"تأسيس شركة اختبار {stamp}",
        "description": "أريد تأسيس شركة — اختبار التدفق الكامل",
        "request_type": "service",
        "priority": "high",
        "submitted_by": 1,
    })
    ok("Create portal request", code == 200 and data.get("request_id"), data)
    req_id = data.get("request_id")

    # 2) Inbox
    code, data = req("GET", "/api/pm/correspondence/inbox?role_code=CS")
    match = next((i for i in (data.get("items") or []) if i.get("PortalRequestId") == req_id), None)
    ok("Appears in CS inbox", code == 200 and bool(match), f"corr={match and match.get('CardGuide')}")
    corr_id = match["CardGuide"] if match else None
    if not corr_id:
        print("STOP")
        return 1

    # 3) Route sequential
    code, data = req("POST", f"/api/pm/correspondence/item/{corr_id}/route?role_code=MANAGER", {
        "Mode": "sequential",
        "Title": f"توجيه تأسيس {stamp}",
        "Notes": "1 جمع مستندات ثم 2 إعداد عقد",
        "Employees": [
            {"EmployeeGuide": e1, "Title": "جمع المستندات", "SequenceNo": 1},
            {"EmployeeGuide": e2, "Title": "إعداد العقد", "SequenceNo": 2},
        ],
    })
    ok("Route sequential", code == 200, data)

    code, data = req("GET", f"/api/pm/correspondence/item/{corr_id}")
    assigns = (data.get("packages") or [{}])[0].get("Assignments") or []
    active = [a for a in assigns if a["Status"] == "active"]
    blocked = [a for a in assigns if a["Status"] == "blocked"]
    ok("Only first task active", len(active) == 1 and len(blocked) == 1, f"active={len(active)} blocked={len(blocked)}")

    # 4) Complete first then second
    a1 = active[0]["CardGuide"]
    code, data = req("POST", f"/api/pm/correspondence/assignments/{a1}/complete")
    ok("Complete step 1 activates step 2", code == 200 and bool(data.get("activated_next")), data)

    code, data = req("GET", f"/api/pm/correspondence/item/{corr_id}")
    assigns = data["packages"][0]["Assignments"]
    a2 = next(a["CardGuide"] for a in assigns if a["Status"] == "active")

    code, data = req("POST", f"/api/pm/correspondence/assignments/{a2}/complete")
    ok("Complete step 2 auto-closes (2C)", code == 200 and data.get("correspondence_status") == "closed" and data.get("auto_outbound"), data)

    code, data = req("GET", f"/api/pm/correspondence/item/{corr_id}")
    ok("Correspondence closed", data.get("correspondence", {}).get("Status") == "closed")

    # 5) Desk notifications
    code, data = req("GET", "/api/pm/correspondence/desk-notifications?role_code=CS")
    ok("CS got desk notifications", code == 200 and data.get("count", 0) >= 1, f"count={data.get('count')}")

    # 6) Portal request resolved
    code, data = req("GET", f"/api/client-portal/requests/{req_id}")
    portal_status = (data.get("data") or data).get("status")
    ok("Portal request resolved", code == 200 and portal_status == "resolved", f"status={portal_status}")

    passed = sum(1 for s, _, _ in steps if s)
    failed = sum(1 for s, _, _ in steps if not s)
    print(f"\nRESULT: {passed} passed, {failed} failed")
    if failed:
        for s, n, d in steps:
            if not s:
                print(" -", n, d)
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
