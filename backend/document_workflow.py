"""
تداول المستندات + طلبات الاطلاع/النسخ
Modular document request & circulation workflow.
Auth / document-manager role can replace the temporary selectors later.
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid

router = APIRouter(prefix="/api/pm/document-workflow", tags=["Document Workflow"])

_get_connection = None

# Temporary: document manager = users with these roles. Replace with permissions later.
DOC_MANAGER_ROLE_CODES = {
    "MANAGER", "ADMIN", "PARTNER", "DIRECTOR", "HEAD", "DOCUMENT_MANAGER",
}

REQUEST_TYPES: Dict[str, str] = {
    "view_only": "اطلاع / قراءة فقط",
    "print": "طباعة",
    "electronic_copy": "طلب نسخة إلكترونية",
    "paper_copy": "طلب نسخة ورقية",
    "original": "طلب أصل المستند",
    "redirect_dept": "اقتراح توجيه المستند لإدارة أخرى",
}

# What each request type expects as fulfillment when approved
REQUEST_TYPE_ACTIONS: Dict[str, Dict[str, str]] = {
    "view_only": {
        "requester_action": "بعد الموافقة: تحضر للاطلاع على المستند في مكان الحفظ / الأرشيف.",
        "manager_action": "عند الموافقة: رتّب موعد اطلاع أو وجّه الطالب لمكان المستند. لا تُرسل نسخة إلكترونية إلا إذا لزم.",
        "fulfillment": "اطلاع حضوري",
    },
    "print": {
        "requester_action": "بعد الموافقة: تستلم نسخة مطبوعة من مسؤول المستندات.",
        "manager_action": "عند الموافقة: اطبع المستند وسلّم النسخة للطالب، أو حدّد مكان الاستلام في الملاحظة.",
        "fulfillment": "نسخة مطبوعة",
    },
    "electronic_copy": {
        "requester_action": "بعد الموافقة: تصلك النسخة الإلكترونية (رابط أو ملف) في نتيجة الطلب.",
        "manager_action": "عند الموافقة: أرسل النسخة الإلكترونية — ضع رابط الملف/Drive في حقل الاستجابة.",
        "fulfillment": "نسخة إلكترونية (رابط)",
    },
    "paper_copy": {
        "requester_action": "بعد الموافقة: تستلم نسخة ورقية من مسؤول المستندات.",
        "manager_action": "عند الموافقة: جهّز نسخة ورقية وحدّد طريقة/مكان التسليم في الملاحظة.",
        "fulfillment": "نسخة ورقية",
    },
    "original": {
        "requester_action": "بعد الموافقة: تستلم أصل المستند مؤقتاً وفق إجراءات الأرشيف.",
        "manager_action": "عند الموافقة: سلّم الأصل مع تسجيل الخروج، واذكر الموعد/الشروط في الملاحظة.",
        "fulfillment": "أصل المستند",
    },
    "redirect_dept": {
        "requester_action": "بعد الموافقة: يُنظر في توجيه المستند للإدارة المقترحة.",
        "manager_action": "عند الموافقة: أكّد التوجيه للإدارة المقترحة أو ارفض مع سبب واضح.",
        "fulfillment": "توجيه إداري",
    },
}


def init_document_workflow(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn


def _conn():
    if not _get_connection:
        raise HTTPException(500, "DB not initialized")
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    return conn


def ensure_document_workflow_tables(conn) -> None:
    """Idempotent create for workflow tables (safe on startup)."""
    cur = conn.cursor()
    stmts = [
        """
        IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_UserNotifications')
        CREATE TABLE PM_UserNotifications (
            CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
            UserGuide UNIQUEIDENTIFIER NULL,
            EmployeeGuide UNIQUEIDENTIFIER NULL,
            NotificationType NVARCHAR(50) DEFAULT 'info',
            Title NVARCHAR(300) NOT NULL,
            Body NVARCHAR(MAX) NULL,
            RelatedRequestGuide UNIQUEIDENTIFIER NULL,
            RelatedDocumentGuide UNIQUEIDENTIFIER NULL,
            RelatedCirculationGuide UNIQUEIDENTIFIER NULL,
            IsRead BIT DEFAULT 0,
            CreatedAt DATETIME DEFAULT GETDATE(),
            ReadAt DATETIME NULL
        )
        """,
        """
        IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_DocumentRequests')
        CREATE TABLE PM_DocumentRequests (
            CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
            DocumentGuide UNIQUEIDENTIFIER NOT NULL,
            RequesterUserGuide UNIQUEIDENTIFIER NULL,
            RequesterEmployeeGuide UNIQUEIDENTIFIER NULL,
            RequestType NVARCHAR(50) NOT NULL,
            Reason NVARCHAR(MAX) NOT NULL,
            SuggestedDepartment NVARCHAR(200) NULL,
            Status NVARCHAR(50) DEFAULT 'pending',
            ManagerNote NVARCHAR(MAX) NULL,
            ReviewedByUserGuide UNIQUEIDENTIFIER NULL,
            ReviewedAt DATETIME NULL,
            CirculationGuide UNIQUEIDENTIFIER NULL,
            CreatedAt DATETIME DEFAULT GETDATE(),
            UpdatedAt DATETIME DEFAULT GETDATE()
        )
        """,
        """
        IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_DocumentCirculation')
        CREATE TABLE PM_DocumentCirculation (
            CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
            Direction NVARCHAR(10) NOT NULL,
            DocumentGuide UNIQUEIDENTIFIER NULL,
            Subject NVARCHAR(300) NULL,
            Body NVARCHAR(MAX) NULL,
            FromParty NVARCHAR(200) NULL,
            ToParty NVARCHAR(200) NULL,
            SourceType NVARCHAR(50) NULL,
            RelatedRequestGuide UNIQUEIDENTIFIER NULL,
            Status NVARCHAR(50) DEFAULT 'open',
            Notes NVARCHAR(MAX) NULL,
            CreatedByUserGuide UNIQUEIDENTIFIER NULL,
            CreatedByName NVARCHAR(200) NULL,
            CreatedAt DATETIME DEFAULT GETDATE(),
            ClosedAt DATETIME NULL
        )
        """,
    ]
    for sql in stmts:
        try:
            cur.execute(sql)
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass

    # Response payload for fulfilled requests (e.g. electronic copy link)
    try:
        cur.execute(
            """
            IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_DocumentRequests')
            AND COL_LENGTH('PM_DocumentRequests', 'ResponseLink') IS NULL
            ALTER TABLE PM_DocumentRequests ADD ResponseLink NVARCHAR(1000) NULL
            """
        )
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass


def _request_type_meta(code: str) -> Dict[str, str]:
    meta = REQUEST_TYPE_ACTIONS.get(code) or {}
    return {
        "code": code,
        "label": REQUEST_TYPES.get(code, code),
        "requester_action": meta.get("requester_action", ""),
        "manager_action": meta.get("manager_action", ""),
        "fulfillment": meta.get("fulfillment", ""),
    }


def _iso(v):
    if v is None:
        return None
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return str(v)


def _request_type_label(code: str) -> str:
    return REQUEST_TYPES.get(code, code or "—")


def _notify_user(
    cur,
    *,
    title: str,
    body: str,
    notification_type: str = "info",
    user_guide: Optional[str] = None,
    employee_guide: Optional[str] = None,
    related_request: Optional[str] = None,
    related_document: Optional[str] = None,
    related_circulation: Optional[str] = None,
) -> str:
    nid = str(uuid.uuid4())
    cur.execute(
        """
        INSERT INTO PM_UserNotifications
        (CardGuide, UserGuide, EmployeeGuide, NotificationType, Title, Body,
         RelatedRequestGuide, RelatedDocumentGuide, RelatedCirculationGuide, IsRead, CreatedAt)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, GETDATE())
        """,
        (
            nid,
            user_guide,
            employee_guide,
            notification_type,
            title,
            body,
            related_request,
            related_document,
            related_circulation,
        ),
    )
    return nid


def _get_user(cur, user_id: str):
    cur.execute(
        """
        SELECT u.CardGuide, u.UserName, u.FullName, u.EmployeeGuide, r.RoleCode, r.RoleName
        FROM PM_Users u
        LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
        WHERE u.CardGuide = ?
        """,
        (user_id,),
    )
    row = cur.fetchone()
    if not row:
        return None
    return {
        "CardGuide": str(row[0]),
        "UserName": row[1],
        "FullName": row[2],
        "EmployeeGuide": str(row[3]) if row[3] else None,
        "RoleCode": (row[4] or "").upper(),
        "RoleName": row[5] or "",
    }


def _is_doc_manager(user: dict) -> bool:
    return bool(user and user.get("RoleCode") in DOC_MANAGER_ROLE_CODES)


def _row_request(r, include_labels=True) -> dict:
    d = {
        "CardGuide": str(r[0]),
        "DocumentGuide": str(r[1]) if r[1] else None,
        "RequesterUserGuide": str(r[2]) if r[2] else None,
        "RequesterEmployeeGuide": str(r[3]) if r[3] else None,
        "RequestType": r[4],
        "Reason": r[5],
        "SuggestedDepartment": r[6],
        "Status": r[7],
        "ManagerNote": r[8],
        "ReviewedByUserGuide": str(r[9]) if r[9] else None,
        "ReviewedAt": _iso(r[10]),
        "CirculationGuide": str(r[11]) if r[11] else None,
        "CreatedAt": _iso(r[12]),
        "UpdatedAt": _iso(r[13]),
        "ResponseLink": r[14] if len(r) > 14 else None,
        "DocumentName": r[15] if len(r) > 15 else None,
        "DocumentType": r[16] if len(r) > 16 else None,
        "DriveWebLink": r[17] if len(r) > 17 else None,
        "RequesterName": r[18] if len(r) > 18 else None,
        "RequesterUserName": r[19] if len(r) > 19 else None,
        "ReviewerName": r[20] if len(r) > 20 else None,
    }
    if include_labels:
        d["RequestTypeLabel"] = _request_type_label(d["RequestType"])
        d["RequestTypeMeta"] = _request_type_meta(d["RequestType"] or "")
    return d


_REQ_SELECT = """
    SELECT r.CardGuide, r.DocumentGuide, r.RequesterUserGuide, r.RequesterEmployeeGuide,
           r.RequestType, r.Reason, r.SuggestedDepartment, r.Status, r.ManagerNote,
           r.ReviewedByUserGuide, r.ReviewedAt, r.CirculationGuide, r.CreatedAt, r.UpdatedAt,
           r.ResponseLink,
           d.DocumentName, d.DocumentType, d.DriveWebLink,
           ISNULL(ru.FullName, ru.UserName) AS RequesterName, ru.UserName,
           ISNULL(rv.FullName, rv.UserName) AS ReviewerName
    FROM PM_DocumentRequests r
    LEFT JOIN PM_Documents d ON d.CardGuide = r.DocumentGuide
    LEFT JOIN PM_Users ru ON ru.CardGuide = r.RequesterUserGuide
    LEFT JOIN PM_Users rv ON rv.CardGuide = r.ReviewedByUserGuide
