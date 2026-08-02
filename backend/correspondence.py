"""
المراسلات (وارد/صادر) + توجيه خدمة العملاء
Sequential / Parallel routing to employees
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid

router = APIRouter(prefix="/api/pm/correspondence", tags=["Correspondence"])

_get_connection = None

# 1A + 1B: desk access by role OR Customer Service cost center
CS_ROLE_CODES = {
    "ADMIN", "PARTNER", "MANAGER", "DIRECTOR", "CS", "HEAD", "CUSTOMER_SERVICE",
}
CS_COST_CENTER_CODE = "CC-CS"


def init_correspondence(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn


def _conn():
    if not _get_connection:
        raise HTTPException(500, "DB not initialized")
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    return conn


def _cs_cost_center_id(cur):
    cur.execute(
        "SELECT CardGuide FROM PM_CostCenters WHERE CostCenterCode = ? AND IsActive = 1",
        (CS_COST_CENTER_CODE,),
    )
    row = cur.fetchone()
    return str(row[0]) if row else None


def _guid_or_none(value):
    """ClosedBy/CreatedBy columns are UNIQUEIDENTIFIER — reject display names like 'CS'."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return str(uuid.UUID(text))
    except (ValueError, AttributeError, TypeError):
        return None


def can_access_cs_desk(cur, role_code: Optional[str] = None, employee_id: Optional[str] = None, user_id: Optional[str] = None) -> bool:
    """True if role is a CS desk role OR person belongs to CC-CS cost center."""
    if role_code and role_code.upper() in CS_ROLE_CODES:
        return True

    cc_id = _cs_cost_center_id(cur)
    if not cc_id:
        return bool(role_code and role_code.upper() in CS_ROLE_CODES)

    if employee_id:
        cur.execute(
            "SELECT 1 FROM PM_Employees WHERE CardGuide = ? AND CostCenterGuide = ?",
            (employee_id, cc_id),
        )
        if cur.fetchone():
            return True

    if user_id:
        cur.execute(
            """
            SELECT 1 FROM PM_Users u
            WHERE u.CardGuide = ?
              AND (
                u.CostCenterGuide = ?
                OR u.EmployeeGuide IN (SELECT CardGuide FROM PM_Employees WHERE CostCenterGuide = ?)
              )
            """,
            (user_id, cc_id, cc_id),
        )
        if cur.fetchone():
            return True

    return False


def _require_cs_access(cur, role_code=None, employee_id=None, user_id=None):
    if not can_access_cs_desk(cur, role_code, employee_id, user_id):
        raise HTTPException(
            403,
            "غير مصرح: يلزم دور خدمة العملاء/الإدارة أو الانتماء لمركز تكلفة CC-CS",
        )


def _notify_cs_desk(cur, title: str, body: str, correspondence_guide: str = None, notif_type: str = "info"):
    nid = str(uuid.uuid4())
    cur.execute(
        """
        INSERT INTO PM_DeskNotifications
        (CardGuide, Desk, NotificationType, Title, Body, CorrespondenceGuide, IsRead, CreatedAt)
        VALUES (?, 'CS', ?, ?, ?, ?, 0, GETDATE())
        """,
        (nid, notif_type, title, body, correspondence_guide),
    )
    return nid


