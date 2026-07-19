"""List DB tables and compare to PM_* tables expected by the app."""
from config import get_connection_string, get_settings
import pyodbc
import re
from pathlib import Path

EXPECTED = sorted({
    "PM_CostCenters",
    "PM_Clients",
    "PM_Contracts",
    "PM_Tasks",
    "PM_Missions",
    "PM_Documents",
    "PM_Employees",
    "PM_GPS_Log",
    "PM_GpsLog",
    "PM_Emails",
    "PM_Roles",
    "PM_Users",
    "PM_Permissions",
    "PM_UserPermissions",
    "PM_Cases",
    "PM_WorkflowTasks",
    "PM_Hierarchy",
    "PM_TaskTemplates",
    "PM_TaskTemplateSteps",
    "PM_TaskSteps",
    "PM_Reminders",
    "PM_ClientRequests",
    "PM_ActivityLog",
    "PM_Approvals",
    "sys_settings",
    "client_users",
    "client_requests",
    "client_notifications",
    "client_reports",
    "email_templates",
    "invoices",
    "invoice_items",
    "payments",
    "expenses",
})

def main():
    print("settings:", get_settings())
    conn = pyodbc.connect(get_connection_string(), timeout=15)
    cur = conn.cursor()
    cur.execute(
        "SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
        "WHERE TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME"
    )
    existing = [r[0] for r in cur.fetchall()]
    existing_lower = {t.lower(): t for t in existing}

    print("\n=== ALL TABLES IN DB (%d) ===" % len(existing))
    for t in existing:
        print(t)

    print("\n=== EXPECTED vs DB ===")
    missing = []
    found = []
    similar = []
    for name in EXPECTED:
        if name.lower() in existing_lower:
            found.append((name, existing_lower[name.lower()]))
        else:
            # find similar names
            key = name.lower().replace("pm_", "").replace("_", "")
            sims = []
            for t in existing:
                tl = t.lower().replace("pm_", "").replace("_", "").replace("tbl", "")
                if key and (key in tl or tl in key or name.lower().replace("pm_", "") in t.lower()):
                    sims.append(t)
            missing.append(name)
            if sims:
                similar.append((name, sims[:8]))

    print("\nFOUND (%d):" % len(found))
    for exp, act in found:
        mark = "" if exp == act else "  (actual name: %s)" % act
        print("  OK", exp + mark)

    print("\nMISSING (%d):" % len(missing))
    for m in missing:
        print("  MISSING", m)

    print("\nPOSSIBLE ALTERNATE NAMES:")
    for exp, sims in similar:
        print("  %s -> %s" % (exp, ", ".join(sims)))

    # Extra: tables that look client/employee/cost related
    print("\n=== CANDIDATE ALTERNATES (name contains Client/Employee/Cost/Customer) ===")
    for t in existing:
        tl = t.lower()
        if any(x in tl for x in ("client", "customer", "employee", "emp", "cost", "center", "centre", "cust")):
            print(" ", t)

    conn.close()

if __name__ == "__main__":
    main()