"""


class DocumentRequestCreate(BaseModel):
    DocumentGuide: str
    RequestType: str
    Reason: str
    SuggestedDepartment: Optional[str] = None
    RequesterUserGuide: Optional[str] = None
    RequesterEmployeeGuide: Optional[str] = None


class DocumentRequestDecision(BaseModel):
    Decision: str = Field(..., description="approved | rejected")
    ManagerNote: Optional[str] = None
    ReviewedByUserGuide: Optional[str] = None
    ResponseLink: Optional[str] = None  # e.g. electronic copy URL


class CirculationCreate(BaseModel):
    Direction: str  # IN | OUT
    DocumentGuide: Optional[str] = None
    Subject: Optional[str] = None
    Body: Optional[str] = None
    FromParty: Optional[str] = None
    ToParty: Optional[str] = None
    SourceType: Optional[str] = "manual"
    Notes: Optional[str] = None
    CreatedByUserGuide: Optional[str] = None
    CreatedByName: Optional[str] = None


# ─── Meta ────────────────────────────────────────────────────────────────────

@router.get("/request-types")
def list_request_types():
    return {
        "items": [_request_type_meta(k) for k in REQUEST_TYPES.keys()],
        "manager_roles": sorted(DOC_MANAGER_ROLE_CODES),
    }


@router.get("/access-check")
def access_check(user_id: Optional[str] = None):
    conn = _conn()
    try:
        cur = conn.cursor()
        user = _get_user(cur, user_id) if user_id else None
        return {
            "user": user,
            "is_document_manager": _is_doc_manager(user),
            "manager_roles": sorted(DOC_MANAGER_ROLE_CODES),
        }
    finally:
        conn.close()


# ─── Document Requests ───────────────────────────────────────────────────────

@router.post("/requests")
def create_document_request(body: DocumentRequestCreate):
    req_type = (body.RequestType or "").strip()
    if req_type not in REQUEST_TYPES:
        raise HTTPException(400, "نوع الطلب غير معروف")
    reason = (body.Reason or "").strip()
    if not reason:
        raise HTTPException(400, "سبب الطلب مطلوب")
    if req_type == "redirect_dept" and not (body.SuggestedDepartment or "").strip():
        raise HTTPException(400, "الإدارة المقترحة مطلوبة لهذا النوع")
    if not body.RequesterUserGuide and not body.RequesterEmployeeGuide:
        raise HTTPException(400, "الموظف / المستخدم الطالب مطلوب")

    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT DocumentName FROM PM_Documents WHERE CardGuide = ?", (body.DocumentGuide,))
        doc = cur.fetchone()
        if not doc:
            raise HTTPException(404, "المستند غير موجود")

        rid = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO PM_DocumentRequests
            (CardGuide, DocumentGuide, RequesterUserGuide, RequesterEmployeeGuide,
             RequestType, Reason, SuggestedDepartment, Status, CreatedAt, UpdatedAt)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', GETDATE(), GETDATE())
            """,
            (
                rid,
                body.DocumentGuide,
                body.RequesterUserGuide,
                body.RequesterEmployeeGuide,
                req_type,
                reason,
                (body.SuggestedDepartment or "").strip() or None,
            ),
        )

        requester_name = None
        if body.RequesterUserGuide:
            urow = _get_user(cur, body.RequesterUserGuide)
            if urow:
                requester_name = urow.get("FullName") or urow.get("UserName")
        if not requester_name and body.RequesterEmployeeGuide:
            cur.execute("SELECT EmployeeName FROM PM_Employees WHERE CardGuide = ?", (body.RequesterEmployeeGuide,))
            er = cur.fetchone()
            if er:
                requester_name = er[0]
        requester_name = requester_name or "موظف"

        # Notify document managers (reusable notification channel)
        cur.execute(
            """
            SELECT u.CardGuide FROM PM_Users u
            LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
            WHERE u.IsActive = 1 AND UPPER(ISNULL(r.RoleCode,'')) IN ({})
            """.format(",".join("?" * len(DOC_MANAGER_ROLE_CODES))),
            tuple(DOC_MANAGER_ROLE_CODES),
        )
        managers = cur.fetchall()
        doc_name = doc[0] or "مستند"
        title = f"طلب مستند جديد: {doc_name}"
        body_txt = (
            f"نوع الطلب: {_request_type_label(req_type)}\n"
            f"السبب: {reason}"
        )
        if body.SuggestedDepartment:
            body_txt += f"\nالإدارة المقترحة: {body.SuggestedDepartment}"
        for m in managers:
            _notify_user(
                cur,
                title=title,
                body=body_txt,
                notification_type="document_request",
                user_guide=str(m[0]),
                related_request=rid,
                related_document=body.DocumentGuide,
            )

        # Circulation IN: request entered document desk
        circ_id = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO PM_DocumentCirculation
            (CardGuide, Direction, DocumentGuide, Subject, Body, FromParty, ToParty,
             SourceType, RelatedRequestGuide, Status, CreatedByUserGuide, CreatedByName, CreatedAt)
            VALUES (?, 'IN', ?, ?, ?, ?, N'إدارة المستندات', 'document_request', ?, 'open', ?, ?, GETDATE())
            """,
            (
                circ_id,
                body.DocumentGuide,
                f"طلب: {doc_name}",
                body_txt,
                requester_name,
                rid,
                body.RequesterUserGuide,
                requester_name,
            ),
        )
        cur.execute(
            "UPDATE PM_DocumentRequests SET CirculationGuide = ?, UpdatedAt = GETDATE() WHERE CardGuide = ?",
            (circ_id, rid),
        )
        conn.commit()
        return {
            "CardGuide": rid,
            "CirculationGuide": circ_id,
            "Status": "pending",
            "message": "تم إرسال الطلب إلى إدارة المستندات",
            "notified_managers": len(managers),
        }
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.get("/requests")
def list_document_requests(
    status: Optional[str] = None,
    requester_user_id: Optional[str] = None,
    for_manager: bool = False,
    manager_user_id: Optional[str] = None,
    limit: int = Query(100, ge=1, le=300),
):
    conn = _conn()
    try:
        cur = conn.cursor()
        if for_manager:
            if not manager_user_id:
                raise HTTPException(400, "manager_user_id مطلوب")
            user = _get_user(cur, manager_user_id)
            if not _is_doc_manager(user):
                raise HTTPException(403, "غير مصرح: يلزم دور مدير المستندات")

        sql = f"""
            SELECT TOP ({int(limit)})
                   r.CardGuide, r.DocumentGuide, r.RequesterUserGuide, r.RequesterEmployeeGuide,
                   r.RequestType, r.Reason, r.SuggestedDepartment, r.Status, r.ManagerNote,
                   r.ReviewedByUserGuide, r.ReviewedAt, r.CirculationGuide, r.CreatedAt, r.UpdatedAt,
                   d.DocumentName, d.DocumentType, d.DriveWebLink,
                   ISNULL(ru.FullName, ru.UserName) AS RequesterName, ru.UserName,
                   ISNULL(rv.FullName, rv.UserName) AS ReviewerName
            FROM PM_DocumentRequests r
            LEFT JOIN PM_Documents d ON d.CardGuide = r.DocumentGuide
            LEFT JOIN PM_Users ru ON ru.CardGuide = r.RequesterUserGuide
            LEFT JOIN PM_Users rv ON rv.CardGuide = r.ReviewedByUserGuide
            WHERE 1=1
        """
        params: List[Any] = []
        if status:
            sql += " AND r.Status = ?"
            params.append(status)
        if requester_user_id:
            sql += " AND r.RequesterUserGuide = ?"
            params.append(requester_user_id)
        sql += " ORDER BY r.CreatedAt DESC"
        cur.execute(sql, params)
        rows = cur.fetchall()
        return {"items": [_row_request(r) for r in rows], "count": len(rows)}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.get("/requests/{request_id}")
def get_document_request(request_id: str):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(_REQ_SELECT + " WHERE r.CardGuide = ?", (request_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "الطلب غير موجود")
        return {"request": _row_request(row)}
    finally:
        conn.close()


@router.post("/requests/{request_id}/decide")
def decide_document_request(request_id: str, body: DocumentRequestDecision):
    decision = (body.Decision or "").strip().lower()
    if decision not in ("approved", "rejected"):
        raise HTTPException(400, "القرار يجب أن يكون approved أو rejected")
    if not body.ReviewedByUserGuide:
        raise HTTPException(400, "المراجع مطلوب")

    conn = _conn()
    try:
        cur = conn.cursor()
        reviewer = _get_user(cur, body.ReviewedByUserGuide)
        if not _is_doc_manager(reviewer):
            raise HTTPException(403, "غير مصرح: يلزم دور مدير المستندات")

        cur.execute(_REQ_SELECT + " WHERE r.CardGuide = ?", (request_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "الطلب غير موجود")
        req = _row_request(row)
        if req["Status"] != "pending":
            raise HTTPException(400, f"الطلب بحالة {req['Status']} ولا يمكن مراجعته")

        new_status = "approved" if decision == "approved" else "rejected"
        note = (body.ManagerNote or "").strip() or None
        response_link = (body.ResponseLink or "").strip() or None
        if new_status == "approved" and req.get("RequestType") == "electronic_copy":
            # Prefer explicit response; fall back to document Drive link
            if not response_link:
                response_link = (req.get("DriveWebLink") or "").strip() or None
            if not response_link:
                raise HTTPException(
                    400,
                    "لنسخة إلكترونية: أدخل رابط النسخة في حقل الاستجابة (أو أضف رابط Drive للمستند أولاً)",
                )

        cur.execute(
            """
            UPDATE PM_DocumentRequests
            SET Status = ?, ManagerNote = ?, ReviewedByUserGuide = ?, ReviewedAt = GETDATE(),
                UpdatedAt = GETDATE(), ResponseLink = ?
            WHERE CardGuide = ?
            """,
            (new_status, note, body.ReviewedByUserGuide, response_link if new_status == "approved" else None, request_id),
        )

        decision_ar = "موافقة" if new_status == "approved" else "رفض"
        doc_name = req["DocumentName"] or "مستند"
        meta = _request_type_meta(req.get("RequestType") or "")
        notif_title = f"نتيجة طلب مستند: {doc_name}"
        notif_body = (
            f"المستند: {doc_name}\n"
            f"نوع الطلب: {req['RequestTypeLabel']}\n"
            f"القرار: {decision_ar}\n"
            f"التنفيذ المتوقع: {meta.get('fulfillment') or '—'}"
        )
        if note:
            notif_body += f"\nملاحظة المدير: {note}"
        if response_link and new_status == "approved":
            notif_body += f"\nرابط الاستجابة: {response_link}"

        _notify_user(
            cur,
            title=notif_title,
            body=notif_body,
            notification_type="document_decision",
            user_guide=req["RequesterUserGuide"],
            employee_guide=req["RequesterEmployeeGuide"],
            related_request=request_id,
            related_document=req["DocumentGuide"],
        )

        # Circulation OUT: decision returned to requester
        out_id = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO PM_DocumentCirculation
            (CardGuide, Direction, DocumentGuide, Subject, Body, FromParty, ToParty,
             SourceType, RelatedRequestGuide, Status, CreatedByUserGuide, CreatedByName, CreatedAt, ClosedAt)
            VALUES (?, 'OUT', ?, ?, ?, N'إدارة المستندات', ?, 'document_decision', ?, 'closed', ?, ?, GETDATE(), GETDATE())
            """,
            (
                out_id,
                req["DocumentGuide"],
                f"{decision_ar}: {doc_name}",
                notif_body,
                req["RequesterName"] or req["RequesterUserName"] or "طالب المستند",
                request_id,
                body.ReviewedByUserGuide,
                reviewer.get("FullName") or reviewer.get("UserName"),
            ),
        )

        # Close related IN circulation if any
        if req.get("CirculationGuide"):
            cur.execute(
                """
                UPDATE PM_DocumentCirculation
                SET Status = 'closed', ClosedAt = GETDATE(), Notes = ?
                WHERE CardGuide = ?
                """,
                (f"أُغلق بقرار: {decision_ar}", req["CirculationGuide"]),
            )

        conn.commit()
        return {
            "CardGuide": request_id,
            "Status": new_status,
            "OutboundCirculationGuide": out_id,
            "message": f"تم تسجيل القرار ({decision_ar}) وإشعار الطالب",
        }
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


