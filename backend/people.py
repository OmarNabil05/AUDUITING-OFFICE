"""
Phase 2 — Unified People API (Employee + User as one person).
"""
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional, List
import uuid
import hashlib

from auth import require_auth, require_permission, normalize_role_code

router = APIRouter(prefix="/api/pm/people", tags=["People"])

_get_connection = None


def init_people(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn


def _conn():
    if not _get_connection:
        raise HTTPException(500, "DB not initialized")
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    return conn


def _hash(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()


class PersonCreate(BaseModel):
    EmployeeName: str
    UserName: str
    Password: Optional[str] = None
    RoleCode: str = "EMPLOYEE"
    CostCenterGuide: Optional[str] = None
    Phone: Optional[str] = None
    Email: Optional[str] = None
    IsActive: bool = True
    JobTitle: Optional[str] = None  # optional HR label only (not RBAC)


class PersonUpdate(BaseModel):
    EmployeeName: Optional[str] = None
    Password: Optional[str] = None
    RoleCode: Optional[str] = None
    CostCenterGuide: Optional[str] = None
    Phone: Optional[str] = None
    Email: Optional[str] = None
    IsActive: Optional[bool] = None
    JobTitle: Optional[str] = None


def _role_guide(cur, role_code: str) -> str:
    code = normalize_role_code(role_code)
    cur.execute("SELECT CardGuide FROM PM_Roles WHERE RoleCode = ?", (code,))
    row = cur.fetchone()
    if not row:
        raise HTTPException(400, f"الدور غير موجود: {code}")
    return str(row[0])


@router.get("")
def list_people(
    active_only: bool = True,
    user: dict = Depends(require_permission("users", "view")),
):
    conn = _conn()
    try:
        cur = conn.cursor()
        sql = """
            SELECT e.CardGuide, e.EmployeeName, e.Role, e.CostCenterGuide, e.Phone, e.Email, e.IsActive,
                   cc.CostCenterName, cc.CostCenterCode,
                   u.CardGuide, u.UserName, u.IsActive, u.LastLoginAt,
                   r.RoleCode, r.RoleName
            FROM PM_Employees e
            LEFT JOIN PM_CostCenters cc ON cc.CardGuide = e.CostCenterGuide
            LEFT JOIN PM_Users u ON u.EmployeeGuide = e.CardGuide
            LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
            WHERE 1=1
        """
        if active_only:
            sql += " AND e.IsActive = 1"
        sql += " ORDER BY e.EmployeeName"
        cur.execute(sql)
        rows = cur.fetchall()
        people = []
        for r in rows:
            people.append({
                "EmployeeGuide": str(r[0]),
                "EmployeeName": r[1],
                "JobTitle": r[2],
                "CostCenterGuide": str(r[3]) if r[3] else None,
                "Phone": r[4],
                "Email": r[5],
                "IsActive": bool(r[6]),
                "DepartmentName": r[7] or "",
                "DepartmentCode": r[8] or "",
                "UserGuide": str(r[9]) if r[9] else None,
                "UserName": r[10],
                "UserActive": bool(r[11]) if r[11] is not None else None,
                "LastLoginAt": r[12].isoformat() if r[12] else None,
                "RoleCode": normalize_role_code(r[13]) if r[13] else None,
                "RoleName": r[14] or "",
                "HasLogin": bool(r[9]),
            })
        return {"people": people}
    finally:
        conn.close()


@router.post("")
def create_person(
    body: PersonCreate,
    user: dict = Depends(require_permission("users", "create")),
):
    if not body.Password:
        raise HTTPException(400, "كلمة المرور مطلوبة عند إنشاء حساب دخول")
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM PM_Users WHERE UserName = ?", (body.UserName,))
        if cur.fetchone():
            raise HTTPException(400, "اسم المستخدم مستخدم مسبقاً")

        role_guide = _role_guide(cur, body.RoleCode)
        emp_id = str(uuid.uuid4())
        user_id = str(uuid.uuid4())
        active = 1 if body.IsActive else 0

        cur.execute(
            """
            INSERT INTO PM_Employees
            (CardGuide, EmployeeName, Role, CostCenterGuide, Phone, Email, IsActive)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                emp_id,
                body.EmployeeName,
                body.JobTitle,
                body.CostCenterGuide or None,
                body.Phone,
                body.Email,
                active,
            ),
        )
        cur.execute(
            """
            INSERT INTO PM_Users
            (CardGuide, UserName, PasswordHash, FullName, Email, Phone, RoleGuide,
             EmployeeGuide, CostCenterGuide, IsActive)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                body.UserName,
                _hash(body.Password),
                body.EmployeeName,
                body.Email,
                body.Phone,
                role_guide,
                emp_id,
                body.CostCenterGuide or None,
                active,
            ),
        )
        conn.commit()
        return {
            "ok": True,
            "EmployeeGuide": emp_id,
            "UserGuide": user_id,
            "UserName": body.UserName,
            "RoleCode": normalize_role_code(body.RoleCode),
        }
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.patch("/{employee_id}")
def update_person(
    employee_id: str,
    body: PersonUpdate,
    user: dict = Depends(require_permission("users", "edit")),
):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT CardGuide FROM PM_Employees WHERE CardGuide = ?", (employee_id,))
        if not cur.fetchone():
            raise HTTPException(404, "الموظف غير موجود")

        emp_sets = []
        emp_params: List = []
        if body.EmployeeName is not None:
            emp_sets.append("EmployeeName = ?")
            emp_params.append(body.EmployeeName)
        if body.JobTitle is not None:
            emp_sets.append("Role = ?")
            emp_params.append(body.JobTitle)
        if body.CostCenterGuide is not None:
            emp_sets.append("CostCenterGuide = ?")
            emp_params.append(body.CostCenterGuide or None)
        if body.Phone is not None:
            emp_sets.append("Phone = ?")
            emp_params.append(body.Phone)
        if body.Email is not None:
            emp_sets.append("Email = ?")
            emp_params.append(body.Email)
        if body.IsActive is not None:
            emp_sets.append("IsActive = ?")
            emp_params.append(1 if body.IsActive else 0)
        if emp_sets:
            emp_params.append(employee_id)
            cur.execute(
                "UPDATE PM_Employees SET " + ", ".join(emp_sets) + " WHERE CardGuide = ?",
                emp_params,
            )

        cur.execute("SELECT CardGuide FROM PM_Users WHERE EmployeeGuide = ?", (employee_id,))
        urow = cur.fetchone()
        if urow:
            user_id = str(urow[0])
            user_sets = []
            user_params: List = []
            if body.EmployeeName is not None:
                user_sets.append("FullName = ?")
                user_params.append(body.EmployeeName)
            if body.Email is not None:
                user_sets.append("Email = ?")
                user_params.append(body.Email)
            if body.Phone is not None:
                user_sets.append("Phone = ?")
                user_params.append(body.Phone)
            if body.CostCenterGuide is not None:
                user_sets.append("CostCenterGuide = ?")
                user_params.append(body.CostCenterGuide or None)
            if body.IsActive is not None:
                user_sets.append("IsActive = ?")
                user_params.append(1 if body.IsActive else 0)
            if body.RoleCode is not None:
                user_sets.append("RoleGuide = ?")
                user_params.append(_role_guide(cur, body.RoleCode))
            if body.Password:
                user_sets.append("PasswordHash = ?")
                user_params.append(_hash(body.Password))
            if user_sets:
                user_params.append(user_id)
                cur.execute(
                    "UPDATE PM_Users SET " + ", ".join(user_sets) + " WHERE CardGuide = ?",
                    user_params,
                )
        elif body.RoleCode or body.Password:
            raise HTTPException(400, "لا يوجد حساب دخول لهذا الموظف — أنشئ شخصاً جديداً مع اسم مستخدم")

        conn.commit()
        return {"ok": True}
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.post("/{employee_id}/deactivate")
def deactivate_person(
    employee_id: str,
    user: dict = Depends(require_permission("users", "delete")),
):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE PM_Employees SET IsActive = 0 WHERE CardGuide = ?", (employee_id,))
        cur.execute("UPDATE PM_Users SET IsActive = 0 WHERE EmployeeGuide = ?", (employee_id,))
        conn.commit()
        return {"ok": True, "message": "تم تعطيل الموظف وحساب الدخول"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()
