"""
Phase 2 — Department team management (إدارة فريقي).
Managers see/assign only within their department.
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from typing import Optional

from auth import require_permission, normalize_role_code

router = APIRouter(prefix="/api/pm/management", tags=["Management"])

_get_connection = None


def init_management(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn


def _conn():
    if not _get_connection:
        raise HTTPException(500, "DB not initialized")
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    return conn


def _dept_of(user: dict) -> Optional[str]:
    return user.get("department_id") or None


@router.get("/team")
def list_team(user: dict = Depends(require_permission("management", "view"))):
    """Employees in the caller's department. HEAD may pass any dept via query later."""
    role = normalize_role_code(user.get("role_code"))
    dept = _dept_of(user)
    if role != "HEAD" and not dept:
        raise HTTPException(400, "حسابك غير مرتبط بقسم — عيّن القسم أولاً")

    conn = _conn()
    try:
        cur = conn.cursor()
        if role == "HEAD" and not dept:
            cur.execute(
                """
                SELECT e.CardGuide, e.EmployeeName, e.IsActive, cc.CostCenterName,
                       u.UserName, r.RoleCode, r.RoleName
                FROM PM_Employees e
                LEFT JOIN PM_CostCenters cc ON cc.CardGuide = e.CostCenterGuide
                LEFT JOIN PM_Users u ON u.EmployeeGuide = e.CardGuide
                LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
                WHERE e.IsActive = 1
                ORDER BY cc.CostCenterName, e.EmployeeName
                """
            )
        else:
            cur.execute(
                """
                SELECT e.CardGuide, e.EmployeeName, e.IsActive, cc.CostCenterName,
                       u.UserName, r.RoleCode, r.RoleName
                FROM PM_Employees e
                LEFT JOIN PM_CostCenters cc ON cc.CardGuide = e.CostCenterGuide
                LEFT JOIN PM_Users u ON u.EmployeeGuide = e.CardGuide
                LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
                WHERE e.IsActive = 1 AND e.CostCenterGuide = ?
                ORDER BY e.EmployeeName
                """,
                (dept,),
            )
        rows = cur.fetchall()
        return {
            "department_id": dept,
            "department_name": user.get("department_name"),
            "members": [
                {
                    "EmployeeGuide": str(r[0]),
                    "EmployeeName": r[1],
                    "IsActive": bool(r[2]),
                    "CostCenterName": r[3],
                    "UserName": r[4],
                    "RoleCode": r[5],
                    "RoleName": r[6],
                }
                for r in rows
            ],
        }
    finally:
        conn.close()


class AssignCheck(BaseModel):
    target_employee_id: str


@router.post("/can-assign")
def can_assign(
    body: AssignCheck,
    user: dict = Depends(require_permission("management", "assign")),
):
    """Enforce: department managers may only assign within their department."""
    role = normalize_role_code(user.get("role_code"))
    if role == "HEAD":
        return {"allowed": True, "reason": "head"}

    dept = _dept_of(user)
    if not dept:
        return {"allowed": False, "reason": "manager_has_no_department"}

    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT CostCenterGuide FROM PM_Employees WHERE CardGuide = ? AND IsActive = 1",
            (body.target_employee_id,),
        )
        row = cur.fetchone()
        if not row:
            return {"allowed": False, "reason": "target_not_found"}
        target_dept = str(row[0]) if row[0] else None
        if target_dept != dept:
            return {"allowed": False, "reason": "outside_department"}
        return {"allowed": True, "reason": "same_department"}
    finally:
        conn.close()