def _close_inbound_with_outbound(cur, corr_id: str, reply_notes: str, subject: str = None, closed_by: str = None, notify_client_user_id: int = None):
    """Shared auto/manual صادر + close logic. Caller commits."""
    closed_by_guid = _guid_or_none(closed_by)
    cur.execute(
        """
        SELECT CardGuide, Subject, PortalRequestId, PortalClientId, Status
        FROM PM_Correspondence WHERE CardGuide = ? AND Direction = 'IN'
        """,
        (corr_id,),
    )
    corr = cur.fetchone()
    if not corr:
        raise HTTPException(404, "الوارد غير موجود")
    if corr[4] == "closed":
        return {"outbound_id": None, "already_closed": True}

    out_id = str(uuid.uuid4())
    out_subject = subject or f"رد تلقائي: {corr[1]}"
    cur.execute(
        """
        INSERT INTO PM_Correspondence
        (CardGuide, Direction, SourceType, PortalRequestId, PortalClientId,
         Subject, Body, Priority, Status, Desk, RelatedInGuide, ClosedBy,
         ReplyNotes, CreatedAt, UpdatedAt, ClosedAt)
        VALUES (?, 'OUT', 'auto_reply', ?, ?, ?, ?, 'normal', 'closed', 'CS', ?, ?,
                ?, GETDATE(), GETDATE(), GETDATE())
        """,
        (
            out_id,
            corr[2],
            corr[3],
            out_subject,
            reply_notes,
            corr_id,
            closed_by_guid,
            reply_notes,
        ),
    )
    cur.execute(
        """
        UPDATE PM_Correspondence
        SET Status = 'closed', ClosedBy = ?, ReplyNotes = ?, ClosedAt = GETDATE(), UpdatedAt = GETDATE()
        WHERE CardGuide = ?
        """,
        (closed_by_guid, reply_notes, corr_id),
    )
    if corr[2]:
        cur.execute(
            """
            UPDATE client_requests
            SET status = 'resolved', response_notes = ?, responded_at = GETDATE(), updated_at = GETDATE()
            WHERE id = ?
            """,
            (reply_notes, corr[2]),
        )

    # ربط الصادر ببورتال العميل تلقائياً: إن لم يُمرَّر user_id نحلّه من PortalClientId
    resolved_user_id = notify_client_user_id
    if not resolved_user_id and corr[3] is not None:
        try:
            cur.execute(
                "SELECT TOP 1 id FROM client_users WHERE client_id = ? AND is_active = 1 ORDER BY id",
                (int(corr[3]),),
            )
            urow = cur.fetchone()
            if urow:
                resolved_user_id = int(urow[0])
        except Exception:
            resolved_user_id = None

    if resolved_user_id:
        try:
            cur.execute(
                """
                INSERT INTO client_notifications
                (client_user_id, notification_type, title, body, sent_at, is_read, created_at)
                VALUES (?, 'reply', ?, ?, GETDATE(), 0, GETDATE())
                """,
                (resolved_user_id, out_subject, reply_notes),
            )
        except Exception:
            pass

    _notify_cs_desk(
        cur,
        title=f"إغلاق تلقائي: {corr[1]}",
        body=reply_notes,
        correspondence_guide=corr_id,
        notif_type="auto_closed",
    )
    return {"outbound_id": out_id, "already_closed": False, "subject": out_subject, "notified_user_id": resolved_user_id}


class RouteEmployee(BaseModel):
    EmployeeGuide: str
    Title: Optional[str] = None
    SequenceNo: Optional[int] = None


class RouteRequest(BaseModel):
    Mode: str  # sequential | parallel
    Title: Optional[str] = None
    Notes: Optional[str] = None
    CreatedBy: Optional[str] = None
    Employees: List[RouteEmployee]


class OutboundRequest(BaseModel):
    Subject: Optional[str] = None
    ReplyNotes: str
    ClosedBy: Optional[str] = None
    NotifyClientUserId: Optional[int] = None


def create_inbound_from_portal(
    conn,
    portal_request_id: int,
    portal_client_id: int,
    subject: str,
    body: str = None,
    priority: str = "normal",
):
    """Called when a portal client_request is created. Safe to call from other modules."""
    cur = conn.cursor()
    # Avoid duplicate inbound for same portal request
    cur.execute(
        "SELECT CardGuide FROM PM_Correspondence WHERE PortalRequestId = ? AND Direction = 'IN'",
        (portal_request_id,),
    )
    row = cur.fetchone()
    if row:
        return str(row[0])

    g = str(uuid.uuid4())
    cur.execute(
        """
        INSERT INTO PM_Correspondence
        (CardGuide, Direction, SourceType, PortalRequestId, PortalClientId,
         Subject, Body, Priority, Status, Desk, CreatedAt, UpdatedAt)
        VALUES (?, 'IN', 'portal_request', ?, ?, ?, ?, ?, 'new', 'CS', GETDATE(), GETDATE())
        """,
        (g, portal_request_id, portal_client_id, subject, body, priority or "normal"),
    )
    try:
        _notify_cs_desk(
            cur,
            title=f"وارد جديد: {subject}",
            body=body or subject,
            correspondence_guide=g,
            notif_type="inbound",
        )
    except Exception:
        pass
    conn.commit()
    return g


