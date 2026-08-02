"""
Phase 2 — Non-destructive identity migration.

Strategy (NO table drops):
1. Ensure primitive roles exist in PM_Roles (HEAD, DEPARTMENT_MANAGER, EMPLOYEE,
   CUSTOMER_SERVICE, DOCUMENT_MANAGER). Old roles remain for history.
2. Remap each PM_Users.RoleGuide from legacy codes → primitive role Guide.
3. For every active user without EmployeeGuide: create a PM_Employees row and link it.
4. Sync CostCenterGuide from employee → user when user has none.
5. Employees without login stay as HR-only records (reported, not deleted).

Reversible: old RoleGuide values are not deleted; only active users are remapped.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

PRIMITIVE_ROLES = [
    ("HEAD", "رئيس / مدير عام", "Head — إدارة عامة وصلاحيات واسعة", 1),
    ("DEPARTMENT_MANAGER", "مدير قسم", "Department Manager — إدارة فريق القسم", 2),
    ("EMPLOYEE", "موظف", "Employee — مهام وطلبات مستندات", 3),
    ("CUSTOMER_SERVICE", "خدمة العملاء", "Customer Service — طلبات البورتال والتوجيه", 4),
    ("DOCUMENT_MANAGER", "مسؤول المستندات", "Document Manager — الأرشيف وطلبات المستندات", 5),
]

LEGACY_ROLE_MAP = {
    "PARTNER": "HEAD",
    "DIRECTOR": "HEAD",
    "ADMIN": "HEAD",
    "DEVELOPER": "HEAD",
    "MANAGER": "DEPARTMENT_MANAGER",
    "SENIOR": "EMPLOYEE",
    "JUNIOR": "EMPLOYEE",
    "SUPPORT": "EMPLOYEE",
    "CS": "CUSTOMER_SERVICE",
    "BILLING": "EMPLOYEE",
    "HR": "EMPLOYEE",
    # already primitive
    "HEAD": "HEAD",
    "DEPARTMENT_MANAGER": "DEPARTMENT_MANAGER",
    "EMPLOYEE": "EMPLOYEE",
    "CUSTOMER_SERVICE": "CUSTOMER_SERVICE",
    "DOCUMENT_MANAGER": "DOCUMENT_MANAGER",
}


def _role_guides(cur) -> Dict[str, str]:
    cur.execute("SELECT RoleCode, CardGuide FROM PM_Roles")
    out = {}
    for code, guide in cur.fetchall():
        if code:
            out[str(code).upper()] = str(guide)
    return out


def ensure_primitive_roles(cur) -> Dict[str, str]:
    guides = _role_guides(cur)
    for code, name, _desc, sort in PRIMITIVE_ROLES:
        if code in guides:
            continue
        g = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO PM_Roles (CardGuide, RoleCode, RoleName, RoleLevel, SortOrder, IsActive)
            VALUES (?, ?, ?, ?, ?, 1)
            """,
            (g, code, name, sort, sort),
        )
        guides[code] = g
    return _role_guides(cur)


def run_phase2_identity_migration(conn) -> Dict[str, Any]:
    """Apply safe identity migration. Caller may commit."""
    cur = conn.cursor()
    report: Dict[str, Any] = {
        "roles_ensured": [],
        "users_role_mapped": [],
        "users_employee_linked": [],
        "employees_without_login": [],
        "ambiguous": [],
        "errors": [],
    }

    try:
        guides = ensure_primitive_roles(cur)
        report["roles_ensured"] = list(guides.keys())

        # Remap user roles
        cur.execute(
            """
            SELECT u.CardGuide, u.UserName, u.FullName, u.EmployeeGuide, u.CostCenterGuide,
                   r.RoleCode, u.IsActive
            FROM PM_Users u
            LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
            """
        )
        users = cur.fetchall()
        for row in users:
            user_id = str(row[0])
            username = row[1]
            full_name = row[2] or username or "موظف"
            emp_guide = str(row[3]) if row[3] else None
            cc_guide = str(row[4]) if row[4] else None
            role_code = (row[5] or "").upper()
            is_active = bool(row[6])

            target = LEGACY_ROLE_MAP.get(role_code)
            if target and guides.get(target) and role_code != target:
                cur.execute(
                    "UPDATE PM_Users SET RoleGuide = ? WHERE CardGuide = ?",
                    (guides[target], user_id),
                )
                report["users_role_mapped"].append(
                    {"username": username, "from": role_code or None, "to": target}
                )
            elif not role_code and is_active and guides.get("EMPLOYEE"):
                cur.execute(
                    "UPDATE PM_Users SET RoleGuide = ? WHERE CardGuide = ?",
                    (guides["EMPLOYEE"], user_id),
                )
                report["users_role_mapped"].append(
                    {"username": username, "from": None, "to": "EMPLOYEE"}
                )

            if is_active and not emp_guide:
                eg = str(uuid.uuid4())
                cur.execute(
                    """
                    INSERT INTO PM_Employees
                    (CardGuide, EmployeeName, Role, CostCenterGuide, Phone, Email, IsActive)
                    VALUES (?, ?, ?, ?, NULL, NULL, 1)
                    """,
                    (eg, full_name, None, cc_guide),
                )
                cur.execute(
                    "UPDATE PM_Users SET EmployeeGuide = ? WHERE CardGuide = ?",
                    (eg, user_id),
                )
                report["users_employee_linked"].append(
                    {"username": username, "employee_id": eg, "created": True}
                )
            elif emp_guide and not cc_guide:
                cur.execute(
                    "SELECT CostCenterGuide FROM PM_Employees WHERE CardGuide = ?",
                    (emp_guide,),
                )
                er = cur.fetchone()
                if er and er[0]:
                    cur.execute(
                        "UPDATE PM_Users SET CostCenterGuide = ? WHERE CardGuide = ?",
                        (str(er[0]), user_id),
                    )

        # Employees without any user login
        cur.execute(
            """
            SELECT e.CardGuide, e.EmployeeName, e.IsActive
            FROM PM_Employees e
            WHERE NOT EXISTS (
                SELECT 1 FROM PM_Users u WHERE u.EmployeeGuide = e.CardGuide
            )
            """
        )
        for erow in cur.fetchall():
            report["employees_without_login"].append(
                {
                    "employee_id": str(erow[0]),
                    "name": erow[1],
                    "active": bool(erow[2]),
                    "note": "HR-only — no automatic login created",
                }
            )

        conn.commit()
    except Exception as ex:
        try:
            conn.rollback()
        except Exception:
            pass
        report["errors"].append(str(ex))
        raise

    return report
