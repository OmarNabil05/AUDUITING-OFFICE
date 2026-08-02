"""
نظام المصادقة — JWT + Role → Allowed Pages (editable)
هوية واحدة: موظف (PM_Employees) + حساب دخول (PM_Users) بعلاقة 1:1
"""
from fastapi import APIRouter, HTTPException, Depends, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional, Dict, List, Any
import jwt
import hashlib
from datetime import datetime, timedelta

from role_pages import (
    PAGE_CATALOG,
    ROLE_META,
    get_pages_for_role,
    permissions_dict_for_pages,
    role_pages_catalog,
    set_pages_for_role,
    ensure_role_pages_table,
)

auth_router = APIRouter(prefix="/api/auth", tags=["Authentication"])

_get_connection = None
JWT_SECRET = "pm-office-secret-2024-x9z"
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 12

security = HTTPBearer(auto_error=False)

ROLE_ALIASES = {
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
}

# Module id → page code for sidebar gating
MODULE_PERM_MAP = {
    "settings": "settings",
    "pm-users": "users",
    "pm-cost-centers": "cost_centers",
    "pm-employees": "users",
    "pm-clients": "clients",
    "pm-contracts": "contracts",
    "pm-tasks": "tasks",
    "pm-management": "management",
    "pm-client-requests": "portal_requests",
    "pm-correspondence": "portal_requests",
    "pm-portal-requests": "portal_requests",
    "pm-doc-circulation": "documents",
    "pm-task-templates": "task_templates",
    "pm-missions": "missions",
    "pm-documents": "documents",
    "pm-request-document": "request_document",
    "pm-email": "email",
    "pm-approvals": "approvals",
    "pm-reminders": "reminders",
    "pm-client-portal": "client_portal",
    "pm-invoicing": "invoicing",
    "pm-expenses": "expenses",
}

# Aliases when APIs ask for old module names
PAGE_ALIASES = {
    "people": "users",
    "employees": "users",
    "correspondence": "portal_requests",
    "client_requests": "portal_requests",
    "doc_circulation": "documents",
}