@router.get("/access-check")
def access_check(
    role_code: Optional[str] = None,
    employee_id: Optional[str] = None,
    user_id: Optional[str] = None,
):
    """Check if caller can use CS desk (role OR CC-CS membership)."""
    conn = _conn()
    try:
        cur = conn.cursor()
        allowed = can_access_cs_desk(cur, role_code, employee_id, user_id)
        cc_id = _cs_cost_center_id(cur)
        return {
            "status": "success",
            "allowed": allowed,
            "cs_roles": sorted(CS_ROLE_CODES),
            "cs_cost_center_code": CS_COST_CENTER_CODE,
            "cs_cost_center_id": cc_id,
            "rules": "role in CS roles OR employee/user linked to cost center CC-CS",
        }
    finally:
        conn.close()


@router.get("/desk-notifications")
def list_desk_notifications(
    desk: str = "CS",
    unread_only: bool = False,
    role_code: Optional[str] = None,
    employee_id: Optional[str] = None,
    user_id: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
):
    conn = _conn()
    try:
        cur = conn.cursor()
        _require_cs_access(cur, role_code, employee_id, user_id)
        sql = """
            SELECT CardGuide, Desk, NotificationType, Title, Body, CorrespondenceGuide, IsRead, CreatedAt
            FROM PM_DeskNotifications
            WHERE Desk = ?
        """
        params = [desk]
        if unread_only:
            sql += " AND IsRead = 0"
        sql += " ORDER BY CreatedAt DESC"
        cur.execute(sql, params)
        rows = cur.fetchall()[:limit]
        items = [{
            "CardGuide": str(r[0]),
            "Desk": r[1],
            "NotificationType": r[2],
            "Title": r[3],
            "Body": r[4],
            "CorrespondenceGuide": str(r[5]) if r[5] else None,
            "IsRead": bool(r[6]),
            "CreatedAt": r[7].isoformat() if r[7] else None,
        } for r in rows]
        return {"status": "success", "items": items, "count": len(items)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.post("/desk-notifications/{notif_id}/read")
def mark_desk_notification_read(notif_id: str):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE PM_DeskNotifications SET IsRead = 1, ReadAt = GETDATE() WHERE CardGuide = ?",
            (notif_id,),
        )
        conn.commit()
        return {"status": "success"}
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.get("/inbox")
def list_inbox(
    status: Optional[str] = None,
    desk: str = "CS",
    role_code: Optional[str] = None,
    employee_id: Optional[str] = None,
    user_id: Optional[str] = None,
):
    """صندوق وارد خدمة العملاء — يتطلب دور CS/إدارة أو مركز تكلفة CC-CS"""
    conn = _conn()
    try:
        cur = conn.cursor()
        _require_cs_access(cur, role_code, employee_id, user_id)
        sql = """
            SELECT c.CardGuide, c.Direction, c.SourceType, c.PortalRequestId, c.PortalClientId,
                   c.Subject, c.Body, c.Priority, c.Status, c.Desk, c.CreatedAt, c.UpdatedAt,
                   cr.title, cr.status as portal_status, cr.attachment_url
            FROM PM_Correspondence c
            LEFT JOIN client_requests cr ON cr.id = c.PortalRequestId
            WHERE c.Direction = 'IN' AND c.Desk = ?
        """
        params = [desk]
        if status:
            sql += " AND c.Status = ?"
            params.append(status)
        else:
            sql += " AND c.Status IN ('new','routed','in_progress','awaiting_reply')"
        sql += " ORDER BY CASE c.Priority WHEN 'high' THEN 1 WHEN 'normal' THEN 2 ELSE 3 END, c.CreatedAt DESC"

        cur.execute(sql, params)
        items = []
        for r in cur.fetchall():
            items.append({
                "CardGuide": str(r[0]),
                "Direction": r[1],
                "SourceType": r[2],
                "PortalRequestId": r[3],
                "PortalClientId": r[4],
                "Subject": r[5],
                "Body": r[6],
                "Priority": r[7],
                "Status": r[8],
                "Desk": r[9],
                "CreatedAt": r[10].isoformat() if r[10] else None,
                "UpdatedAt": r[11].isoformat() if r[11] else None,
                "PortalTitle": r[12],
                "PortalStatus": r[13],
                "AttachmentUrl": r[14],
            })
        return {"status": "success", "items": items, "count": len(items)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.get("/item/{corr_id}")
def get_correspondence(corr_id: str):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.CardGuide, c.Direction, c.SourceType, c.PortalRequestId, c.PortalClientId,
                   c.Subject, c.Body, c.Priority, c.Status, c.Desk, c.RelatedInGuide,
                   c.ReplyNotes, c.CreatedAt, c.UpdatedAt, c.ClosedAt,
                   cr.title, cr.description, cr.status, cr.attachment_url, cr.priority,
                   cr.request_type, ISNULL(pc.ClientName, cu.full_name) AS ClientName, cu.username
            FROM PM_Correspondence c
            LEFT JOIN client_requests cr ON cr.id = c.PortalRequestId
            LEFT JOIN client_users cu ON cu.client_id = c.PortalClientId
            LEFT JOIN PM_Clients pc ON CONVERT(NVARCHAR(50), pc.CardGuide) = cu.pm_client_guide
            WHERE c.CardGuide = ?
            """,
            (corr_id,),
        )
        r = cur.fetchone()
        if not r:
            raise HTTPException(404, "المراسلة غير موجودة")

        cur.execute(
            """
            SELECT p.CardGuide, p.Mode, p.Title, p.Notes, p.Status, p.CreatedAt, p.CompletedAt
            FROM PM_RoutingPackages p
            WHERE p.CorrespondenceGuide = ?
            ORDER BY p.CreatedAt DESC
            """,
            (corr_id,),
        )
        packages = []
        for p in cur.fetchall():
            pkg_id = str(p[0])
            cur.execute(
                """
                SELECT a.CardGuide, a.EmployeeGuide, e.EmployeeName, a.SequenceNo,
                       a.TaskGuide, a.Title, a.Status, a.ActivatedAt, a.CompletedAt
                FROM PM_RoutingAssignments a
                LEFT JOIN PM_Employees e ON e.CardGuide = a.EmployeeGuide
                WHERE a.PackageGuide = ?
                ORDER BY a.SequenceNo, a.CreatedAt
                """,
                (pkg_id,),
            )
            assignments = [{
                "CardGuide": str(a[0]),
                "EmployeeGuide": str(a[1]) if a[1] else None,
                "EmployeeName": a[2],
                "SequenceNo": a[3],
                "TaskGuide": str(a[4]) if a[4] else None,
                "Title": a[5],
                "Status": a[6],
                "ActivatedAt": a[7].isoformat() if a[7] else None,
                "CompletedAt": a[8].isoformat() if a[8] else None,
            } for a in cur.fetchall()]
            packages.append({
                "CardGuide": pkg_id,
                "Mode": p[1],
                "Title": p[2],
                "Notes": p[3],
                "Status": p[4],
                "CreatedAt": p[5].isoformat() if p[5] else None,
                "CompletedAt": p[6].isoformat() if p[6] else None,
                "Assignments": assignments,
            })

        return {
            "status": "success",
            "correspondence": {
                "CardGuide": str(r[0]),
                "Direction": r[1],
                "SourceType": r[2],
                "PortalRequestId": r[3],
                "PortalClientId": r[4],
                "Subject": r[5],
                "Body": r[6],
                "Priority": r[7],
                "Status": r[8],
                "Desk": r[9],
                "RelatedInGuide": str(r[10]) if r[10] else None,
                "ReplyNotes": r[11],
                "CreatedAt": r[12].isoformat() if r[12] else None,
                "UpdatedAt": r[13].isoformat() if r[13] else None,
                "ClosedAt": r[14].isoformat() if r[14] else None,
                "PortalTitle": r[15],
                "PortalDescription": r[16],
                "PortalStatus": r[17],
                "AttachmentUrl": r[18],
                "PortalPriority": r[19],
                "RequestType": r[20],
                "ClientName": r[21],
                "PortalUsername": r[22],
            },
            "packages": packages,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.post("/item/{corr_id}/route")
def route_correspondence(
    corr_id: str,
    body: RouteRequest,
    role_code: Optional[str] = Query(None),
    employee_id: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None),
):
    """نافذة توجيه: متتالي أو متوازي — لخدمة العملاء (دور أو مركز تكلفة CC-CS)"""
    mode = (body.Mode or "").strip().lower()
    if mode not in ("sequential", "parallel"):
        raise HTTPException(400, "Mode must be sequential or parallel")
    if not body.Employees:
        raise HTTPException(400, "يجب اختيار موظف واحد على الأقل")

    conn = _conn()
    try:
        cur = conn.cursor()
        _require_cs_access(cur, role_code or "CS", employee_id, user_id)
        cur.execute(
            "SELECT CardGuide, Subject, Status, PortalRequestId FROM PM_Correspondence WHERE CardGuide = ? AND Direction = 'IN'",
            (corr_id,),
        )
        corr = cur.fetchone()
        if not corr:
            raise HTTPException(404, "الوارد غير موجود")
        if corr[2] == "closed":
            raise HTTPException(400, "المراسلة مغلقة")

        pkg_id = str(uuid.uuid4())
        title = body.Title or f"توجيه: {corr[1]}"
        cur.execute(
            """
            INSERT INTO PM_RoutingPackages
            (CardGuide, CorrespondenceGuide, Mode, Title, Notes, Status, CreatedBy, CreatedAt, UpdatedAt)
            VALUES (?, ?, ?, ?, ?, 'open', ?, GETDATE(), GETDATE())
            """,
            (pkg_id, corr_id, mode, title, body.Notes, body.CreatedBy),
        )

        created = []
        for idx, emp in enumerate(body.Employees, start=1):
            seq = emp.SequenceNo if emp.SequenceNo is not None else idx
            assign_id = str(uuid.uuid4())
            task_id = str(uuid.uuid4())
            task_title = emp.Title or f"{title} — خطوة {seq}"
            created.append((assign_id, emp, seq, task_id, task_title))

        if mode == "sequential":
            min_seq = min(c[2] for c in created)
            status_map = {
                a: ("active" if s == min_seq else "blocked")
                for a, e, s, t, tt in created
            }
        else:
            status_map = {a: "active" for a, e, s, t, tt in created}

        for assign_id, emp, seq, task_id, task_title in created:
            assign_status = status_map[assign_id]
            created_by_emp = _guid_or_none(employee_id) or _guid_or_none(body.CreatedBy)
            cur.execute(
                """
                INSERT INTO PM_Tasks
                (CardGuide, TaskTitle, TaskName, TaskType, Status, Priority, AssignedToEmployee,
                 Description, Notes, ProgressPercentage, TaskSource, SourceReference, CreatedByEmployee,
                 CreatedAt, UpdatedAt)
                VALUES (?, ?, ?, 'routing', ?, 2, ?, ?, ?, 0, N'CUSTOMER_SERVICE', ?, ?, GETDATE(), GETDATE())
                """,
                (
                    task_id,
                    task_title,
                    task_title,
                    "قيد التنفيذ" if assign_status == "active" else "معلقة",
                    emp.EmployeeGuide,
                    body.Notes,
                    f"مراسلة:{corr_id}|حزمة:{pkg_id}|تخصيص:{assign_id}",
                    assign_id,
                    created_by_emp,
                ),
            )
            cur.execute("SELECT EmployeeName FROM PM_Employees WHERE CardGuide = ?", (emp.EmployeeGuide,))
            ename = cur.fetchone()
            if ename:
                cur.execute("UPDATE PM_Tasks SET AssignedTo = ? WHERE CardGuide = ?", (ename[0], task_id))

            cur.execute(
                """
                INSERT INTO PM_RoutingAssignments
                (CardGuide, PackageGuide, EmployeeGuide, SequenceNo, TaskGuide, Title, Status,
                 CreatedAt, ActivatedAt)
                VALUES (?, ?, ?, ?, ?, ?, ?, GETDATE(), ?)
                """,
                (
                    assign_id,
                    pkg_id,
                    emp.EmployeeGuide,
                    seq,
                    task_id,
                    task_title,
                    assign_status,
                    datetime.now() if assign_status == "active" else None,
                ),
            )

        cur.execute(
            """
            UPDATE PM_Correspondence
            SET Status = 'routed', RoutedBy = ?, UpdatedAt = GETDATE()
            WHERE CardGuide = ?
            """,
            (body.CreatedBy, corr_id),
        )
        if corr[3]:
            cur.execute(
                "UPDATE client_requests SET status = 'in_progress', updated_at = GETDATE() WHERE id = ?",
                (corr[3],),
            )

        conn.commit()
        return {
            "status": "success",
            "package_id": pkg_id,
            "mode": mode,
            "assignments": len(created),
            "message": "تم التوجيه وإنشاء المهام",
        }
    except HTTPException:
        raise
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.get("/assignments/mine")
def my_assignments(employee_id: str = Query(...), include_done: bool = False):
    """مهام التوجيه الخاصة بموظف"""
    conn = _conn()
    try:
        cur = conn.cursor()
        sql = """
            SELECT a.CardGuide, a.PackageGuide, a.SequenceNo, a.TaskGuide, a.Title, a.Status,
                   a.ActivatedAt, a.CompletedAt, p.Mode, p.Title as PackageTitle,
                   c.CardGuide as CorrId, c.Subject, c.Priority
            FROM PM_RoutingAssignments a
            JOIN PM_RoutingPackages p ON p.CardGuide = a.PackageGuide
            JOIN PM_Correspondence c ON c.CardGuide = p.CorrespondenceGuide
            WHERE a.EmployeeGuide = ?
        """
        params = [employee_id]
        if not include_done:
            sql += " AND a.Status IN ('active','pending','blocked')"
        sql += " ORDER BY a.Status, a.SequenceNo, a.CreatedAt DESC"
        cur.execute(sql, params)
        items = [{
            "CardGuide": str(r[0]),
            "PackageGuide": str(r[1]),
            "SequenceNo": r[2],
            "TaskGuide": str(r[3]) if r[3] else None,
            "Title": r[4],
            "Status": r[5],
            "ActivatedAt": r[6].isoformat() if r[6] else None,
            "CompletedAt": r[7].isoformat() if r[7] else None,
            "Mode": r[8],
            "PackageTitle": r[9],
            "CorrespondenceGuide": str(r[10]),
            "Subject": r[11],
            "Priority": r[12],
        } for r in cur.fetchall()]
        return {"status": "success", "items": items, "count": len(items)}
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.post("/assignments/{assign_id}/complete")
def complete_assignment(assign_id: str):
    """إكمال خطوة توجيه — يفعّل التالية إن كانت متتالية"""
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT a.CardGuide, a.PackageGuide, a.SequenceNo, a.TaskGuide, a.Status,
                   p.Mode, p.CorrespondenceGuide, p.Status
            FROM PM_RoutingAssignments a
            JOIN PM_RoutingPackages p ON p.CardGuide = a.PackageGuide
            WHERE a.CardGuide = ?
            """,
            (assign_id,),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "التخصيص غير موجود")
        if row[4] == "completed":
            return {"status": "success", "message": "مكتمل مسبقاً"}
        if row[4] == "blocked":
            raise HTTPException(400, "المهمة محظورة حتى تكتمل الخطوة السابقة")

        cur.execute(
            """
            UPDATE PM_RoutingAssignments
            SET Status = 'completed', CompletedAt = GETDATE()
            WHERE CardGuide = ?
            """,
            (assign_id,),
        )
        if row[3]:
            cur.execute(
                """
                UPDATE PM_Tasks
                SET Status = N'مكتملة', ProgressPercentage = 100,
                    CompletedAt = GETDATE(), CompletedDate = GETDATE(), UpdatedAt = GETDATE()
                WHERE CardGuide = ?
                """,
                (row[3],),
            )

        package_id = str(row[1])
        mode = row[5]
        corr_id = str(row[6])
        activated_next = None

        if mode == "sequential":
            cur.execute(
                """
                SELECT TOP 1 CardGuide, TaskGuide
                FROM PM_RoutingAssignments
                WHERE PackageGuide = ? AND Status = 'blocked'
                ORDER BY SequenceNo ASC
                """,
                (package_id,),
            )
            nxt = cur.fetchone()
            if nxt:
                activated_next = str(nxt[0])
                cur.execute(
                    """
                    UPDATE PM_RoutingAssignments
                    SET Status = 'active', ActivatedAt = GETDATE()
                    WHERE CardGuide = ?
                    """,
                    (activated_next,),
                )
                if nxt[1]:
                    cur.execute(
                        "UPDATE PM_Tasks SET Status = N'قيد التنفيذ', UpdatedAt = GETDATE() WHERE CardGuide = ?",
                        (str(nxt[1]),),
                    )

        # Check if package fully done
        cur.execute(
            "SELECT COUNT(*) FROM PM_RoutingAssignments WHERE PackageGuide = ? AND Status <> 'completed'",
            (package_id,),
        )
        remaining = cur.fetchone()[0]
        package_done = remaining == 0
        auto_close = None
        if package_done:
            cur.execute(
                """
                UPDATE PM_RoutingPackages
                SET Status = 'completed', CompletedAt = GETDATE(), UpdatedAt = GETDATE()
                WHERE CardGuide = ?
                """,
                (package_id,),
            )
            # 2C: auto-close + صادر + notify CS desk (no manual reply required)
            cur.execute(
                "SELECT Subject FROM PM_Correspondence WHERE CardGuide = ?",
                (corr_id,),
            )
            subj_row = cur.fetchone()
            subject = subj_row[0] if subj_row else "طلب مكتمل"
            auto_close = _close_inbound_with_outbound(
                cur,
                corr_id=corr_id,
                reply_notes=f"تم إكمال جميع مهام التوجيه تلقائياً للحزمة {package_id}. الموضوع: {subject}",
                subject=f"إكمال تلقائي: {subject}",
                closed_by=None,
            )

        conn.commit()
        return {
            "status": "success",
            "message": "تم إكمال المهمة" + (" — وأُغلق الوارد تلقائياً مع إشعار خدمة العملاء" if package_done else ""),
            "activated_next": activated_next,
            "package_completed": package_done,
            "correspondence_status": "closed" if package_done else "routed",
            "auto_outbound": auto_close,
        }
    except HTTPException:
        raise
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.post("/item/{corr_id}/outbound")
def send_outbound(
    corr_id: str,
    body: OutboundRequest,
    role_code: Optional[str] = None,
    employee_id: Optional[str] = None,
    user_id: Optional[str] = None,
):
    """صادر يدوي احتياطي من خدمة العملاء (الإغلاق التلقائي هو الافتراضي عند اكتمال المهام)"""
    conn = _conn()
    try:
        cur = conn.cursor()
        _require_cs_access(cur, role_code or "CS", employee_id, user_id)
        # UI often sends ClosedBy as a display name; prefer a real user GUID when available
        closed_by = _guid_or_none(body.ClosedBy) or _guid_or_none(user_id)
        result = _close_inbound_with_outbound(
            cur,
            corr_id=corr_id,
            reply_notes=body.ReplyNotes,
            subject=body.Subject,
            closed_by=closed_by,
            notify_client_user_id=body.NotifyClientUserId,
        )
        # Override source type for manual replies
        if result.get("outbound_id"):
            cur.execute(
                "UPDATE PM_Correspondence SET SourceType = 'cs_reply' WHERE CardGuide = ?",
                (result["outbound_id"],),
            )
        conn.commit()
        return {
            "status": "success",
            "outbound_id": result.get("outbound_id"),
            "already_closed": result.get("already_closed", False),
            "message": "تم إرسال الصادر وإغلاق الوارد" if not result.get("already_closed") else "مغلق مسبقاً",
        }
    except HTTPException:
        raise
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.get("/")
def list_all(direction: Optional[str] = None, limit: int = Query(50, ge=1, le=200)):
    """سجل المراسلات الكامل"""
    conn = _conn()
    try:
        cur = conn.cursor()
        sql = """
            SELECT TOP (?) CardGuide, Direction, SourceType, PortalRequestId, Subject,
                   Priority, Status, Desk, CreatedAt, ClosedAt
            FROM PM_Correspondence
            WHERE 1=1
        """
        # pyodbc TOP (?) needs different approach on some drivers — use SET/rowcount style
        params = []
        if direction:
            sql = """
                SELECT CardGuide, Direction, SourceType, PortalRequestId, Subject,
                       Priority, Status, Desk, CreatedAt, ClosedAt
                FROM PM_Correspondence
                WHERE Direction = ?
                ORDER BY CreatedAt DESC
            """
            params = [direction.upper()]
        else:
            sql = """
                SELECT CardGuide, Direction, SourceType, PortalRequestId, Subject,
                       Priority, Status, Desk, CreatedAt, ClosedAt
                FROM PM_Correspondence
                ORDER BY CreatedAt DESC
            """
        cur.execute(sql, params)
        rows = cur.fetchall()[:limit]
        items = [{
            "CardGuide": str(r[0]),
            "Direction": r[1],
            "SourceType": r[2],
            "PortalRequestId": r[3],
            "Subject": r[4],
            "Priority": r[5],
            "Status": r[6],
            "Desk": r[7],
            "CreatedAt": r[8].isoformat() if r[8] else None,
            "ClosedAt": r[9].isoformat() if r[9] else None,
        } for r in rows]
        return {"status": "success", "items": items, "count": len(items)}
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()