# ─── User notifications (reusable) ───────────────────────────────────────────

@router.get("/notifications")
def list_user_notifications(
    user_id: Optional[str] = None,
    employee_id: Optional[str] = None,
    unread_only: bool = False,
    limit: int = Query(50, ge=1, le=200),
):
    if not user_id and not employee_id:
        raise HTTPException(400, "user_id أو employee_id مطلوب")
    conn = _conn()
    try:
        cur = conn.cursor()
        sql = """
            SELECT TOP ({limit}) CardGuide, UserGuide, EmployeeGuide, NotificationType, Title, Body,
                   RelatedRequestGuide, RelatedDocumentGuide, RelatedCirculationGuide,
                   IsRead, CreatedAt, ReadAt
            FROM PM_UserNotifications WHERE 1=1
        """.format(limit=int(limit))
        params: List[Any] = []
        if user_id:
            sql += " AND UserGuide = ?"
            params.append(user_id)
        if employee_id:
            sql += " AND EmployeeGuide = ?"
            params.append(employee_id)
        if unread_only:
            sql += " AND IsRead = 0"
        sql += " ORDER BY CreatedAt DESC"
        cur.execute(sql, params)
        rows = cur.fetchall()
        return {
            "items": [
                {
                    "CardGuide": str(r[0]),
                    "UserGuide": str(r[1]) if r[1] else None,
                    "EmployeeGuide": str(r[2]) if r[2] else None,
                    "NotificationType": r[3],
                    "Title": r[4],
                    "Body": r[5],
                    "RelatedRequestGuide": str(r[6]) if r[6] else None,
                    "RelatedDocumentGuide": str(r[7]) if r[7] else None,
                    "RelatedCirculationGuide": str(r[8]) if r[8] else None,
                    "IsRead": bool(r[9]),
                    "CreatedAt": _iso(r[10]),
                    "ReadAt": _iso(r[11]),
                }
                for r in rows
            ]
        }
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: str):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE PM_UserNotifications SET IsRead = 1, ReadAt = GETDATE() WHERE CardGuide = ?",
            (notif_id,),
        )
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


