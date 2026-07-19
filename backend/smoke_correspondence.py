"""Smoke test: portal request → inbox → route sequential → complete → outbound."""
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
    print("1) Create portal request")
    code, data = req("POST", "/api/client-portal/requests", {
        "client_id": 1,
        "title": f"تأسيس شركة E2E {stamp}",
        "description": "طلب تجريبي للتوجيه",
        "request_type": "service",
        "priority": "high",
        "submitted_by": 1,
    })
    assert code == 200, data
    req_id = data["request_id"]
    print("   request_id=", req_id)

    print("2) Inbox should contain it")
    code, data = req("GET", "/api/pm/correspondence/inbox")
    assert code == 200, data
    items = data.get("items") or []
    match = next((i for i in items if i.get("PortalRequestId") == req_id), None)
    assert match, f"not in inbox: {items}"
    corr_id = match["CardGuide"]
    print("   corr_id=", corr_id)

    print("3) Load employees")
    code, data = req("GET", "/api/pm/employees")
    assert code == 200, data
    emps = data.get("employees") or []
    if not emps:
        for v in data.values():
            if isinstance(v, list):
                emps = v
                break
    assert len(emps) >= 2, emps
    e1, e2 = emps[0]["CardGuide"], emps[1]["CardGuide"]

    print("4) Route sequential")
    code, data = req("POST", f"/api/pm/correspondence/item/{corr_id}/route", {
        "Mode": "sequential",
        "Title": f"توجيه تأسيس {stamp}",
        "Notes": "اختبار متتالي",
        "Employees": [
            {"EmployeeGuide": e1, "Title": "جمع المستندات", "SequenceNo": 1},
            {"EmployeeGuide": e2, "Title": "إعداد العقد", "SequenceNo": 2},
        ],
    })
    assert code == 200, data
    print("   ", data)

    print("5) Detail packages")
    code, data = req("GET", f"/api/pm/correspondence/item/{corr_id}")
    assert code == 200, data
    pkg = data["packages"][0]
    assigns = pkg["Assignments"]
    assert len(assigns) == 2
    active = [a for a in assigns if a["Status"] == "active"]
    blocked = [a for a in assigns if a["Status"] == "blocked"]
    assert len(active) == 1 and len(blocked) == 1, assigns
    a1 = active[0]["CardGuide"]

    print("6) Complete first → activates second")
    code, data = req("POST", f"/api/pm/correspondence/assignments/{a1}/complete")
    assert code == 200, data
    assert data.get("activated_next"), data
    print("   ", data)

    code, data = req("GET", f"/api/pm/correspondence/item/{corr_id}")
    assigns = data["packages"][0]["Assignments"]
    a2 = next(a for a in assigns if a["Status"] == "active")["CardGuide"]

    print("7) Complete second → awaiting_reply")
    code, data = req("POST", f"/api/pm/correspondence/assignments/{a2}/complete")
    assert code == 200, data
    assert data.get("package_completed") is True, data
    print("   ", data)

    print("8) Outbound / close")
    code, data = req("POST", f"/api/pm/correspondence/item/{corr_id}/outbound", {
        "Subject": f"رد تأسيس {stamp}",
        "ReplyNotes": "تم التنفيذ بنجاح — اختبار",
    })
    assert code == 200, data
    print("   ", data)

    code, data = req("GET", f"/api/pm/correspondence/item/{corr_id}")
    assert data["correspondence"]["Status"] == "closed", data["correspondence"]

    print("\nALL SMOKE CHECKS PASSED")


if __name__ == "__main__":
    main()
