"""Smoke: access (role + CC-CS) + auto-close on package complete."""
import json
import urllib.request
import urllib.error
from datetime import datetime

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

    print("0) Access checks")
    code, data = req("GET", "/api/pm/correspondence/access-check?role_code=CS")
    assert code == 200 and data["allowed"] is True, data
    print("   CS role allowed")

    code, data = req("GET", "/api/pm/correspondence/access-check?role_code=JUNIOR")
    assert code == 200 and data["allowed"] is False, data
    print("   JUNIOR without CC-CS denied")

    # Ensure CC-CS exists and attach first employee temporarily for 1A test
    code, emps = req("GET", "/api/pm/employees")
    employees = emps.get("employees") or []
    if not employees:
        for v in emps.values():
            if isinstance(v, list):
                employees = v
                break
    assert len(employees) >= 2, employees
    e1, e2 = employees[0]["CardGuide"], employees[1]["CardGuide"]
    cc_id = None
    code, ac = req("GET", "/api/pm/correspondence/access-check?role_code=CS")
    cc_id = ac.get("cs_cost_center_id")
    assert cc_id, ac
    print("   CC-CS id=", cc_id)

    # Link employee to CC-CS via direct SQL through a tiny endpoint? Use pyodbc in-process instead.
    from config import get_connection_string
    import pyodbc
    conn = pyodbc.connect(get_connection_string(), timeout=10)
    cur = conn.cursor()
    cur.execute("UPDATE PM_Employees SET CostCenterGuide = ? WHERE CardGuide = ?", (cc_id, e1))
    conn.commit()
    conn.close()

    code, data = req("GET", f"/api/pm/correspondence/access-check?role_code=JUNIOR&employee_id={e1}")
    assert code == 200 and data["allowed"] is True, data
    print("   JUNIOR + CC-CS employee allowed (1A+1B)")

    code, data = req("GET", "/api/pm/correspondence/inbox?role_code=JUNIOR")
    assert code == 403, data
    print("   inbox denied for JUNIOR alone")

    code, data = req("GET", "/api/pm/correspondence/inbox?role_code=CS")
    assert code == 200, data
    print("   inbox ok for CS")

    print("1) Portal request → inbound")
    code, data = req("POST", "/api/client-portal/requests", {
        "client_id": 1,
        "title": f"طلب إغلاق تلقائي {stamp}",
        "description": "اختبار 2C",
        "priority": "high",
        "submitted_by": 1,
    })
    assert code == 200, data
    req_id = data["request_id"]

    code, data = req("GET", "/api/pm/correspondence/inbox?role_code=MANAGER")
    match = next((i for i in data["items"] if i.get("PortalRequestId") == req_id), None)
    assert match, data
    corr_id = match["CardGuide"]
    print("   corr=", corr_id)

    print("2) Route parallel (both active)")
    code, data = req("POST", f"/api/pm/correspondence/item/{corr_id}/route?role_code=CS", {
        "Mode": "parallel",
        "Title": f"حزمة {stamp}",
        "Employees": [
            {"EmployeeGuide": e1, "Title": "مهمة أ", "SequenceNo": 1},
            {"EmployeeGuide": e2, "Title": "مهمة ب", "SequenceNo": 2},
        ],
    })
    assert code == 200, data

    code, data = req("GET", f"/api/pm/correspondence/item/{corr_id}")
    assigns = data["packages"][0]["Assignments"]
    assert all(a["Status"] == "active" for a in assigns), assigns

    print("3) Complete both → auto close (2C)")
    code, data = req("POST", f"/api/pm/correspondence/assignments/{assigns[0]['CardGuide']}/complete")
    assert code == 200, data
    assert data.get("package_completed") is False

    code, data = req("POST", f"/api/pm/correspondence/assignments/{assigns[1]['CardGuide']}/complete")
    assert code == 200, data
    assert data.get("package_completed") is True, data
    assert data.get("correspondence_status") == "closed", data
    assert data.get("auto_outbound"), data
    print("   auto_outbound=", data["auto_outbound"])

    code, data = req("GET", f"/api/pm/correspondence/item/{corr_id}")
    assert data["correspondence"]["Status"] == "closed", data["correspondence"]

    print("4) CS desk notification exists")
    code, data = req("GET", "/api/pm/correspondence/desk-notifications?role_code=CS")
    assert code == 200, data
    assert data["count"] >= 1, data
    print("   notifications=", data["count"])

    print("\nALL CHECKS PASSED (1A+1B access, 2C auto-close)")


if __name__ == "__main__":
    main()