# ─── Document Circulation (وارد / صادر) ──────────────────────────────────────

@router.get("/circulation")
def list_circulation(
    direction: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(100, ge=1, le=300),
):
    conn = _conn()
    try:
        cur = conn.cursor()
        sql = f"""
            SELECT TOP ({int(limit)})
                   c.CardGuide, c.Direction, c.DocumentGuide, c.Subject, c.Body,
                   c.FromParty, c.ToParty, c.SourceType, c.RelatedRequestGuide,
                   c.Status, c.Notes, c.CreatedByUserGuide, c.CreatedByName,
                   c.CreatedAt, c.ClosedAt, d.DocumentName, d.DocumentType
            FROM PM_DocumentCirculation c
            LEFT JOIN PM_Documents d ON d.CardGuide = c.DocumentGuide
            WHERE 1=1
        """
        params: List[Any] = []
        if direction:
            sql += " AND c.Direction = ?"
            params.append(direction.upper())
        if status:
            sql += " AND c.Status = ?"
            params.append(status)
        sql += " ORDER BY c.CreatedAt DESC"
        cur.execute(sql, params)
        rows = cur.fetchall()
        return {
            "items": [
                {
                    "CardGuide": str(r[0]),
                    "Direction": r[1],
                    "DocumentGuide": str(r[2]) if r[2] else None,
                    "Subject": r[3],
                    "Body": r[4],
                    "FromParty": r[5],
                    "ToParty": r[6],
                    "SourceType": r[7],
                    "RelatedRequestGuide": str(r[8]) if r[8] else None,
                    "Status": r[9],
                    "Notes": r[10],
                    "CreatedByUserGuide": str(r[11]) if r[11] else None,
                    "CreatedByName": r[12],
                    "CreatedAt": _iso(r[13]),
                    "ClosedAt": _iso(r[14]),
                    "DocumentName": r[15],
                    "DocumentType": r[16],
                }
                for r in rows
            ]
        }
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.post("/circulation")
def create_circulation(body: CirculationCreate):
    direction = (body.Direction or "").upper()
    if direction not in ("IN", "OUT"):
        raise HTTPException(400, "Direction يجب أن يكون IN أو OUT")
    conn = _conn()
    try:
        cur = conn.cursor()
        cid = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO PM_DocumentCirculation
            (CardGuide, Direction, DocumentGuide, Subject, Body, FromParty, ToParty,
             SourceType, Status, Notes, CreatedByUserGuide, CreatedByName, CreatedAt)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, ?, ?, GETDATE())
            """,
            (
                cid,
                direction,
                body.DocumentGuide,
                body.Subject,
                body.Body,
                body.FromParty,
                body.ToParty,
                body.SourceType or "manual",
                body.Notes,
                body.CreatedByUserGuide,
                body.CreatedByName,
            ),
        )
        conn.commit()
        return {"CardGuide": cid, "Direction": direction, "Status": "open"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.get("/circulation/{circ_id}")
def get_circulation(circ_id: str):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.CardGuide, c.Direction, c.DocumentGuide, c.Subject, c.Body,
                   c.FromParty, c.ToParty, c.SourceType, c.RelatedRequestGuide,
                   c.Status, c.Notes, c.CreatedByUserGuide, c.CreatedByName,
                   c.CreatedAt, c.ClosedAt, d.DocumentName, d.DocumentType, d.DriveWebLink
            FROM PM_DocumentCirculation c
            LEFT JOIN PM_Documents d ON d.CardGuide = c.DocumentGuide
            WHERE c.CardGuide = ?
            """,
            (circ_id,),
        )
        r = cur.fetchone()
        if not r:
            raise HTTPException(404, "السجل غير موجود")
        return {
            "item": {
                "CardGuide": str(r[0]),
                "Direction": r[1],
                "DocumentGuide": str(r[2]) if r[2] else None,
                "Subject": r[3],
                "Body": r[4],
                "FromParty": r[5],
                "ToParty": r[6],
                "SourceType": r[7],
                "RelatedRequestGuide": str(r[8]) if r[8] else None,
                "Status": r[9],
                "Notes": r[10],
                "CreatedByUserGuide": str(r[11]) if r[11] else None,
                "CreatedByName": r[12],
                "CreatedAt": _iso(r[13]),
                "ClosedAt": _iso(r[14]),
                "DocumentName": r[15],
                "DocumentType": r[16],
                "DriveWebLink": r[17],
            }
        }
    finally:
        conn.close()
