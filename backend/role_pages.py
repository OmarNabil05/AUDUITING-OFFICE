"""
Role → Allowed Pages (editable checkboxes).

Page-level only — no action matrix.
Head uses the same mechanism as every other role.
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

# Catalog of pages that can be checked on a role
PAGE_CATALOG: List[Dict[str, str]] = [
    {"code": "tasks", "name": "المهام", "module": "pm-tasks"},
    {"code": "task_templates", "name": "خصائص المهام", "module": "pm-task-templates"},
    {"code": "request_document", "name": "طلب مستند", "module": "pm-request-document"},
    {"code": "management", "name": "إدارة فريقي", "module": "pm-management"},
    {"code": "users", "name": "الموظفون والمستخدمون", "module": "pm-users"},
    {"code": "roles", "name": "الأدوار (تعديل الصفحات)", "module": "pm-users"},
    {"code": "portal_requests", "name": "طلبات البورتال", "module": "pm-portal-requests"},
    {"code": "documents", "name": "المستندات (أرشيف / طلبات / نشاط)", "module": "pm-documents"},
    {"code": "contracts", "name": "العقود", "module": "pm-contracts"},
    {"code": "cost_centers", "name": "الأقسام", "module": "pm-cost-centers"},
    {"code": "clients", "name": "العملاء", "module": "pm-clients"},
    {"code": "settings", "name": "إعدادات الاتصال", "module": "settings"},
    {"code": "missions", "name": "البعثات الميدانية", "module": "pm-missions"},
    {"code": "email", "name": "رسائل المتابعة", "module": "pm-email"},
    {"code": "approvals", "name": "الموافقات الإدارية", "module": "pm-approvals"},
    {"code": "reminders", "name": "التنبيهات والتذكيرات", "module": "pm-reminders"},
    {"code": "client_portal", "name": "بورتال العملاء", "module": "pm-client-portal"},
    {"code": "invoicing", "name": "الفوترة والتحصيل", "module": "pm-invoicing"},
    {"code": "expenses", "name": "المصروفات", "module": "pm-expenses"},
]

# Default seeds only — all editable later (including HEAD)
DEFAULT_ROLE_PAGES: Dict[str, List[str]] = {
    "EMPLOYEE": ["tasks", "task_templates", "request_document"],
    "DEPARTMENT_MANAGER": ["tasks", "task_templates", "request_document", "management"],
    "CUSTOMER_SERVICE": ["portal_requests", "tasks"],
    "DOCUMENT_MANAGER": ["documents", "request_document"],
    "HEAD": [
        "users", "roles", "tasks", "task_templates", "request_document", "management",
        "portal_requests", "documents", "contracts", "cost_centers", "clients",
        "settings", "missions", "email", "approvals", "reminders",
        "client_portal", "invoicing", "expenses",
    ],
}

ROLE_META = [
    {"code": "HEAD", "name": "رئيس / مدير عام", "description": "صلاحيات حسب الصفحات المحددة لهذا الدور (قابلة للتعديل)."},
    {"code": "DEPARTMENT_MANAGER", "name": "مدير قسم", "description": "مهام + فريق القسم حسب الصفحات المحددة."},
    {"code": "EMPLOYEE", "name": "موظف", "description": "مهام وخصائص المهام وطلب مستند حسب الصفحات المحددة."},
    {"code": "CUSTOMER_SERVICE", "name": "خدمة العملاء", "description": "طلبات البورتال حسب الصفحات المحددة."},
    {"code": "DOCUMENT_MANAGER", "name": "مسؤول المستندات", "description": "المستندات والطلبات والنشاط حسب الصفحات المحددة."},
]

CREATE_TABLE_SQL = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_RolePages')
CREATE TABLE PM_RolePages (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleCode NVARCHAR(50) NOT NULL,
    PageCode NVARCHAR(50) NOT NULL,
    CreatedAt DATETIME DEFAULT GETDATE(),
    CONSTRAINT UQ_PM_RolePages UNIQUE (RoleCode, PageCode)
)
"""

_get_connection = None


def init_role_pages(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn


def ensure_role_pages_table(conn) -> Dict[str, Any]:
    cur = conn.cursor()
    cur.execute(CREATE_TABLE_SQL)
    seeded = []
    for role_code, pages in DEFAULT_ROLE_PAGES.items():
        cur.execute("SELECT COUNT(*) FROM PM_RolePages WHERE RoleCode = ?", (role_code,))
        if (cur.fetchone()[0] or 0) > 0:
            continue
        for page in pages:
            cur.execute(
                "INSERT INTO PM_RolePages (CardGuide, RoleCode, PageCode) VALUES (?, ?, ?)",
                (str(uuid.uuid4()), role_code, page),
            )
        seeded.append(role_code)
    conn.commit()
    return {"seeded_roles": seeded}


def get_pages_for_role(conn, role_code: str) -> List[str]:
    code = (role_code or "EMPLOYEE").upper()
    cur = conn.cursor()
    cur.execute("SELECT PageCode FROM PM_RolePages WHERE RoleCode = ?", (code,))
    pages = [str(r[0]) for r in cur.fetchall() if r[0]]
    if pages:
        return pages
    # Fallback to defaults if not seeded yet
    return list(DEFAULT_ROLE_PAGES.get(code, DEFAULT_ROLE_PAGES["EMPLOYEE"]))


def permissions_dict_for_pages(pages: List[str]) -> Dict[str, List[str]]:
    """Frontend-compatible: each allowed page gets view (page-level model)."""
    return {p: ["view"] for p in pages}


def set_pages_for_role(conn, role_code: str, page_codes: List[str]) -> List[str]:
    code = (role_code or "").upper()
    valid = {p["code"] for p in PAGE_CATALOG}
    if code not in {m["code"] for m in ROLE_META}:
        raise ValueError(f"دور غير معروف: {code}")
    cleaned = []
    seen = set()
    for p in page_codes or []:
        p = str(p).strip()
        if p in valid and p not in seen:
            cleaned.append(p)
            seen.add(p)
    cur = conn.cursor()
    cur.execute("DELETE FROM PM_RolePages WHERE RoleCode = ?", (code,))
    for p in cleaned:
        cur.execute(
            "INSERT INTO PM_RolePages (CardGuide, RoleCode, PageCode) VALUES (?, ?, ?)",
            (str(uuid.uuid4()), code, p),
        )
    conn.commit()
    return cleaned


def role_pages_catalog(conn) -> Dict[str, Any]:
    cur = conn.cursor()
    roles = []
    for meta in ROLE_META:
        pages = get_pages_for_role(conn, meta["code"])
        page_set = set(pages)
        roles.append({
            **meta,
            "allowed_pages": pages,
            "pages": [
                {
                    **p,
                    "allowed": p["code"] in page_set,
                }
                for p in PAGE_CATALOG
            ],
        })
    return {"roles": roles, "page_catalog": PAGE_CATALOG}
