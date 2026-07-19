"""
End-to-end workflow test against the running API.
"""
import json
import sys
import urllib.request
import urllib.error
from datetime import datetime, timedelta

BASE = "http://127.0.0.1:3333"
results = []


def req(method, path, body=None):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r, timeout=20) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            try:
                payload = json.loads(raw) if raw else {}
            except json.JSONDecodeError:
                payload = {"_raw": raw[:300]}
            return resp.status, payload, None
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw) if raw else {}
        except json.JSONDecodeError:
            payload = {"_raw": raw[:300]}
        return e.code, payload, str(e)
    except Exception as e:
        return 0, {}, str(e)


def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    results.append((status, name, detail))
    mark = "✅" if ok else "❌"
    print(f"{mark} {name}" + (f" — {detail}" if detail else ""))


def main():
    print("=" * 70)
    print("E2E FLOW TEST".center(70))
    print("=" * 70)

    # 0) Health
    code, data, err = req("GET", "/api/health")
    check("Health", code == 200 and data.get("pm_db") is True, f"code={code} data={data} err={err}")

    # 1) List seeded data
    code, data, err = req("GET", "/api/pm/cost-centers")
    ccs = data.get("cost_centers") or data.get("items") or data.get("data") or []
    if isinstance(data, dict) and not ccs:
        # try common keys
        for k in data:
            if isinstance(data[k], list):
                ccs = data[k]
                break
    check("List cost centers", code == 200 and len(ccs) >= 1, f"count={len(ccs)}")

    code, data, err = req("GET", "/api/pm/clients")
    clients = []
    if isinstance(data, dict):
        clients = data.get("clients") or data.get("items") or data.get("data") or []
        if not clients:
            for k, v in data.items():
                if isinstance(v, list):
                    clients = v
                    break
    check("List clients (demo)", code == 200 and len(clients) >= 1, f"count={len(clients)}")

    code, data, err = req("GET", "/api/pm/employees")
    emps = []
    if isinstance(data, dict):
        emps = data.get("employees") or data.get("items") or data.get("data") or []
        if not emps:
            for k, v in data.items():
                if isinstance(v, list):
                    emps = v
                    break
    check("List employees (demo)", code == 200 and len(emps) >= 1, f"count={len(emps)}")

    code, data, err = req("GET", "/api/pm/roles")
    roles = (data.get("roles") if isinstance(data, dict) else []) or []
    check("List roles", code == 200 and len(roles) >= 1, f"count={len(roles)}")

    code, data, err = req("GET", "/api/pm/users?active_only=false")
    users = []
    if isinstance(data, dict):
        users = data.get("users") or data.get("items") or []
        if not users:
            for k, v in data.items():
                if isinstance(v, list):
                    users = v
                    break
    check("List users (demo)", code == 200 and len(users) >= 1, f"count={len(users)}")

    # 2) Create cost center
    stamp = datetime.now().strftime("%H%M%S")
    code, data, err = req("POST", "/api/pm/cost-centers", {
        "CostCenterCode": f"CC-E2E-{stamp}",
        "CostCenterName": f"مركز اختبار {stamp}",
        "SortOrder": 99,
    })
    cc_id = data.get("CardGuide") if isinstance(data, dict) else None
    check("Create cost center", code in (200, 201) and bool(cc_id), f"code={code} id={cc_id} err={err} body={data}")

    # 3) Create client
    code, data, err = req("POST", "/api/pm/clients", {
        "ClientName": f"عميل اختبار E2E {stamp}",
        "TaxCode": f"TAX-{stamp}",
        "Phone": "01000000000",
        "Mobile": "01100000000",
        "Email": f"e2e{stamp}@test.local",
        "Address": "Cairo",
        "RiskScore": 2,
        "SLA_Days": 7,
    })
    client_id = data.get("CardGuide") if isinstance(data, dict) else None
    check("Create client", code in (200, 201) and bool(client_id), f"code={code} id={client_id} err={err}")

    # 4) Create employee
    code, data, err = req("POST", "/api/pm/employees", {
        "EmployeeName": f"موظف اختبار {stamp}",
        "Role": "JUNIOR",
        "Phone": "01200000000",
        "Email": f"emp{stamp}@test.local",
        "CostCenterGuide": cc_id,
        "IsActive": True,
    })
    emp_id = data.get("CardGuide") if isinstance(data, dict) else None
    check("Create employee", code in (200, 201) and bool(emp_id), f"code={code} id={emp_id} err={err} body={data}")

    # 5) Create contract for client
    due = (datetime.now() + timedelta(days=90)).strftime("%Y-%m-%d")
    start = datetime.now().strftime("%Y-%m-%d")
    code, data, err = req("POST", "/api/pm/contracts", {
        "ClientGuide": client_id,
        "ContractNumber": f"E2E/{stamp}",
        "StartDate": start,
        "EndDate": due,
        "ServiceType": "مراجعة",
        "Amount": 15000,
        "CurrencyCode": "EGP",
        "Notes": "E2E contract",
    })
    contract_id = data.get("CardGuide") if isinstance(data, dict) else None
    check("Create contract", code in (200, 201) and bool(contract_id), f"code={code} id={contract_id} err={err} body={data}")

    # 6) Create mission
    code, data, err = req("POST", "/api/pm/missions", {
        "ClientGuide": client_id,
        "Authority": "مصلحة الضرائب — اختبار",
        "MissionDate": start,
        "AssignedTo": "موظف اختبار",
        "Status": "مجدول",
    })
    mission_id = data.get("CardGuide") if isinstance(data, dict) else None
    check("Create mission", code in (200, 201) and bool(mission_id), f"code={code} id={mission_id} err={err} body={data}")

    # 7) Create basic task
    code, data, err = req("POST", "/api/pm/tasks", {
        "ClientGuide": client_id,
        "TaskTitle": f"مهمة E2E {stamp}",
        "TaskType": "adhoc",
        "Status": "مفتوحة",
        "Priority": 2,
        "AssignedTo": "موظف اختبار",
        "DueDate": due,
        "Notes": "created by e2e",
    })
    task_id = data.get("CardGuide") if isinstance(data, dict) else None
    check("Create task", code in (200, 201) and bool(task_id), f"code={code} id={task_id} err={err} body={data}")

    # 8) Request approval → list pending → approve
    if task_id:
        code, data, err = req("PATCH", f"/api/pm/tasks/{task_id}/request-approval", {})
        check("Request task approval", code in (200, 201), f"code={code} body={data} err={err}")

    code, data, err = req("GET", "/api/pm/approvals/pending")
    pending = []
    if isinstance(data, dict):
        pending = data.get("items") or data.get("approvals") or data.get("tasks") or []
        if not pending:
            for k, v in data.items():
                if isinstance(v, list):
                    pending = v
                    break
    check("List pending approvals", code == 200 and len(pending) >= 1, f"code={code} count={len(pending)} err={err}")

    if task_id:
        code, data, err = req("PATCH", f"/api/pm/tasks/{task_id}/approve", {})
        check("Approve task", code in (200, 201), f"code={code} body={data} err={err}")

    # 9) Documents list + create
    code, data, err = req("GET", "/api/pm/documents")
    docs = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, list):
                docs = v
                break
    check("List documents (demo)", code == 200 and len(docs) >= 1, f"count={len(docs)}")

    code, data, err = req("POST", "/api/pm/documents", {
        "ClientGuide": client_id,
        "DocumentName": f"مستند E2E {stamp}",
        "DocumentType": "اختبار",
        "DriveWebLink": "https://example.com/doc",
        "UploadedBy": "e2e",
    })
    doc_id = data.get("CardGuide") if isinstance(data, dict) else None
    check("Create document", code in (200, 201) and bool(doc_id), f"code={code} id={doc_id} err={err} body={data}")

    # 10) Tasks v2: templates + recurring list + reminders + client requests
    code, data, err = req("GET", "/api/pm/task-templates")
    templates = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, list):
                templates = v
                break
    check("List task templates", code == 200 and len(templates) >= 1, f"code={code} count={len(templates)} err={err} body_keys={list(data) if isinstance(data, dict) else data}")

    code, data, err = req("GET", "/api/pm/tasks/recurring/list")
    recurring = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, list):
                recurring = v
                break
    check("List recurring tasks", code == 200, f"code={code} count={len(recurring)} err={err}")

    code, data, err = req("GET", "/api/pm/reminders")
    reminders = []
    if isinstance(data, dict):
        reminders = data.get("reminders") or []
        if not reminders:
            for k, v in data.items():
                if isinstance(v, list):
                    reminders = v
                    break
    check("List reminders", code == 200, f"code={code} count={len(reminders)} err={err}")

    code, data, err = req("GET", "/api/pm/client-requests")
    creqs = (data.get("requests") if isinstance(data, dict) else []) or []
    check(
        "List PM client requests",
        code == 200 and data.get("status") == "success" and len(creqs) >= 1,
        f"code={code} count={len(creqs)} status={data.get('status') if isinstance(data, dict) else None} err={err} msg={data.get('message') if isinstance(data, dict) else ''}",
    )

    # Convert first convertible request → task
    convertible = next((r for r in creqs if r.get("can_convert")), None)
    if convertible:
        code, data, err = req("POST", f"/api/pm/client-requests/{convertible['id']}/convert-to-task", {})
        ok = code in (200, 201) and (
            data.get("status") in (None, "success")
            or data.get("CardGuide")
            or data.get("task_id")
            or data.get("ok")
            or data.get("message")
        )
        check("Convert client request to task", bool(ok), f"code={code} body={data} err={err}")
    else:
        check("Convert client request to task", False, "no convertible request found")

    # Complete one step on an adhoc task that has steps
    code, data, err = req("GET", "/api/pm/tasks/adhoc/list")
    adhoc = (data.get("tasks") if isinstance(data, dict) else []) or []
    stepped = None
    steps = []
    for t in adhoc:
        code_s, steps_data, err_s = req("GET", f"/api/pm/tasks/{t['id']}/steps")
        cand = (steps_data.get("steps") if isinstance(steps_data, dict) else []) or []
        if code_s == 200 and cand:
            stepped = t
            steps = cand
            break
    check("List task steps", bool(stepped) and len(steps) >= 1, f"adhoc={len(adhoc)} steps={len(steps)} err={err}")
    if stepped and steps:
        sid = steps[0]["id"]
        code, data, err = req("POST", f"/api/pm/tasks/{stepped['id']}/steps/{sid}/complete", {})
        check("Complete task step", code in (200, 201), f"code={code} body={data} err={err}")
    else:
        check("Complete task step", False, "no task with steps found")

    # 11) Cases / dashboard-ish
    code, data, err = req("GET", "/api/pm/cases")
    cases = []
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, list):
                cases = v
                break
    check("List cases", code == 200 and len(cases) >= 1, f"code={code} count={len(cases)} err={err}")

    # 12) Invoicing + expenses
    code, data, err = req("POST", "/api/invoicing/invoices", {
        "client_id": 1,
        "invoice_number": f"INV-E2E-{stamp}",
        "issue_date": start,
        "due_date": due,
        "subtotal": 1000,
        "tax_percentage": 14,
        "tax_amount": 140,
        "total_amount": 1140,
        "description": "E2E invoice",
        "items": [
            {"description": "خدمة مراجعة", "quantity": 1, "unit_price": 1000, "line_total": 1000}
        ],
    })
    inv_ok = code in (200, 201)
    inv_id = None
    if isinstance(data, dict):
        inv_id = data.get("invoice_id") or data.get("id") or (data.get("data") or {}).get("id")
    check("Create invoice", inv_ok, f"code={code} id={inv_id} err={err} body={data}")

    code, data, err = req("GET", "/api/invoicing/invoices")
    check("List invoices", code == 200, f"code={code} err={err}")

    code, data, err = req("POST", "/api/expenses/", {
        "employee_id": 1,
        "category": "office_supplies",
        "amount": 250,
        "expense_date": start,
        "description": "E2E expense",
        "status": "draft",
    })
    check("Create expense", code in (200, 201), f"code={code} err={err} body={data}")

    code, data, err = req("GET", "/api/expenses/")
    check("List expenses", code == 200, f"code={code} err={err}")

    # 13) Auth login if available
    code, data, err = req("POST", "/api/auth/login", {"username": "ahmed", "password": "admin123"})
    token = None
    if isinstance(data, dict):
        token = data.get("access_token") or data.get("token") or (data.get("data") or {}).get("token")
    check("Login ahmed/admin123", code == 200 and bool(token), f"code={code} err={err} body={data}")

    # Summary
    print("\n" + "=" * 70)
    passed = sum(1 for s, _, _ in results if s == "PASS")
    failed = sum(1 for s, _, _ in results if s == "FAIL")
    print(f"RESULT: {passed} passed, {failed} failed, {len(results)} total")
    print("=" * 70)
    if failed:
        print("\nFailed checks:")
        for s, name, detail in results:
            if s == "FAIL":
                print(f"  - {name}: {detail}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