def init_auth(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn


def _hash_password(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()


def normalize_role_code(role_code: Optional[str]) -> str:
    code = (role_code or "EMPLOYEE").upper()
    return ROLE_ALIASES.get(code, code)


def _conn():
    if not _get_connection:
        return None
    return _get_connection()


def pages_for_role(role_code: Optional[str]) -> List[str]:
    code = normalize_role_code(role_code)
    conn = _conn()
    if not conn:
        from role_pages import DEFAULT_ROLE_PAGES
        return list(DEFAULT_ROLE_PAGES.get(code, DEFAULT_ROLE_PAGES["EMPLOYEE"]))
    try:
        return get_pages_for_role(conn, code)
    finally:
        conn.close()


def permissions_for_role(role_code: Optional[str]) -> Dict[str, List[str]]:
    return permissions_dict_for_pages(pages_for_role(role_code))


def create_token(user_data: dict) -> str:
    payload = {
        **user_data,
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRE_HOURS),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except Exception:
        return None


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Optional[dict]:
    token = None
    if credentials and credentials.credentials:
        token = credentials.credentials
    if not token:
        token = request.cookies.get("pm_auth_token")
    if not token:
        return None
    return verify_token(token)


def require_auth(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    user = get_current_user(request, credentials)
    if not user:
        raise HTTPException(401, "مطلوب تسجيل الدخول")
    return user


def resolve_page_code(module: str) -> str:
    m = (module or "").strip()
    return PAGE_ALIASES.get(m, m)


def check_permission(user: dict, module: str, action: str = "view") -> bool:
    """Page-level: if the role has the page, access is allowed (action ignored)."""
    page = resolve_page_code(module)
    pages = pages_for_role(user.get("role_code"))
    return page in pages


def require_permission(module: str, action: str = "view"):
    def _check(user: dict = Depends(require_auth)):
        if not check_permission(user, module, action):
            raise HTTPException(403, f"ليس لديك صلاحية على الصفحة: {module}")
        return user
    return _check


def _load_identity(cur, username: str, pw_hash: str):
    cur.execute(
        """
        SELECT u.CardGuide, u.UserName, u.FullName, u.RoleGuide, r.RoleName, r.RoleCode,
               u.EmployeeGuide, u.CostCenterGuide,
               e.EmployeeName, e.CostCenterGuide, cc.CostCenterName
        FROM PM_Users u
        LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
        LEFT JOIN PM_Employees e ON e.CardGuide = u.EmployeeGuide
        LEFT JOIN PM_CostCenters cc ON cc.CardGuide = COALESCE(u.CostCenterGuide, e.CostCenterGuide)
        WHERE u.UserName = ? AND u.PasswordHash = ? AND u.IsActive = 1
        """,
        (username, pw_hash),
    )
    return cur.fetchone()


def _identity_dict(row) -> dict:
    raw_role = row[5] or "EMPLOYEE"
    role_code = normalize_role_code(raw_role)
    dept_id = str(row[7]) if row[7] else (str(row[9]) if row[9] else None)
    employee_id = str(row[6]) if row[6] else None
    return {
        "user_id": str(row[0]),
        "employee_id": employee_id,
        "username": row[1],
        "full_name": row[2] or row[8] or row[1],
        "role_guide": str(row[3]) if row[3] else None,
        "role_name": row[4] or role_code,
        "role_code": role_code,
        "legacy_role_code": raw_role,
        "department_id": dept_id,
        "department_name": row[10] or None,
    }


class LoginRequest(BaseModel):
    username: str
    password: str


class RolePagesUpdate(BaseModel):
    pages: List[str]


@auth_router.post("/login")
def login(req: LoginRequest):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        row = _load_identity(cur, req.username, _hash_password(req.password))
        if not row:
            raise HTTPException(401, "اسم المستخدم أو كلمة المرور غير صحيحة")

        user_data = _identity_dict(row)
        if not user_data.get("employee_id"):
            raise HTTPException(
                403,
                "حساب الدخول غير مرتبط بموظف. شغّل ترحيل الهوية أو اربط الموظف من الإدارة.",
            )

        cur.execute("UPDATE PM_Users SET LastLoginAt = GETDATE() WHERE CardGuide = ?", (user_data["user_id"],))
        conn.commit()

        allowed = get_pages_for_role(conn, user_data["role_code"])
        token = create_token(user_data)
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": JWT_EXPIRE_HOURS * 3600,
            "user": user_data,
            "allowed_pages": allowed,
            "permissions": permissions_dict_for_pages(allowed),
            "page_catalog": PAGE_CATALOG,
            "module_perm_map": MODULE_PERM_MAP,
        }
    finally:
        conn.close()


@auth_router.get("/me")
def me(user: dict = Depends(require_auth)):
    allowed = pages_for_role(user.get("role_code"))
    return {
        "user": user,
        "allowed_pages": allowed,
        "permissions": permissions_dict_for_pages(allowed),
        "page_catalog": PAGE_CATALOG,
        "module_perm_map": MODULE_PERM_MAP,
    }


@auth_router.post("/logout")
def logout(user: dict = Depends(require_auth)):
    return {"ok": True, "message": "تم تسجيل الخروج", "user_id": user.get("user_id")}


@auth_router.get("/roles-catalog")
def roles_catalog(user: dict = Depends(require_auth)):
    if not check_permission(user, "roles") and not check_permission(user, "users"):
        raise HTTPException(403, "غير مصرح")
    conn = _conn()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        return role_pages_catalog(conn)
    finally:
        conn.close()


@auth_router.put("/role-pages/{role_code}")
def update_role_pages(role_code: str, body: RolePagesUpdate, user: dict = Depends(require_auth)):
    """Save checked pages for a role (including HEAD)."""
    if not check_permission(user, "roles") and not check_permission(user, "users"):
        raise HTTPException(403, "غير مصرح بتعديل الأدوار")
    conn = _conn()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        saved = set_pages_for_role(conn, role_code, body.pages or [])
        return {"ok": True, "role_code": role_code.upper(), "pages": saved}
    except ValueError as e:
        raise HTTPException(400, str(e))
    finally:
        conn.close()


# Backward-compatible exports used elsewhere
ROLE_CATALOG = ROLE_META
NAV_PAGES = PAGE_CATALOG
