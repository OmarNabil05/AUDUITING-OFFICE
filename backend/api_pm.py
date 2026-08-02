"""
APIs Practice Management — العملاء، المهام، المأموريات، المستندات، GPS، المستخدمون والصلاحيات
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Request, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import uuid
import hashlib
from pathlib import Path

from auth import normalize_role_code

router = APIRouter(prefix="/api/pm", tags=["Practice Management"])

# سيُحقن من api_server
_get_connection = None

def init_db(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn

def parse_sql_datetime(value: Optional[str], field_name: str = "date"):
    """Parse ISO/HTML date strings into datetime for typed ODBC binding."""
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value
    s = str(value).strip()
    try:
        if "T" in s:
            return datetime.fromisoformat(s.replace("Z", ""))
        if " " in s:
            return datetime.fromisoformat(s)
        return datetime.strptime(s[:10], "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid {field_name} format: {value}")


def _sql_error_en(exc: Exception) -> str:
    """Map ODBC/SQL Server errors to short English messages."""
    raw = str(exc)
    low = raw.lower()
    if "8115" in raw or "desbordamiento" in low or "arithmetic overflow" in low or "overflow" in low:
        return "Numeric overflow: a value is too large for its database field (often Amount). Use a smaller number with up to 2 decimals."
    if "2627" in raw or "unique" in low or "duplicate" in low:
        return "A record with this value already exists."
    if "547" in raw or "conflicted with the foreign key" in low or "reference constraint" in low:
        return "Invalid reference: related client, employee, or contract was not found."
    if "515" in raw or "cannot insert the value null" in low:
        return "A required field is missing."
    if "241" in raw or "converting date" in low or "conversion failed" in low and "date" in low:
        return "Invalid date format."
    if "208" in raw or "invalid object name" in low:
        return "Database table is missing. Restart the server to run migrations."
    if "207" in raw or "nombre de columna" in low or "invalid column name" in low:
        return "Database schema is outdated. Restart the server and try again."
    # Strip noisy ODBC wrapper; keep a short English fallback
    if "sql server" in low or "odbc" in low or "sqlExecDirect" in low.lower():
        return "Database error while saving. Please check your input and try again."
    return raw


def _to_money(value, field_name: str = "Amount") -> Optional[Decimal]:
    """Bind money safely into DECIMAL(18,2)."""
    if value is None or value == "":
        return None
    try:
        d = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        raise HTTPException(status_code=400, detail=f"Invalid {field_name}")
    # DECIMAL(18,2) allows at most 16 digits before the decimal point
    if d.copy_abs() >= Decimal("10000000000000000"):
        raise HTTPException(status_code=400, detail=f"{field_name} is too large (max 16 digits before decimals)")
    return d


def _to_progress(value) -> Decimal:
    """Clamp progress into DECIMAL(5,2) range (0–100)."""
    try:
        d = Decimal(str(value if value is not None else 0))
    except (InvalidOperation, ValueError):
        d = Decimal("0")
    if d < 0:
        d = Decimal("0")
    if d > Decimal("100"):
        d = Decimal("100")
    return d.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
# === Models ===
class ClientCreate(BaseModel):
    ClientName: str
    CardNumber: Optional[str] = None
    TaxCode: Optional[str] = None
    Phone: Optional[str] = None
    Mobile: Optional[str] = None
    Email: Optional[str] = None
    Address: Optional[str] = None
    RiskScore: int = 0
    SLA_Days: int = 7
    # بيانات دخول بورتال العميل (اختيارية) — تُنشئ حساب دخول مرتبط بالعميل
    PortalUsername: Optional[str] = None
    PortalPassword: Optional[str] = None

class TaskCreate(BaseModel):
    ClientGuide: Optional[str] = None
    TaskTitle: str
    TaskType: Optional[str] = None
    Status: str = "مفتوحة"
    Priority: int = 0
    AssignedTo: Optional[str] = None
    DueDate: Optional[str] = None
    Notes: Optional[str] = None

class MissionCreate(BaseModel):
    ClientGuide: str
    MissionNumber: Optional[str] = None
    Authority: Optional[str] = None
    MissionDate: Optional[str] = None
    AssignedTo: Optional[str] = None
    Status: str = "قيد التنفيذ"

class CostCenterCreate(BaseModel):
    CostCenterCode: str
    CostCenterName: str
    CostCenterNameEn: Optional[str] = None
    ParentGuide: Optional[str] = None
    SortOrder: int = 0

# === مراكز التكلفة (PM_CostCenters) ===
@router.get("/cost-centers")
def get_cost_centers():
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("SELECT CardGuide, CostCenterCode, CostCenterName, ParentGuide, SortOrder, IsActive FROM PM_CostCenters WHERE IsActive=1 ORDER BY SortOrder, CostCenterCode")
        rows = cur.fetchall()
        return {"cost_centers": [{"CardGuide": str(r[0]), "CostCenterCode": r[1], "CostCenterName": r[2], "ParentGuide": str(r[3]) if r[3] else None, "SortOrder": r[4], "IsActive": r[5]} for r in rows]}
    except Exception as e:
        return {"cost_centers": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/cost-centers")
def create_cost_center(c: CostCenterCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_CostCenters (CardGuide, CostCenterCode, CostCenterName, CostCenterNameEn, ParentGuide, SortOrder)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (g, c.CostCenterCode, c.CostCenterName, c.CostCenterNameEn, c.ParentGuide if c.ParentGuide else None, c.SortOrder))
        conn.commit()
        return {"CardGuide": g, "CostCenterCode": c.CostCenterCode}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === Clients ===
def _client_row_dict(r):
    """Map client SELECT row (with optional portal join) to API dict. Never returns password."""
    return {
        "CardGuide": str(r[0]),
        "ClientName": r[1],
        "CardNumber": r[2],
        "TaxCode": r[3],
        "Phone": r[4],
        "Mobile": r[5],
        "Email": r[6],
        "Address": r[7],
        "RiskScore": r[8],
        "SLA_Days": r[9],
        "CreatedAt": r[10].isoformat() if r[10] else None,
        "PortalUsername": r[11],
        "HasPortalPassword": bool(r[12]),
        "PortalClientId": int(r[13]) if r[13] is not None else None,
        "PortalUserId": int(r[14]) if r[14] is not None else None,
    }

_CLIENTS_SELECT = """
    SELECT c.CardGuide, c.ClientName, c.CardNumber, c.TaxCode, c.Phone, c.Mobile,
           c.Email, c.Address, c.RiskScore, c.SLA_Days, c.CreatedAt,
           cu.username, CASE WHEN cu.password_hash IS NOT NULL AND cu.password_hash <> '' THEN 1 ELSE 0 END,
           cu.client_id, cu.id
    FROM PM_Clients c
    LEFT JOIN client_users cu ON cu.pm_client_guide = CONVERT(NVARCHAR(50), c.CardGuide)
"""

@router.get("/clients")
def get_clients(search: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال بقاعدة البيانات")
    try:
        cur = conn.cursor()
        if search:
            cur.execute(_CLIENTS_SELECT + """
                WHERE c.ClientName LIKE ? OR c.CardNumber LIKE ? OR c.TaxCode LIKE ? OR cu.username LIKE ?
                ORDER BY c.ClientName
            """, (f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"))
        else:
            cur.execute(_CLIENTS_SELECT + " ORDER BY c.ClientName")
        rows = cur.fetchall()
        return {"clients": [_client_row_dict(r) for r in rows]}
    except Exception as e:
        return {"clients": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/clients")
def create_client(c: ClientCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()

        # التحقق من بيانات دخول البورتال قبل إنشاء العميل (لتفادي إنشاء عميل بدون حساب)
        portal_username = (c.PortalUsername or "").strip()
        portal_password = c.PortalPassword or ""
        wants_portal = bool(portal_username or portal_password)
        if wants_portal:
            if not portal_username or not portal_password:
                raise HTTPException(400, "اسم المستخدم وكلمة المرور مطلوبان لإنشاء دخول البورتال")
            if len(portal_password) < 6:
                raise HTTPException(400, "كلمة المرور يجب أن تكون 6 أحرف على الأقل")
            # كل الاستعلامات معلمة (?) لحماية كاملة من حقن SQL
            cur.execute("SELECT COUNT(*) FROM client_users WHERE username = ?", (portal_username,))
            if cur.fetchone()[0] > 0:
                raise HTTPException(400, "اسم المستخدم مستخدم بالفعل، اختر اسماً آخر")

        g = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_Clients (CardGuide, ClientName, CardNumber, TaxCode, Phone, Mobile, Email, Address, RiskScore, SLA_Days)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (g, c.ClientName, c.CardNumber, c.TaxCode, c.Phone, c.Mobile, c.Email, c.Address, c.RiskScore, c.SLA_Days))

        portal = None
        if wants_portal:
            # إنشاء حساب دخول للبورتال مرتبط بالعميل عبر CardGuide
            pwd_hash = _hash_password(portal_password)
            cur.execute("""
                INSERT INTO client_users
                (client_id, username, email, password_hash, full_name, phone, role, is_active, pm_client_guide, created_at, updated_at)
                VALUES (0, ?, ?, ?, ?, ?, 'client', 1, ?, GETDATE(), GETDATE())
            """, (portal_username, c.Email, pwd_hash, c.ClientName, c.Mobile or c.Phone, g))
            cur.execute("SELECT @@IDENTITY")
            uid = int(cur.fetchone()[0])
            # ربط client_id برقم المستخدم نفسه ليكون مفتاح البورتال ثابتاً لكل عميل
            cur.execute("UPDATE client_users SET client_id = ? WHERE id = ?", (uid, uid))
            portal = {"client_user_id": uid, "client_id": uid, "username": portal_username}

        conn.commit()
        result = {"CardGuide": g, "ClientName": c.ClientName}
        if portal:
            result["portal"] = portal
        return result
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


class ClientUpdate(BaseModel):
    ClientName: Optional[str] = None
    CardNumber: Optional[str] = None
    TaxCode: Optional[str] = None
    Phone: Optional[str] = None
    Mobile: Optional[str] = None
    Email: Optional[str] = None
    Address: Optional[str] = None
    RiskScore: Optional[int] = None
    SLA_Days: Optional[int] = None
    PortalUsername: Optional[str] = None
    PortalPassword: Optional[str] = None  # فقط عند التغيير — فارغ = اترك كما هي


@router.patch("/clients/{card_guide}")
def update_client(card_guide: str, c: ClientUpdate):
    """تعديل بيانات العميل وبيانات دخول البورتال (كلمة المرور تُحدَّث فقط إذا أُرسلت)."""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("SELECT CardGuide, ClientName, Email, Phone, Mobile FROM PM_Clients WHERE CardGuide = ?", (card_guide,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "العميل غير موجود")

        name = c.ClientName if c.ClientName is not None else row[1]
        email = c.Email if c.Email is not None else row[2]
        phone = c.Phone if c.Phone is not None else row[3]
        mobile = c.Mobile if c.Mobile is not None else row[4]

        cur.execute("""
            UPDATE PM_Clients SET
                ClientName = COALESCE(?, ClientName),
                CardNumber = COALESCE(?, CardNumber),
                TaxCode = COALESCE(?, TaxCode),
                Phone = COALESCE(?, Phone),
                Mobile = COALESCE(?, Mobile),
                Email = COALESCE(?, Email),
                Address = COALESCE(?, Address),
                RiskScore = COALESCE(?, RiskScore),
                SLA_Days = COALESCE(?, SLA_Days),
                UpdatedAt = GETDATE()
            WHERE CardGuide = ?
        """, (
            c.ClientName, c.CardNumber, c.TaxCode, c.Phone, c.Mobile,
            c.Email, c.Address, c.RiskScore, c.SLA_Days, card_guide,
        ))

        portal_username = (c.PortalUsername or "").strip() if c.PortalUsername is not None else None
        portal_password = c.PortalPassword if c.PortalPassword is not None else None

        cur.execute(
            "SELECT id, username FROM client_users WHERE pm_client_guide = ?",
            (card_guide,),
        )
        existing = cur.fetchone()

        if portal_username is not None or (portal_password is not None and portal_password != ""):
            if existing:
                new_user = portal_username if portal_username is not None else existing[1]
                if portal_username is not None and portal_username != existing[1]:
                    cur.execute(
                        "SELECT COUNT(*) FROM client_users WHERE username = ? AND id <> ?",
                        (new_user, existing[0]),
                    )
                    if cur.fetchone()[0] > 0:
                        raise HTTPException(400, "اسم المستخدم مستخدم بالفعل")
                if portal_password is not None and portal_password != "":
                    if len(portal_password) < 6:
                        raise HTTPException(400, "كلمة المرور يجب أن تكون 6 أحرف على الأقل")
                    cur.execute(
                        """
                        UPDATE client_users
                        SET username = ?, password_hash = ?, email = ?, full_name = ?, phone = ?, updated_at = GETDATE()
                        WHERE id = ?
                        """,
                        (new_user, _hash_password(portal_password), email, name, mobile or phone, existing[0]),
                    )
                else:
                    cur.execute(
                        """
                        UPDATE client_users
                        SET username = ?, email = ?, full_name = ?, phone = ?, updated_at = GETDATE()
                        WHERE id = ?
                        """,
                        (new_user, email, name, mobile or phone, existing[0]),
                    )
            else:
                if not portal_username or not portal_password:
                    raise HTTPException(400, "لإنشاء دخول جديد أدخل اسم المستخدم وكلمة المرور معاً")
                if len(portal_password) < 6:
                    raise HTTPException(400, "كلمة المرور يجب أن تكون 6 أحرف على الأقل")
                cur.execute("SELECT COUNT(*) FROM client_users WHERE username = ?", (portal_username,))
                if cur.fetchone()[0] > 0:
                    raise HTTPException(400, "اسم المستخدم مستخدم بالفعل")
                cur.execute("""
                    INSERT INTO client_users
                    (client_id, username, email, password_hash, full_name, phone, role, is_active, pm_client_guide, created_at, updated_at)
                    VALUES (0, ?, ?, ?, ?, ?, 'client', 1, ?, GETDATE(), GETDATE())
                """, (portal_username, email, _hash_password(portal_password), name, mobile or phone, card_guide))
                cur.execute("SELECT @@IDENTITY")
                uid = int(cur.fetchone()[0])
                cur.execute("UPDATE client_users SET client_id = ? WHERE id = ?", (uid, uid))

        conn.commit()
        return {"ok": True, "CardGuide": card_guide, "ClientName": name}
    except HTTPException:
        conn.rollback()
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()


@router.delete("/clients/{card_guide}")
def delete_client(card_guide: str):
    """حذف العميل وحساب دخول البورتال المرتبط به."""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("SELECT CardGuide FROM PM_Clients WHERE CardGuide = ?", (card_guide,))
        if not cur.fetchone():
            raise HTTPException(404, "العميل غير موجود")
        cur.execute("DELETE FROM client_users WHERE pm_client_guide = ?", (card_guide,))
        cur.execute("DELETE FROM PM_Clients WHERE CardGuide = ?", (card_guide,))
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

# === Tasks ===
@router.get("/tasks")
def get_tasks(client_id: Optional[str] = None, status: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        sql = "SELECT CardGuide, ClientGuide, TaskTitle, Status, AssignedTo, DueDate, Priority, CreatedAt FROM PM_Tasks WHERE 1=1"
        params = []
        if client_id:
            sql += " AND ClientGuide = ?"
            params.append(client_id)
        if status:
            sql += " AND Status = ?"
            params.append(status)
        sql += " ORDER BY DueDate, Priority DESC"
        cur.execute(sql, params)
        rows = cur.fetchall()
        return {"tasks": [{"CardGuide": str(r[0]), "ClientGuide": str(r[1]) if r[1] else None, "TaskTitle": r[2], "Status": r[3], "AssignedTo": r[4], "DueDate": r[5].isoformat() if r[5] else None, "Priority": r[6], "CreatedAt": r[7].isoformat() if r[7] else None} for r in rows]}
    except Exception as e:
        return {"tasks": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/tasks")
def create_task(t: TaskCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_Tasks (CardGuide, ClientGuide, TaskTitle, TaskType, Status, Priority, AssignedTo, DueDate, Notes, TaskSource)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, N'SELF')
        """, (g, t.ClientGuide if t.ClientGuide else None, t.TaskTitle, t.TaskType, t.Status, t.Priority, t.AssignedTo, t.DueDate[:10] if t.DueDate else None, t.Notes))
        conn.commit()
        return {"CardGuide": g, "TaskTitle": t.TaskTitle}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === Missions ===
@router.get("/missions")
def get_missions(client_id: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        if client_id:
            cur.execute("SELECT CardGuide, ClientGuide, MissionNumber, Authority, MissionDate, AssignedTo, Status, GPS_Lat, GPS_Long, CreatedAt FROM PM_Missions WHERE ClientGuide=? ORDER BY MissionDate DESC", (client_id,))
        else:
            cur.execute("SELECT CardGuide, ClientGuide, MissionNumber, Authority, MissionDate, AssignedTo, Status, GPS_Lat, GPS_Long, CreatedAt FROM PM_Missions ORDER BY MissionDate DESC")
        rows = cur.fetchall()
        return {"missions": [{"CardGuide": str(r[0]), "ClientGuide": str(r[1]), "MissionNumber": r[2], "Authority": r[3], "MissionDate": r[4].isoformat() if r[4] else None, "AssignedTo": r[5], "Status": r[6], "GPS_Lat": r[7], "GPS_Long": r[8], "CreatedAt": r[9].isoformat() if r[9] else None} for r in rows]}
    except Exception as e:
        return {"missions": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/missions")
def create_mission(m: MissionCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        n = 1
        try:
            cur.execute("SELECT ISNULL(MAX(CAST(MissionNumber AS INT)), 0)+1 FROM PM_Missions WHERE ISNUMERIC(MissionNumber)=1")
            n = cur.fetchone()[0] or 1
        except Exception:
            pass
        g = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_Missions (CardGuide, ClientGuide, MissionNumber, Authority, MissionDate, AssignedTo, Status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (g, m.ClientGuide, str(n), m.Authority, m.MissionDate[:10] if m.MissionDate else None, m.AssignedTo, m.Status))
        conn.commit()
        return {"CardGuide": g, "MissionNumber": str(n)}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === الموافقات (Approvals) ===
@router.get("/approvals/pending")
def get_pending_approvals(approver: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        sql = """
            SELECT t.CardGuide, t.TaskTitle, t.ClientGuide, t.AssignedTo, t.DueDate, t.Notes, t.CreatedAt, c.ClientName
            FROM PM_Tasks t
            LEFT JOIN PM_Clients c ON c.CardGuide = t.ClientGuide
            WHERE t.Status = N'قيد المراجعة'
            ORDER BY t.DueDate, t.CreatedAt
        """
        cur.execute(sql)
        rows = cur.fetchall()
        return {"items": [{"CardGuide": str(r[0]), "TaskTitle": r[1], "ClientGuide": str(r[2]) if r[2] else None, "AssignedTo": r[3], "DueDate": r[4].isoformat() if r[4] else None, "Notes": r[5], "CreatedAt": r[6].isoformat() if r[6] else None, "ClientName": r[7] or ""} for r in rows]}
    except Exception as e:
        return {"items": [], "error": str(e)}
    finally:
        conn.close()

@router.patch("/tasks/{task_id}/approve")
def approve_task(task_id: str, note: Optional[str] = None, approved_by: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        try:
            cur.execute("""
                UPDATE PM_Tasks SET ApprovalStatus = N'معتمد', ApprovedBy = ?, ApprovedAt = GETDATE(), Status = N'مكتملة', CompletedAt = GETDATE()
                WHERE CardGuide = ?
            """, (approved_by or "مدير", task_id))
        except Exception:
            cur.execute("""
                UPDATE PM_Tasks SET Status = N'مكتملة', CompletedAt = GETDATE()
                WHERE CardGuide = ?
            """, (task_id,))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(404, "المهمة غير موجودة")
        return {"ok": True, "status": "معتمد"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

@router.patch("/tasks/{task_id}/reject")
def reject_task(task_id: str, note: Optional[str] = None, rejected_by: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        try:
            cur.execute("""
                UPDATE PM_Tasks SET ApprovalStatus = N'مرفوض', ApprovedBy = ?, ApprovedAt = GETDATE(), RejectionNote = ?, Status = N'قيد التعديل'
                WHERE CardGuide = ?
            """, (rejected_by or "مدير", note or "", task_id))
        except Exception:
            suffix = " [مرفوض: " + (note or "") + "]"
            cur.execute("UPDATE PM_Tasks SET Status = N'قيد التعديل', Notes = ISNULL(Notes,N'') + ? WHERE CardGuide = ?", (suffix, task_id))
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(404, "المهمة غير موجودة")
        return {"ok": True, "status": "مرفوض"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

@router.patch("/tasks/{task_id}/request-approval")
def request_approval(task_id: str):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("UPDATE PM_Tasks SET Status = N'قيد المراجعة' WHERE CardGuide = ?", (task_id,))
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === تكامل الإيميل ===
class EmailToTask(BaseModel):
    client_guide: Optional[str] = None
    subject: str
    body_preview: Optional[str] = None
    email_from: Optional[str] = None
    task_title: Optional[str] = None

@router.post("/email/to-task")
def email_to_task(e: EmailToTask):
    """تحويل إيميل لمهمة — يُستدعى عند لصق محتوى إيميل أو ربطه"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        title = e.task_title or e.subject[:200] if e.subject else "مهمة من إيميل"
        g = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_Tasks (CardGuide, ClientGuide, TaskTitle, Status, Notes)
            VALUES (?, ?, ?, N'مفتوحة', ?)
        """, (g, e.client_guide if e.client_guide else None, title, (e.body_preview or "")[:2000]))
        conn.commit()
        # حفظ مرجع الإيميل إن وُجدت الجدول
        try:
            cur.execute("INSERT INTO PM_Emails (CardGuide, ClientGuide, TaskGuide, EmailFrom, Subject, BodyPreview, IsLinked, ConvertedToTask) VALUES (NEWID(), ?, ?, ?, ?, ?, 1, 1)", (e.client_guide, g, e.email_from, e.subject, e.body_preview))
            conn.commit()
        except Exception:
            pass
        return {"CardGuide": g, "TaskTitle": title}
    except Exception as ex:
        conn.rollback()
        raise HTTPException(500, str(ex))
    finally:
        conn.close()

@router.post("/email/link")
def link_email_to_client(client_guide: str, subject: str, email_from: Optional[str] = None, body_preview: Optional[str] = None):
    """ربط إيميل بعميل — حفظ المرجع"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        cur.execute("INSERT INTO PM_Emails (CardGuide, ClientGuide, EmailFrom, Subject, BodyPreview, IsLinked) VALUES (?, ?, ?, ?, ?, 1)", (g, client_guide, email_from, subject, body_preview))
        conn.commit()
        return {"CardGuide": g, "ClientGuide": client_guide}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === المستخدمون والصلاحيات (PM_Users, PM_Roles — مرجع TBL013) ===

def _hash_password(pw: str) -> str:
    return hashlib.sha256((pw or "").encode()).hexdigest()

class UserCreate(BaseModel):
    UserName: str
    Password: Optional[str] = None
    FullName: Optional[str] = None
    Email: Optional[str] = None
    Phone: Optional[str] = None
    RoleGuide: Optional[str] = None
    CostCenterGuide: Optional[str] = None
    IsActive: bool = True

class RoleCreate(BaseModel):
    RoleCode: str
    RoleName: str
    RoleNameEn: Optional[str] = None
    SortOrder: int = 0

class PermissionAssign(BaseModel):
    RoleGuide: str
    PermissionCode: str
    PermissionName: Optional[str] = None
    CanView: bool = True
    CanCreate: bool = False
    CanEdit: bool = False
    CanDelete: bool = False
    CanApprove: bool = False

@router.get("/roles")
def get_roles():
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("SELECT CardGuide, RoleCode, RoleName, RoleLevel, IsActive FROM PM_Roles WHERE IsActive=1 ORDER BY RoleLevel, RoleCode")
        rows = cur.fetchall()
        return {"roles": [{"CardGuide": str(r[0]), "RoleCode": r[1], "RoleName": r[2], "RoleLevel": r[3], "IsActive": r[4]} for r in rows]}
    except Exception as e:
        return {"roles": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/roles")
def create_role(r: RoleCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        # حساب RoleLevel تلقائياً من ترتيب الإنشاء
        role_level = r.SortOrder or 5
        cur.execute("INSERT INTO PM_Roles (CardGuide, RoleCode, RoleName, RoleLevel, IsActive) VALUES (?, ?, ?, ?, 1)", (g, r.RoleCode, r.RoleName, role_level))
        conn.commit()
        return {"CardGuide": g, "RoleCode": r.RoleCode}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

@router.get("/users")
def get_users(active_only: bool = True):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        sql = """
            SELECT u.CardGuide, u.UserName, u.FullName, u.Email, u.Phone, u.RoleGuide, u.IsActive, u.LastLoginAt, u.CreatedAt,
                   r.RoleName, r.RoleCode, u.EmployeeGuide, u.CostCenterGuide
            FROM PM_Users u
            LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
            WHERE 1=1
        """
        if active_only:
            sql += " AND u.IsActive = 1"
        sql += " ORDER BY u.UserName"
        cur.execute(sql)
        rows = cur.fetchall()
        return {"users": [{
            "CardGuide": str(r[0]), "UserName": r[1], "FullName": r[2], "Email": r[3], "Phone": r[4],
            "RoleGuide": str(r[5]) if r[5] else None, "IsActive": r[6], "LastLoginAt": r[7].isoformat() if r[7] else None,
            "CreatedAt": r[8].isoformat() if r[8] else None, "RoleName": r[9] or "", "RoleCode": r[10] or "",
            "EmployeeGuide": str(r[11]) if r[11] else None,
            "CostCenterGuide": str(r[12]) if r[12] else None,
        } for r in rows]}
    except Exception as e:
        return {"users": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/users")
def create_user(u: UserCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM PM_Users WHERE UserName = ?", (u.UserName,))
        if cur.fetchone():
            raise HTTPException(400, "اسم المستخدم مستخدم مسبقاً")
        g = str(uuid.uuid4())
        pw_hash = _hash_password(u.Password) if u.Password else None
        cur.execute("""
            INSERT INTO PM_Users (CardGuide, UserName, PasswordHash, FullName, Email, Phone, RoleGuide, CostCenterGuide, IsActive)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (g, u.UserName, pw_hash, u.FullName, u.Email, u.Phone, u.RoleGuide if u.RoleGuide else None, u.CostCenterGuide if u.CostCenterGuide else None, 1 if u.IsActive else 0))
        conn.commit()
        return {"CardGuide": g, "UserName": u.UserName}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

@router.patch("/users/{user_id}")
def update_user(user_id: str, u: UserCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        updates = []
        params = []
        if u.FullName is not None:
            updates.append("FullName = ?")
            params.append(u.FullName)
        if u.Email is not None:
            updates.append("Email = ?")
            params.append(u.Email)
        if u.Phone is not None:
            updates.append("Phone = ?")
            params.append(u.Phone)
        if u.RoleGuide is not None:
            updates.append("RoleGuide = ?")
            params.append(u.RoleGuide if u.RoleGuide else None)
        if u.CostCenterGuide is not None:
            updates.append("CostCenterGuide = ?")
            params.append(u.CostCenterGuide if u.CostCenterGuide else None)
        if u.IsActive is not None:
            updates.append("IsActive = ?")
            params.append(1 if u.IsActive else 0)
        if u.Password:
            updates.append("PasswordHash = ?")
            params.append(_hash_password(u.Password))
        if not updates:
            return {"ok": True}
        params.append(user_id)
        cur.execute("UPDATE PM_Users SET " + ", ".join(updates) + " WHERE CardGuide = ?", params)
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

@router.get("/permissions")
def get_permissions(role_guide: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        if role_guide:
            cur.execute("""
                SELECT CardGuide, RoleGuide, PermissionCode, PermissionName, CanView, CanCreate, CanEdit, CanDelete, CanApprove
                FROM PM_Permissions WHERE RoleGuide = ? ORDER BY PermissionCode
            """, (role_guide,))
        else:
            cur.execute("""
                SELECT p.CardGuide, p.RoleGuide, p.PermissionCode, p.PermissionName, p.CanView, p.CanCreate, p.CanEdit, p.CanDelete, p.CanApprove, r.RoleName
                FROM PM_Permissions p
                LEFT JOIN PM_Roles r ON r.CardGuide = p.RoleGuide
                ORDER BY r.SortOrder, p.PermissionCode
            """)
        rows = cur.fetchall()
        out = []
        for r in rows:
            item = {"CardGuide": str(r[0]), "RoleGuide": str(r[1]) if r[1] else None, "PermissionCode": r[2],
                    "PermissionName": r[3] or r[2], "CanView": r[4], "CanCreate": r[5], "CanEdit": r[6], "CanDelete": r[7], "CanApprove": r[8]}
            if len(r) > 9:
                item["RoleName"] = r[9]
            out.append(item)
        return {"permissions": out}
    except Exception as e:
        return {"permissions": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/permissions")
def assign_permission(p: PermissionAssign):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_Permissions (CardGuide, RoleGuide, PermissionCode, PermissionName, CanView, CanCreate, CanEdit, CanDelete, CanApprove)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (g, p.RoleGuide, p.PermissionCode, p.PermissionName or p.PermissionCode, p.CanView, p.CanCreate, p.CanEdit, p.CanDelete, p.CanApprove))
        conn.commit()
        return {"CardGuide": g, "RoleGuide": p.RoleGuide, "PermissionCode": p.PermissionCode}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

class LoginRequest(BaseModel):
    username: str
    password: str

@router.post("/auth/login")
def auth_login(req: LoginRequest):
    """تسجيل الدخول — التحقق من PM_Users"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        pw_hash = _hash_password(req.password)
        cur.execute("""
            SELECT u.CardGuide, u.UserName, u.FullName, u.RoleGuide, r.RoleName, r.RoleCode
            FROM PM_Users u
            LEFT JOIN PM_Roles r ON r.CardGuide = u.RoleGuide
            WHERE u.UserName = ? AND u.PasswordHash = ? AND u.IsActive = 1
        """, (req.username, pw_hash))
        row = cur.fetchone()
        if not row:
            raise HTTPException(401, "اسم المستخدم أو كلمة المرور غير صحيحة")
        cur.execute("UPDATE PM_Users SET LastLoginAt = GETDATE() WHERE CardGuide = ?", (row[0],))
        conn.commit()
        return {
            "ok": True,
            "user": {"CardGuide": str(row[0]), "UserName": row[1], "FullName": row[2], "RoleGuide": str(row[3]) if row[3] else None, "RoleName": row[4] or "", "RoleCode": row[5] or ""}
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === العقود (PM_Contracts) ===
class ContractCreate(BaseModel):
    ClientGuide: str
    ContractNumber: Optional[str] = None
    StartDate: Optional[str] = None
    EndDate: Optional[str] = None
    ServiceType: Optional[str] = None
    Amount: Optional[float] = None
    CurrencyCode: str = "EGP"
    Notes: Optional[str] = None

@router.get("/contracts")
def get_contracts(client_id: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        if client_id:
            cur.execute("""
                SELECT c.CardGuide, c.ClientGuide, c.ContractNumber, c.StartDate, c.EndDate,
                       c.ServiceType, c.Amount, c.CurrencyCode, c.Notes, c.CreatedAt, cl.ClientName
                FROM PM_Contracts c LEFT JOIN PM_Clients cl ON cl.CardGuide = c.ClientGuide
                WHERE c.ClientGuide = ? ORDER BY c.StartDate DESC
            """, (client_id,))
        else:
            cur.execute("""
                SELECT c.CardGuide, c.ClientGuide, c.ContractNumber, c.StartDate, c.EndDate,
                       c.ServiceType, c.Amount, c.CurrencyCode, c.Notes, c.CreatedAt, cl.ClientName
                FROM PM_Contracts c LEFT JOIN PM_Clients cl ON cl.CardGuide = c.ClientGuide
                ORDER BY c.StartDate DESC
            """)
        rows = cur.fetchall()
        return {"contracts": [{"CardGuide": str(r[0]), "ClientGuide": str(r[1]), "ContractNumber": r[2],
            "StartDate": r[3].isoformat() if r[3] else None, "EndDate": r[4].isoformat() if r[4] else None,
            "ServiceType": r[5], "Amount": float(r[6]) if r[6] else None, "CurrencyCode": r[7],
            "Notes": r[8], "CreatedAt": r[9].isoformat() if r[9] else None, "ClientName": r[10] or ""} for r in rows]}
    except Exception as e:
        return {"contracts": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/contracts")
def create_contract(c: ContractCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "Database connection failed")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        amount = _to_money(c.Amount, "Amount")
        cur.execute("""
            INSERT INTO PM_Contracts (CardGuide, ClientGuide, ContractNumber, StartDate, EndDate, ServiceType, Amount, CurrencyCode, Notes)
            VALUES (?, ?, ?, ?, ?, ?, CAST(? AS DECIMAL(18,2)), ?, ?)
        """, (g, c.ClientGuide, c.ContractNumber,
               c.StartDate[:10] if c.StartDate else None,
               c.EndDate[:10] if c.EndDate else None,
               c.ServiceType, amount, c.CurrencyCode, c.Notes))
        conn.commit()
        return {"CardGuide": g, "ContractNumber": c.ContractNumber}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, _sql_error_en(e))
    finally:
        conn.close()

@router.delete("/contracts/{contract_id}")
def delete_contract(contract_id: str):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM PM_Contracts WHERE CardGuide = ?", (contract_id,))
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === خدمات العقود (PM_ContractServices) ===
class ContractServiceCreate(BaseModel):
    ServiceName: str
    CostCenterGuide: Optional[str] = None
    AssigneeEmployeeGuide: Optional[str] = None
    Notes: Optional[str] = None


def _ensure_contract_services_table(conn):
    try:
        from pm_schema import ensure_contract_services
        ensure_contract_services(conn)
    except Exception:
        pass


def _iso_dt(v):
    if v is None:
        return None
    if hasattr(v, "isoformat"):
        return v.isoformat()
    return str(v)


@router.get("/contracts/{contract_id}/services")
def get_contract_services(contract_id: str):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        _ensure_contract_services_table(conn)
        cur = conn.cursor()
        cur.execute("SELECT 1 FROM PM_Contracts WHERE CardGuide = ?", (contract_id,))
        if not cur.fetchone():
            raise HTTPException(404, "العقد غير موجود")
        cur.execute("""
            SELECT s.CardGuide, s.ContractGuide, s.ServiceName, s.CostCenterGuide,
                   s.AssigneeEmployeeGuide, s.Status, s.TaskGuide, s.Notes,
                   s.CreatedAt, s.UpdatedAt, s.CompletedAt,
                   cc.CostCenterName, e.EmployeeName
            FROM PM_ContractServices s
            LEFT JOIN PM_CostCenters cc ON cc.CardGuide = s.CostCenterGuide
            LEFT JOIN PM_Employees e ON e.CardGuide = s.AssigneeEmployeeGuide
            WHERE s.ContractGuide = ?
            ORDER BY s.CreatedAt DESC
        """, (contract_id,))
        rows = cur.fetchall()
        return {"services": [{
            "CardGuide": str(r[0]),
            "ContractGuide": str(r[1]),
            "ServiceName": r[2],
            "CostCenterGuide": str(r[3]) if r[3] else None,
            "AssigneeEmployeeGuide": str(r[4]) if r[4] else None,
            "Status": r[5] or "open",
            "TaskGuide": str(r[6]) if r[6] else None,
            "Notes": r[7],
            "CreatedAt": _iso_dt(r[8]),
            "UpdatedAt": _iso_dt(r[9]),
            "CompletedAt": _iso_dt(r[10]),
            "CostCenterName": r[11] or "",
            "AssigneeEmployeeName": r[12] or "",
        } for r in rows]}
    except HTTPException:
        raise
    except Exception as e:
        return {"services": [], "error": str(e)}
    finally:
        conn.close()


@router.post("/contracts/{contract_id}/services")
def create_contract_service(contract_id: str, body: ContractServiceCreate, request: Request):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "Database connection failed")
    try:
        _ensure_contract_services_table(conn)
        cur = conn.cursor()
        name = (body.ServiceName or "").strip()
        if not name:
            raise HTTPException(400, "Service name is required")

        cur.execute("SELECT ClientGuide, EndDate FROM PM_Contracts WHERE CardGuide = ?", (contract_id,))
        crow = cur.fetchone()
        if not crow:
            raise HTTPException(404, "Contract not found")
        client_guide = crow[0]
        end_date = crow[1]

        service_id = str(uuid.uuid4())
        assignee = body.AssigneeEmployeeGuide or None
        user = _request_user(request)

        assignee_name = None
        cc = body.CostCenterGuide or None
        if assignee:
            cur.execute(
                "SELECT EmployeeName, CostCenterGuide FROM PM_Employees WHERE CardGuide = ?",
                (assignee,),
            )
            erow = cur.fetchone()
            if erow:
                assignee_name = erow[0]
                if not cc and erow[1]:
                    cc = erow[1]

        # Legacy installs still have EmployeeGuide — keep both columns in sync
        cur.execute("SELECT COL_LENGTH('PM_ContractServices', 'EmployeeGuide')")
        has_legacy_emp = cur.fetchone()[0] is not None

        # Service only — employee creates the real task later via «إنشاء مهمة»
        if has_legacy_emp:
            cur.execute("""
                INSERT INTO PM_ContractServices
                (CardGuide, ContractGuide, ServiceName, CostCenterGuide, AssigneeEmployeeGuide,
                 EmployeeGuide, Status, TaskGuide, Notes, CreatedAt, UpdatedAt)
                VALUES (?, ?, ?, ?, ?, ?, N'open', NULL, ?, GETDATE(), GETDATE())
            """, (service_id, contract_id, name, cc, assignee, assignee, body.Notes))
        else:
            cur.execute("""
                INSERT INTO PM_ContractServices
                (CardGuide, ContractGuide, ServiceName, CostCenterGuide, AssigneeEmployeeGuide,
                 Status, TaskGuide, Notes, CreatedAt, UpdatedAt)
                VALUES (?, ?, ?, ?, ?, N'open', NULL, ?, GETDATE(), GETDATE())
            """, (service_id, contract_id, name, cc, assignee, body.Notes))

        conn.commit()
        return {
            "CardGuide": service_id,
            "TaskGuide": None,
            "ServiceName": name,
            "Status": "open",
            "AssigneeEmployeeName": assignee_name,
        }
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, _sql_error_en(e))
    finally:
        conn.close()


@router.post("/contracts/services/{service_id}/complete")
def complete_contract_service(service_id: str):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        _ensure_contract_services_table(conn)
        cur = conn.cursor()
        cur.execute("""
            SELECT CardGuide, Status, TaskGuide FROM PM_ContractServices WHERE CardGuide = ?
        """, (service_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "الخدمة غير موجودة")
        if (row[1] or "").strip().lower() == "completed":
            return {"ok": True, "Status": "completed", "already": True}

        task_guide = row[2]
        cur.execute("""
            UPDATE PM_ContractServices
            SET Status = N'completed', CompletedAt = GETDATE(), UpdatedAt = GETDATE()
            WHERE CardGuide = ?
        """, (service_id,))

        if task_guide:
            cur.execute("""
                UPDATE PM_Tasks
                SET Status = N'مكتملة', ProgressPercentage = 100,
                    CompletedAt = GETDATE(), CompletedDate = GETDATE(), UpdatedAt = GETDATE()
                WHERE CardGuide = ?
            """, (str(task_guide),))

        conn.commit()
        return {"ok": True, "Status": "completed", "TaskGuide": str(task_guide) if task_guide else None}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === الموظفون (PM_Employees) ===
class EmployeeCreate(BaseModel):
    EmployeeName: str
    Role: Optional[str] = None
    CostCenterGuide: Optional[str] = None
    Phone: Optional[str] = None
    Email: Optional[str] = None
    IsActive: bool = True

@router.get("/employees")
def get_employees(active_only: bool = True):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        sql = """
            SELECT e.CardGuide, e.EmployeeName, e.Role, e.CostCenterGuide, e.Phone, e.Email, e.IsActive, e.CreatedAt,
                   cc.CostCenterName, u.UserName
            FROM PM_Employees e
            LEFT JOIN PM_CostCenters cc ON cc.CardGuide = e.CostCenterGuide
            LEFT JOIN PM_Users u ON u.EmployeeGuide = e.CardGuide
            WHERE 1=1
        """
        if active_only:
            sql += " AND e.IsActive = 1"
        sql += " ORDER BY e.EmployeeName"
        cur.execute(sql)
        rows = cur.fetchall()
        return {"employees": [{"CardGuide": str(r[0]), "EmployeeName": r[1], "Role": r[2],
            "CostCenterGuide": str(r[3]) if r[3] else None, "Phone": r[4], "Email": r[5],
            "IsActive": r[6], "CreatedAt": r[7].isoformat() if r[7] else None,
            "CostCenterName": r[8] or "", "UserName": r[9] or ""} for r in rows]}
    except Exception as e:
        return {"employees": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/employees")
def create_employee(e: EmployeeCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_Employees (CardGuide, EmployeeName, Role, CostCenterGuide, Phone, Email, IsActive)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (g, e.EmployeeName, e.Role, e.CostCenterGuide if e.CostCenterGuide else None,
               e.Phone, e.Email, 1 if e.IsActive else 0))
        conn.commit()
        return {"CardGuide": g, "EmployeeName": e.EmployeeName}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

@router.patch("/employees/{emp_id}")
def update_employee(emp_id: str, e: EmployeeCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("""
            UPDATE PM_Employees SET EmployeeName=?, Role=?, Phone=?, Email=?, IsActive=?
            WHERE CardGuide=?
        """, (e.EmployeeName, e.Role, e.Phone, e.Email, 1 if e.IsActive else 0, emp_id))
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === الأرشيف / المستندات (PM_Documents) ===
class DocumentCreate(BaseModel):
    ClientGuide: Optional[str] = None
    MissionGuide: Optional[str] = None
    TaskGuide: Optional[str] = None
    DocumentName: str
    DocumentType: Optional[str] = None
    DriveFileId: Optional[str] = None
    DriveWebLink: Optional[str] = None
    FileSize: Optional[int] = None
    UploadedBy: Optional[str] = None

@router.get("/documents")
def get_documents(client_id: Optional[str] = None, mission_id: Optional[str] = None, task_id: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        sql = """
            SELECT d.CardGuide, d.ClientGuide, d.MissionGuide, d.TaskGuide, d.DocumentName,
                   d.DocumentType, d.DriveFileId, d.DriveWebLink, d.FileSize, d.Version,
                   d.UploadedBy, d.UploadedAt, cl.ClientName
            FROM PM_Documents d
            LEFT JOIN PM_Clients cl ON cl.CardGuide = d.ClientGuide
            WHERE 1=1
        """
        params = []
        if client_id:
            sql += " AND d.ClientGuide = ?"
            params.append(client_id)
        if mission_id:
            sql += " AND d.MissionGuide = ?"
            params.append(mission_id)
        if task_id:
            sql += " AND d.TaskGuide = ?"
            params.append(task_id)
        sql += " ORDER BY d.UploadedAt DESC"
        cur.execute(sql, params)
        rows = cur.fetchall()
        return {"documents": [{"CardGuide": str(r[0]), "ClientGuide": str(r[1]) if r[1] else None,
            "MissionGuide": str(r[2]) if r[2] else None, "TaskGuide": str(r[3]) if r[3] else None,
            "DocumentName": r[4], "DocumentType": r[5], "DriveFileId": r[6], "DriveWebLink": r[7],
            "FileSize": r[8], "Version": r[9], "UploadedBy": r[10],
            "UploadedAt": r[11].isoformat() if r[11] else None, "ClientName": r[12] or ""} for r in rows]}
    except Exception as e:
        return {"documents": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/documents")
def create_document(d: DocumentCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO PM_Documents (CardGuide, ClientGuide, MissionGuide, TaskGuide, DocumentName,
                DocumentType, DriveFileId, DriveWebLink, FileSize, UploadedBy)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (g, d.ClientGuide if d.ClientGuide else None,
               d.MissionGuide if d.MissionGuide else None,
               d.TaskGuide if d.TaskGuide else None,
               d.DocumentName, d.DocumentType, d.DriveFileId, d.DriveWebLink,
               d.FileSize, d.UploadedBy))

        # نشر التقرير/المستند إلى بورتال العميل إن وُجد حساب مرتبط
        published = False
        if d.ClientGuide and (d.DriveWebLink or d.DocumentName):
            try:
                cur.execute(
                    "SELECT TOP 1 client_id FROM client_users WHERE pm_client_guide = ? AND is_active = 1",
                    (d.ClientGuide,),
                )
                prow = cur.fetchone()
                if prow:
                    portal_client_id = int(prow[0])
                    file_url = d.DriveWebLink or f"/static/documents/{g}"
                    cur.execute("""
                        INSERT INTO client_reports
                        (client_id, title, report_type, file_url, file_size, visibility, can_download, created_at)
                        VALUES (?, ?, ?, ?, ?, 'client', 1, GETDATE())
                    """, (
                        portal_client_id,
                        d.DocumentName,
                        d.DocumentType or "document",
                        file_url,
                        d.FileSize or 0,
                    ))
                    published = True
            except Exception:
                published = False

        conn.commit()
        return {"CardGuide": g, "DocumentName": d.DocumentName, "published_to_portal": published}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# مجلد رفع مستندات المكتب
_DOC_UPLOAD_DIR = Path(__file__).resolve().parents[1] / "ui" / "assets" / "office-documents"
_DOC_UPLOAD_URL = "/static/assets/office-documents"

@router.post("/documents/upload")
async def upload_office_document(
    file: UploadFile = File(...),
    DocumentName: str = Form(...),
    DocumentType: Optional[str] = Form(None),
    ClientGuide: Optional[str] = Form(None),
    UploadedBy: Optional[str] = Form(None),
    DriveWebLink: Optional[str] = Form(None),
):
    """رفع ملف فعلي إلى أرشيف المستندات مع الاسم والنوع."""
    name = (DocumentName or "").strip()
    if not name:
        raise HTTPException(400, "اسم المستند مطلوب")
    try:
        _DOC_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        original = file.filename or "document"
        ext = Path(original).suffix.lower()
        safe = f"{uuid.uuid4().hex}{ext}"
        content = await file.read()
        with open(_DOC_UPLOAD_DIR / safe, "wb") as f:
            f.write(content)
        file_url = f"{_DOC_UPLOAD_URL}/{safe}"
        # إن وُجد رابط Drive يُفضَّل كرابط عرض، وإلا رابط الملف المحلي
        link = (DriveWebLink or "").strip() or file_url

        conn = _get_connection()
        if not conn:
            raise HTTPException(500, "فشل الاتصال")
        try:
            cur = conn.cursor()
            g = str(uuid.uuid4())
            cur.execute("""
                INSERT INTO PM_Documents (CardGuide, ClientGuide, DocumentName,
                    DocumentType, DriveWebLink, FileSize, UploadedBy)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                g,
                ClientGuide or None,
                name,
                DocumentType or None,
                link,
                len(content),
                UploadedBy or None,
            ))
            published = False
            if ClientGuide:
                try:
                    cur.execute(
                        "SELECT TOP 1 client_id FROM client_users WHERE pm_client_guide = ? AND is_active = 1",
                        (ClientGuide,),
                    )
                    prow = cur.fetchone()
                    if prow:
                        cur.execute("""
                            INSERT INTO client_reports
                            (client_id, title, report_type, file_url, file_size, visibility, can_download, created_at)
                            VALUES (?, ?, ?, ?, ?, 'client', 1, GETDATE())
                        """, (int(prow[0]), name, DocumentType or "document", link, len(content)))
                        published = True
                except Exception:
                    published = False
            conn.commit()
            return {
                "CardGuide": g,
                "DocumentName": name,
                "file_url": file_url,
                "DriveWebLink": link,
                "published_to_portal": published,
            }
        except Exception as e:
            conn.rollback()
            raise HTTPException(500, str(e))
        finally:
            conn.close()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

@router.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM PM_Documents WHERE CardGuide = ?", (doc_id,))
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# === GPS Log ===
@router.post("/gps/log")
def log_gps(employee_id: str, mission_id: str, lat: float, lng: float, event_type: str = "check-in"):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("INSERT INTO PM_GPS_Log (CardGuide, EmployeeGuide, MissionGuide, GPS_Lat, GPS_Long, EventType) VALUES (NEWID(), ?, ?, ?, ?, ?)", (employee_id, mission_id, lat, lng, event_type))
        conn.commit()
        return {"ok": True}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# ========================================================
# ENTERPRISE: Cases System (ملفات العملاء)
# ========================================================

class CaseCreate(BaseModel):
    ClientGuide: str
    CaseName: str
    CaseType: Optional[str] = None
    RiskLevel: int = 1
    OwnerGuide: Optional[str] = None
    ManagerGuide: Optional[str] = None
    SLADays: int = 7
    DueDate: Optional[str] = None
    Budget: Optional[float] = None

@router.get("/cases")
def get_cases(client_id: Optional[str] = None, status: Optional[str] = None, risk: Optional[int] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        sql = """
            SELECT c.CaseGuide, c.ClientGuide, c.CaseName, c.CaseType, c.Status, c.RiskLevel,
                   c.OwnerGuide, c.SLADays, c.DueDate, c.Budget, c.ActualCost, c.StartDate, c.CreatedAt,
                   cl.ClientName, COALESCE(e.EmployeeName, 'غير مخصص') as OwnerName
            FROM PM_Cases c
            LEFT JOIN PM_Clients cl ON cl.CardGuide = c.ClientGuide
            LEFT JOIN PM_Employees e ON e.CardGuide = c.OwnerGuide
            WHERE 1=1
        """
        params = []
        if client_id:
            sql += " AND c.ClientGuide = ?"
            params.append(client_id)
        if status:
            sql += " AND c.Status = ?"
            params.append(status)
        if risk:
            sql += " AND c.RiskLevel = ?"
            params.append(risk)
        sql += " ORDER BY c.DueDate ASC, c.RiskLevel DESC"
        cur.execute(sql, params)
        rows = cur.fetchall()
        return {"cases": [{"CaseGuide": str(r[0]), "ClientGuide": str(r[1]), "CaseName": r[2],
            "CaseType": r[3], "Status": r[4], "RiskLevel": r[5], "OwnerGuide": str(r[6]) if r[6] else None,
            "SLADays": r[7], "DueDate": r[8].isoformat() if r[8] else None,
            "Budget": float(r[9]) if r[9] else None, "ActualCost": float(r[10]) if r[10] else None,
            "StartDate": r[11].isoformat() if r[11] else None, "CreatedAt": r[12].isoformat() if r[12] else None,
            "ClientName": r[13], "OwnerName": r[14]} for r in rows]}
    except Exception as e:
        return {"cases": [], "error": str(e)}
    finally:
        conn.close()

@router.post("/cases")
def create_case(c: CaseCreate):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        case_code = f"CASE-{datetime.now().strftime('%Y%m%d%H%M%S')}"
        due_date = c.DueDate[:10] if c.DueDate else None
        cur.execute("""
            INSERT INTO PM_Cases (CaseGuide, ClientGuide, CaseCode, CaseName, CaseType,
                RiskLevel, OwnerGuide, ManagerGuide, SLADays, DueDate, Budget, Status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, N'مفتوحة')
        """, (g, c.ClientGuide, case_code, c.CaseName, c.CaseType or "عام",
               c.RiskLevel, c.OwnerGuide if c.OwnerGuide else None,
               c.ManagerGuide if c.ManagerGuide else None, c.SLADays, due_date, c.Budget))
        conn.commit()
        return {"CaseGuide": g, "CaseCode": case_code, "CaseName": c.CaseName}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

@router.patch("/cases/{case_id}/status")
def update_case_status(case_id: str, new_status: str):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("UPDATE PM_Cases SET Status = ? WHERE CaseGuide = ?", (new_status, case_id))
        conn.commit()
        return {"ok": True, "status": new_status}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# ========================================================
# Workflow Tasks (مهام داخل كل Case)
# ========================================================

class TaskCreateFull(BaseModel):
    CaseGuide: str
    TaskName: str
    TaskType: Optional[str] = None
    Sequence: int = 0
    Priority: int = 3
    AssignedToGuide: Optional[str] = None
    DueDate: Optional[str] = None
    EstimatedDuration: Optional[int] = None
    Notes: Optional[str] = None

@router.post("/tasks/full")
def create_task_full(t: TaskCreateFull):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        g = str(uuid.uuid4())
        task_code = f"TASK-{datetime.now().strftime('%Y%m%d%H%M')}"
        due_date = t.DueDate[:10] if t.DueDate else None
        cur.execute("""
            INSERT INTO PM_WorkflowTasks (TaskGuide, CaseGuide, TaskCode, TaskName, TaskType,
                Sequence, Priority, AssignedToGuide, DueDate, EstimatedDuration, Notes, Status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, N'مفتوحة')
        """, (g, t.CaseGuide, task_code, t.TaskName, t.TaskType or "عام",
               t.Sequence, t.Priority, t.AssignedToGuide if t.AssignedToGuide else None,
               due_date, t.EstimatedDuration, t.Notes))
        conn.commit()
        return {"TaskGuide": g, "TaskCode": task_code}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

@router.get("/tasks/case/{case_id}")
def get_case_tasks(case_id: str):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT TaskGuide, TaskCode, TaskName, Status, Priority, Sequence,
                   AssignedToGuide, DueDate, EstimatedDuration, CreatedAt,
                   (SELECT EmployeeName FROM PM_Employees e WHERE e.CardGuide = t.AssignedToGuide) as AssignedName
            FROM PM_WorkflowTasks t
            WHERE CaseGuide = ? ORDER BY Sequence, CreatedAt
        """, (case_id,))
        rows = cur.fetchall()
        return {"tasks": [{"TaskGuide": str(r[0]), "TaskCode": r[1], "TaskName": r[2],
            "Status": r[3], "Priority": r[4], "Sequence": r[5], "AssignedToGuide": str(r[6]) if r[6] else None,
            "DueDate": r[7].isoformat() if r[7] else None, "EstimatedDuration": r[8],
            "CreatedAt": r[9].isoformat() if r[9] else None, "AssignedName": r[10] or "غير مخصص"} for r in rows]}
    except Exception as e:
        return {"tasks": [], "error": str(e)}
    finally:
        conn.close()

@router.patch("/tasks/{task_id}/complete")
def complete_task(task_id: str, reviewed_by: Optional[str] = None, notes: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        now = datetime.now()
        cur.execute("""
            UPDATE PM_WorkflowTasks
            SET Status = N'مكتملة', ReviewedByGuide = ?, CompletedAt = ?, Notes = ISNULL(Notes, N'') + ?
            WHERE TaskGuide = ?
        """, (reviewed_by, now, f"\n[مراجعة: {notes}]" if notes else "", task_id))
        conn.commit()
        return {"ok": True, "status": "مكتملة"}
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# ========================================================
# KPI Dashboard
# ========================================================

@router.get("/kpi/team-performance")
def get_team_kpi(manager_id: Optional[str] = None):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        sql = """
            SELECT
                e.CardGuide, e.EmployeeName,
                COUNT(DISTINCT t.TaskGuide) as TotalTasks,
                COUNT(CASE WHEN t.Status = N'مكتملة' THEN 1 END) as CompletedTasks,
                COUNT(CASE WHEN t.Status = N'قيد التنفيذ' THEN 1 END) as InProgressTasks,
                COUNT(CASE WHEN CAST(GETDATE() AS DATE) > CAST(t.DueDate AS DATE) AND t.Status != N'مكتملة' THEN 1 END) as OverdueTasks,
                AVG(DATEDIFF(DAY, t.StartDate, t.CompletedAt)) as AvgCompletionDays,
                COUNT(DISTINCT c.CaseGuide) as TotalCases
            FROM PM_Employees e
            LEFT JOIN PM_WorkflowTasks t ON t.AssignedToGuide = e.CardGuide
            LEFT JOIN PM_Cases c ON c.CaseGuide = t.CaseGuide
            WHERE e.IsActive = 1
        """
        if manager_id:
            sql += " AND e.CardGuide IN (SELECT EmployeeGuide FROM PM_Hierarchy WHERE ManagerGuide = ?)"
            cur.execute(sql + " GROUP BY e.CardGuide, e.EmployeeName", (manager_id,))
        else:
            cur.execute(sql + " GROUP BY e.CardGuide, e.EmployeeName")
        rows = cur.fetchall()
        return {"team_kpi": [{"EmployeeGuide": str(r[0]), "EmployeeName": r[1],
            "TotalTasks": r[2] or 0, "CompletedTasks": r[3] or 0, "InProgressTasks": r[4] or 0,
            "OverdueTasks": r[5] or 0, "AvgCompletionDays": float(r[6]) if r[6] else None,
            "TotalCases": r[7] or 0, "CompletionRate": f"{(r[3] or 0) / max(r[2] or 1, 1) * 100:.1f}%"} for r in rows]}
    except Exception as e:
        return {"team_kpi": [], "error": str(e)}
    finally:
        conn.close()

@router.get("/kpi/client-health/{client_id}")
def get_client_health(client_id: str):
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT
                COUNT(DISTINCT c.CaseGuide) as TotalCases,
                COUNT(CASE WHEN c.Status = N'مفتوحة' THEN 1 END) as OpenCases,
                COUNT(CASE WHEN c.RiskLevel >= 2 THEN 1 END) as HighRiskCases,
                COUNT(CASE WHEN CAST(GETDATE() AS DATE) > CAST(c.DueDate AS DATE) AND c.Status != N'مكتملة' THEN 1 END) as OverdueCases,
                AVG(CAST(c.RiskLevel AS FLOAT)) as AvgRiskLevel,
                SUM(c.Budget) as TotalBudget,
                SUM(c.ActualCost) as TotalActualCost
            FROM PM_Cases c
            WHERE c.ClientGuide = ?
        """, (client_id,))
        row = cur.fetchone()
        return {
            "TotalCases": row[0] or 0,
            "OpenCases": row[1] or 0,
            "HighRiskCases": row[2] or 0,
            "OverdueCases": row[3] or 0,
            "AvgRiskLevel": round(row[4], 2) if row[4] else 1,
            "TotalBudget": float(row[5]) if row[5] else 0,
            "TotalActualCost": float(row[6]) if row[6] else 0,
            "Profitability": float(row[5] - row[6]) if row[5] and row[6] else None,
            "HealthStatus": "🔴 High Risk" if (row[3] or 0) > 0 else "🟡 At Risk" if (row[2] or 0) > 0 else "🟢 Healthy"
        }
    except Exception as e:
        raise HTTPException(500, str(e))
    finally:
        conn.close()

# ========================================================
# Task Management v2 APIs (نظام المهام المحسّن)
# ========================================================

def _ensure_templates_owner_col(conn):
    try:
        from pm_schema import ensure_task_templates_owner
        ensure_task_templates_owner(conn)
    except Exception:
        try:
            cur = conn.cursor()
            cur.execute("""
IF COL_LENGTH('PM_TaskTemplates', 'OwnerEmployeeGuide') IS NULL
    ALTER TABLE PM_TaskTemplates ADD OwnerEmployeeGuide UNIQUEIDENTIFIER NULL;
""")
            conn.commit()
        except Exception:
            try:
                conn.rollback()
            except Exception:
                pass


def _template_owned_by(cur, template_id: str, employee_id: Optional[str]) -> bool:
    if not employee_id:
        return False
    cur.execute(
        "SELECT OwnerEmployeeGuide FROM PM_TaskTemplates WHERE CardGuide = ?",
        (template_id,),
    )
    row = cur.fetchone()
    if not row:
        return False
    owner = str(row[0]).lower() if row[0] else ""
    return owner == str(employee_id).lower()


@router.get("/task-templates")
def get_task_templates(request: Request):
    """قوالب المهام الخاصة بالموظف الحالي فقط."""
    user = _request_user(request)
    if not user:
        raise HTTPException(401, "Login required")
    me = user.get("employee_id")
    if not me:
        return {"status": "success", "templates": [], "count": 0,
                "message": "No employee linked to this user"}

    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "Database connection failed")
    try:
        _ensure_templates_owner_col(conn)
        cur = conn.cursor()
        cur.execute("""
        SELECT
            CardGuide, TemplateName, Description, RecurrenceType, RecurrenceDay, IsActive, CreatedAt,
            CAST(OwnerEmployeeGuide AS NVARCHAR(36))
        FROM PM_TaskTemplates
        WHERE OwnerEmployeeGuide = ?
        ORDER BY TemplateName
        """, (me,))

        templates = []
        for row in cur.fetchall():
            template_id = str(row[0])
            cur.execute("""
            SELECT
                StepNumber, StepDescription, WeightPercentage
            FROM PM_TaskTemplateSteps
            WHERE TemplateGuide = ?
            ORDER BY StepNumber
            """, (template_id,))

            steps = [
                {
                    "step_number": s[0],
                    "description": s[1],
                    "weight": float(s[2] or 0),
                }
                for s in cur.fetchall()
            ]

            templates.append({
                "id": template_id,
                "name": row[1],
                "description": row[2],
                "recurrence_type": row[3],
                "recurrence_day": row[4],
                "is_active": row[5],
                "created_at": row[6].isoformat() if row[6] else None,
                "owner_employee_id": row[7],
                "steps": steps,
            })

        return {"status": "success", "templates": templates, "count": len(templates)}
    except Exception as e:
        return {"status": "error", "message": _sql_error_en(e)}
    finally:
        conn.close()


@router.get("/client-requests")
def get_client_requests(client_id: Optional[str] = None):
    """احصل على طلبات العملاء من المكتب + طلبات بورتال العملاء (مع المرفقات)."""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        requests = []

        # 1) طلبات المكتب الداخلية (PM_ClientRequests)
        if client_id:
            cur.execute("""
            SELECT 
                cr.CardGuide, cr.ClientGuide, c.ClientName,
                cr.RequestType, cr.Description, cr.Status, cr.Priority, 
                cr.CanBeConvertedToTask, cr.CreatedAt
            FROM PM_ClientRequests cr
            LEFT JOIN PM_Clients c ON cr.ClientGuide = c.CardGuide
            WHERE cr.ClientGuide = ?
            ORDER BY cr.Priority DESC, cr.CreatedAt DESC
            """, (client_id,))
        else:
            cur.execute("""
            SELECT 
                cr.CardGuide, cr.ClientGuide, c.ClientName,
                cr.RequestType, cr.Description, cr.Status, cr.Priority, 
                cr.CanBeConvertedToTask, cr.CreatedAt
            FROM PM_ClientRequests cr
            LEFT JOIN PM_Clients c ON cr.ClientGuide = c.CardGuide
            ORDER BY cr.Priority DESC, cr.CreatedAt DESC
            """)

        for row in cur.fetchall():
            requests.append({
                "id": str(row[0]),
                "source": "office",
                "client_id": str(row[1]) if row[1] else None,
                "client_name": row[2],
                "request_type": row[3],
                "title": None,
                "description": row[4],
                "status": row[5],
                "priority": row[6],
                "can_convert": row[7],
                "attachment_url": None,
                "created_at": row[8].isoformat() if row[8] else None
            })

        # 2) طلبات بورتال العملاء (client_requests) — هنا تظهر المرفقات
        try:
            if client_id:
                cur.execute("""
                    SELECT cr.id, cr.client_id, ISNULL(pc.ClientName, cu.full_name),
                           cr.title, cr.description, cr.status, cr.priority,
                           cr.attachment_url, cr.created_at, cr.request_type
                    FROM client_requests cr
                    LEFT JOIN client_users cu ON cu.client_id = cr.client_id
                    LEFT JOIN PM_Clients pc ON CONVERT(NVARCHAR(50), pc.CardGuide) = cu.pm_client_guide
                    WHERE cu.pm_client_guide = ?
                    ORDER BY cr.created_at DESC
                """, (client_id,))
            else:
                cur.execute("""
                    SELECT cr.id, cr.client_id, ISNULL(pc.ClientName, cu.full_name),
                           cr.title, cr.description, cr.status, cr.priority,
                           cr.attachment_url, cr.created_at, cr.request_type
                    FROM client_requests cr
                    LEFT JOIN client_users cu ON cu.client_id = cr.client_id
                    LEFT JOIN PM_Clients pc ON CONVERT(NVARCHAR(50), pc.CardGuide) = cu.pm_client_guide
                    ORDER BY cr.created_at DESC
                """)
            for row in cur.fetchall():
                desc = row[4] or ""
                title = row[3] or ""
                full_desc = (title + " — " + desc).strip(" —") if title else desc
                requests.append({
                    "id": f"portal-{row[0]}",
                    "portal_id": int(row[0]),
                    "source": "portal",
                    "client_id": str(row[1]) if row[1] is not None else None,
                    "client_name": row[2] or "عميل البورتال",
                    "request_type": row[9] or "portal",
                    "title": title,
                    "description": full_desc or title or "طلب من البورتال",
                    "status": row[5] or "pending",
                    "priority": row[6],
                    "can_convert": False,
                    "attachment_url": row[7],
                    "created_at": row[8].isoformat() if row[8] else None
                })
        except Exception as portal_err:
            # لا نفشل القائمة كلها إن كان جدول البورتال غير جاهز
            print(f"portal requests merge skipped: {portal_err}")

        return {"status": "success", "requests": requests, "count": len(requests)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


@router.get("/tasks/{task_id}/steps")
def get_task_steps(task_id: str):
    """احصل على خطوات مهمة محددة"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("""
        SELECT 
            CardGuide, StepNumber, StepDescription, WeightPercentage, IsCompleted, CompletedAt, CompletedBy
        FROM PM_TaskSteps
        WHERE TaskGuide = ?
        ORDER BY StepNumber
        """, (task_id,))
        
        steps = []
        for row in cur.fetchall():
            steps.append({
                "id": str(row[0]),
                "step_number": row[1],
                "description": row[2],
                "weight": row[3],
                "is_completed": row[4],
                "completed_at": row[5].isoformat() if row[5] else None,
                "completed_by": row[6]
            })
        
        return {"status": "success", "steps": steps, "count": len(steps)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


@router.post("/tasks/{task_id}/steps/{step_id}/complete")
def complete_task_step(task_id: str, step_id: str):
    """Mark a task step complete; auto-complete the task at 100%."""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "Database connection failed")
    try:
        cur = conn.cursor()

        cur.execute("""
        UPDATE PM_TaskSteps
        SET IsCompleted = 1, CompletedAt = GETDATE(), CompletedBy = 'system'
        WHERE CardGuide = ? AND TaskGuide = ?
        """, (step_id, task_id))

        cur.execute("""
        SELECT ISNULL(SUM(CASE WHEN IsCompleted = 1 THEN WeightPercentage ELSE 0 END), 0)
        FROM PM_TaskSteps
        WHERE TaskGuide = ?
        """, (task_id,))
        total_progress = _to_progress(cur.fetchone()[0])
        task_completed = total_progress >= Decimal("100")

        if task_completed:
            cur.execute("""
            UPDATE PM_Tasks
            SET ProgressPercentage = CAST(? AS DECIMAL(5,2)),
                Status = N'مكتملة',
                CompletedAt = GETDATE(),
                CompletedDate = GETDATE(),
                UpdatedAt = GETDATE()
            WHERE CardGuide = ?
            """, (Decimal("100.00"), task_id))
            # If this task came from a contract service, mark the service done too
            cur.execute("""
            UPDATE PM_ContractServices
            SET Status = N'completed', CompletedAt = GETDATE(), UpdatedAt = GETDATE()
            WHERE TaskGuide = ? AND (Status IS NULL OR LOWER(Status) <> N'completed')
            """, (task_id,))
        else:
            cur.execute("""
            UPDATE PM_Tasks
            SET ProgressPercentage = CAST(? AS DECIMAL(5,2)), UpdatedAt = GETDATE()
            WHERE CardGuide = ?
            """, (total_progress, task_id))

        conn.commit()

        return {
            "status": "success",
            "message": "Task completed" if task_completed else "Step completed",
            "task_progress": float(Decimal("100.00") if task_completed else total_progress),
            "task_completed": task_completed,
        }
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": _sql_error_en(e)}
    finally:
        conn.close()


@router.post("/tasks/{task_id}/mark-complete")
def mark_task_complete(task_id: str, request: Request):
    """Mark an entire task as completed (moves it to Completed tab)."""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "Database connection failed")
    try:
        cur = conn.cursor()
        cur.execute("SELECT CardGuide, Status FROM PM_Tasks WHERE CardGuide = ?", (task_id,))
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "Task not found")

        cur.execute("""
        UPDATE PM_TaskSteps
        SET IsCompleted = 1, CompletedAt = ISNULL(CompletedAt, GETDATE()), CompletedBy = ISNULL(CompletedBy, 'system')
        WHERE TaskGuide = ? AND ISNULL(IsCompleted, 0) = 0
        """, (task_id,))

        cur.execute("""
        UPDATE PM_Tasks
        SET Status = N'مكتملة',
            ProgressPercentage = CAST(100 AS DECIMAL(5,2)),
            CompletedAt = GETDATE(),
            CompletedDate = GETDATE(),
            UpdatedAt = GETDATE()
        WHERE CardGuide = ?
        """, (task_id,))

        cur.execute("""
        UPDATE PM_ContractServices
        SET Status = N'completed', CompletedAt = GETDATE(), UpdatedAt = GETDATE()
        WHERE TaskGuide = ? AND (Status IS NULL OR LOWER(Status) <> N'completed')
        """, (task_id,))

        conn.commit()
        return {"status": "success", "message": "Task completed", "task_completed": True, "task_progress": 100}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        raise HTTPException(500, _sql_error_en(e))
    finally:
        conn.close()


@router.get("/tasks/recurring/list")
def get_recurring_tasks():
    """احصل على جميع المهام المتكررة"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("""
        SELECT 
            t.CardGuide, t.TaskName, t.Status, t.DueDate, t.ProgressPercentage,
            ISNULL(tt.TemplateName, 'بدون قالس'), ISNULL(c.ClientName, 'بدون عميل')
        FROM PM_Tasks t
        LEFT JOIN PM_TaskTemplates tt ON t.TemplateGuide = tt.CardGuide
        LEFT JOIN PM_Clients c ON t.ClientGuide = c.CardGuide
        WHERE t.TaskType = 'recurring'
        ORDER BY t.DueDate
        """)
        
        tasks = []
        for row in cur.fetchall():
            tasks.append({
                "id": str(row[0]),
                "name": row[1],
                "status": row[2],
                "due_date": row[3].isoformat() if row[3] else None,
                "progress": row[4],
                "template_name": row[5],
                "client_name": row[6]
            })
        
        return {"status": "success", "tasks": tasks, "count": len(tasks)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


@router.get("/tasks/adhoc/list")
def get_adhoc_tasks():
    """احصل على جميع المهام غير الاعتيادية"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("""
        SELECT 
            t.CardGuide, t.TaskName, t.Status, t.DueDate, t.ProgressPercentage,
            ISNULL(c.ClientName, 'بدون عميل'), ISNULL(e.EmployeeName, 'غير مخصص')
        FROM PM_Tasks t
        LEFT JOIN PM_Clients c ON t.ClientGuide = c.CardGuide
        LEFT JOIN PM_Employees e ON t.AssignedToEmployee = e.CardGuide
        WHERE t.TaskType = 'adhoc'
        ORDER BY t.DueDate
        """)
        
        tasks = []
        for row in cur.fetchall():
            tasks.append({
                "id": str(row[0]),
                "name": row[1],
                "status": row[2],
                "due_date": row[3].isoformat() if row[3] else None,
                "progress": row[4],
                "client_name": row[5],
                "assigned_to": row[6]
            })
        
        return {"status": "success", "tasks": tasks, "count": len(tasks)}
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


COMPLETED_STATUSES = {"مكتملة", "completed", "done", "closed"}


def _request_user(request: Request) -> dict:
    return getattr(request.state, "user", None) or {}


def _is_completed_status(status: Optional[str]) -> bool:
    s = (status or "").strip().lower()
    return s in {x.lower() for x in COMPLETED_STATUSES} or s == "مكتملة"


def _resolve_task_source(role_code: Optional[str], caller_emp: Optional[str], assignee: Optional[str]) -> str:
    role = normalize_role_code(role_code)
    if caller_emp and assignee and str(caller_emp).lower() != str(assignee).lower():
        if role in ("HEAD", "DEPARTMENT_MANAGER"):
            return "MANAGER"
    return "SELF"


_COMPLETED_SOURCE_MAP = {
    "self": "SELF",
    "manager": "MANAGER",
    "cs": "CUSTOMER_SERVICE",
    "cs-routed": "CUSTOMER_SERVICE",
    "customer_service": "CUSTOMER_SERVICE",
    "contract": "CONTRACT",
    "all": None,
}


@router.get("/tasks/board")
def get_tasks_board(
    request: Request,
    tab: str = Query("self", description="self|my|manager|cs|contract|completed"),
    source: str = Query("all", description="completed filter: all|SELF|MANAGER|CUSTOMER_SERVICE|CONTRACT"),
):
    """Unified task board filtered by TaskSource + identity (Phase 3)."""
    user = _request_user(request)
    if not user:
        raise HTTPException(401, "مطلوب تسجيل الدخول")

    tab = (tab or "self").strip().lower()
    if tab not in ("self", "my", "manager", "cs", "contract", "completed"):
        raise HTTPException(400, "تاب غير صالح")

    me = user.get("employee_id")
    role = normalize_role_code(user.get("role_code"))
    dept = user.get("department_id")

    # My Tasks tabs are personal for every role (including employees).
    # "من المدير" = tasks assigned TO me with TaskSource=MANAGER — not a manager-only screen.

    source_key = (source or "all").strip()
    source_norm = source_key.lower().replace(" ", "_")
    completed_source = None
    if tab == "completed":
        if source_norm in _COMPLETED_SOURCE_MAP:
            completed_source = _COMPLETED_SOURCE_MAP[source_norm]
        elif source_key.upper() in ("SELF", "MANAGER", "CUSTOMER_SERVICE", "CONTRACT"):
            completed_source = source_key.upper()
        elif source_norm not in ("", "all"):
            raise HTTPException(400, "مصدر غير صالح")

    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        base_select = """
        SELECT
            t.CardGuide,
            ISNULL(t.TaskName, t.TaskTitle),
            t.Status,
            t.DueDate,
            ISNULL(t.ProgressPercentage, 0),
            ISNULL(c.ClientName, N'بدون عميل'),
            ISNULL(e.EmployeeName, N'غير مخصص'),
            t.TaskSource,
            t.TaskType,
            t.SourceReference,
            CAST(t.AssignedToEmployee AS NVARCHAR(36)),
            CAST(t.CreatedByEmployee AS NVARCHAR(36))
        FROM PM_Tasks t
        LEFT JOIN PM_Clients c ON t.ClientGuide = c.CardGuide
        LEFT JOIN PM_Employees e ON t.AssignedToEmployee = e.CardGuide
        WHERE 1=1
        """
        params: list = []

        not_completed_clause = """
              AND (t.Status IS NULL OR (
                    LOWER(t.Status) NOT IN ('completed','done','closed')
                    AND t.Status <> N'مكتملة'
              ))
            """

        if tab == "self":
            # Assigned to me + SELF (or CONTRACT work items that already have steps)
            if not me:
                return {"status": "success", "tab": tab, "tasks": [], "count": 0}
            base_select += " AND t.AssignedToEmployee = ?"
            params.append(me)
            base_select += """
              AND (
                    t.TaskSource = N'SELF'
                 OR (
                        t.TaskSource = N'CONTRACT'
                    AND EXISTS (SELECT 1 FROM PM_TaskSteps st WHERE st.TaskGuide = t.CardGuide)
                 )
              )
            """
            base_select += not_completed_clause
        elif tab == "my":
            # Optional alias: all assigned to me, non-completed (any source)
            if not me:
                return {"status": "success", "tab": tab, "tasks": [], "count": 0}
            base_select += " AND t.AssignedToEmployee = ?"
            params.append(me)
            base_select += not_completed_clause
        elif tab == "manager":
            # Tasks the manager assigned TO me
            if not me:
                return {"status": "success", "tab": tab, "tasks": [], "count": 0}
            base_select += " AND t.AssignedToEmployee = ?"
            params.append(me)
            base_select += " AND t.TaskSource = N'MANAGER'"
            base_select += not_completed_clause
        elif tab == "cs":
            if not me:
                return {"status": "success", "tab": tab, "tasks": [], "count": 0}
            base_select += " AND t.AssignedToEmployee = ?"
            params.append(me)
            base_select += " AND t.TaskSource = N'CUSTOMER_SERVICE'"
            base_select += not_completed_clause
        elif tab == "contract":
            # Contract tab lists خدمات (not full task cards). Hidden after EndDate.
            if not me:
                return {"status": "success", "tab": tab, "tasks": [], "count": 0, "items": []}
            _ensure_contract_services_table(conn)
            cur.execute("""
                SELECT
                    CAST(s.CardGuide AS NVARCHAR(36)),
                    s.ServiceName,
                    CAST(ct.CardGuide AS NVARCHAR(36)),
                    ct.ContractNumber,
                    CAST(ct.ClientGuide AS NVARCHAR(36)),
                    ISNULL(cl.ClientName, N'بدون عميل'),
                    ct.EndDate,
                    ct.StartDate,
                    s.Notes,
                    CAST(s.AssigneeEmployeeGuide AS NVARCHAR(36)),
                    CAST(s.TaskGuide AS NVARCHAR(36))
                FROM PM_ContractServices s
                INNER JOIN PM_Contracts ct ON ct.CardGuide = s.ContractGuide
                LEFT JOIN PM_Clients cl ON cl.CardGuide = ct.ClientGuide
                WHERE s.AssigneeEmployeeGuide = ?
                  AND (ct.EndDate IS NULL OR ct.EndDate >= CAST(GETDATE() AS DATE))
                ORDER BY ct.EndDate, s.CreatedAt DESC
            """, (me,))
            items = []
            for row in cur.fetchall():
                end_d = row[6]
                start_d = row[7]
                items.append({
                    "id": row[0],
                    "name": row[1],
                    "service_name": row[1],
                    "contract_id": row[2],
                    "contract_number": row[3] or "",
                    "client_id": row[4],
                    "client_name": row[5] or "",
                    "due_date": end_d.isoformat() if end_d else None,
                    "end_date": end_d.isoformat() if end_d else None,
                    "start_date": start_d.isoformat() if start_d else None,
                    "notes": row[8] or "",
                    "assigned_to_employee": row[9],
                    "task_guide": row[10],
                    "task_source": "CONTRACT",
                    "item_kind": "contract_service",
                })
            return {
                "status": "success",
                "tab": tab,
                "tasks": items,
                "items": items,
                "count": len(items),
            }
        elif tab == "completed":
            base_select += """
              AND (
                    LOWER(ISNULL(t.Status,'')) IN ('completed','done','closed')
                 OR t.Status = N'مكتملة'
              )
            """
            if completed_source:
                base_select += " AND t.TaskSource = ?"
                params.append(completed_source)
            if not me:
                return {"status": "success", "tab": tab, "source": completed_source or "all",
                        "tasks": [], "count": 0}
            base_select += " AND t.AssignedToEmployee = ?"
            params.append(me)

        base_select += " ORDER BY t.DueDate, t.CreatedAt DESC"
        cur.execute(base_select, tuple(params))
        tasks = []
        for row in cur.fetchall():
            tasks.append({
                "id": str(row[0]),
                "name": row[1],
                "status": row[2],
                "due_date": row[3].isoformat() if row[3] else None,
                "progress": float(row[4] or 0),
                "client_name": row[5],
                "assigned_to": row[6],
                "task_source": row[7],
                "task_type": row[8],
                "source_reference": row[9],
                "assigned_to_employee": row[10],
                "created_by_employee": row[11],
            })
        payload = {"status": "success", "tab": tab, "tasks": tasks, "count": len(tasks)}
        if tab == "completed":
            payload["source"] = completed_source or "all"
        return payload
    except HTTPException:
        raise
    except Exception as e:
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


# ========================================================
# Create/Update/Delete Endpoints for Tasks v2
# ========================================================

class TaskCreateV2(BaseModel):
    task_name: str
    task_type: str = "adhoc"  # 'recurring' or 'adhoc'
    template_id: Optional[str] = None
    client_id: Optional[str] = None
    employee_id: Optional[str] = None
    due_date: Optional[str] = None
    description: Optional[str] = None
    steps: Optional[list] = None  # [{description, weight}, ...]
    source_reference: Optional[str] = None  # e.g. PM_ContractServices.CardGuide
    task_source: Optional[str] = None  # SELF|MANAGER|CONTRACT|CUSTOMER_SERVICE


@router.post("/tasks/create")
def create_new_task(req: TaskCreateV2, request: Request):
    """إنشاء مهمة جديدة"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        task_id = str(uuid.uuid4())
        template_id = req.template_id if req.template_id else None
        custom_steps = req.steps or []
        user = _request_user(request)
        caller_emp = user.get("employee_id")
        role = normalize_role_code(user.get("role_code"))
        assignee = req.employee_id if req.employee_id else None
        source_ref = (req.source_reference or "").strip() or None
        forced_source = (req.task_source or "").strip().upper() or None
        if forced_source and forced_source not in ("SELF", "MANAGER", "CONTRACT", "CUSTOMER_SERVICE"):
            return {"status": "error", "message": "Invalid task_source"}

        # Managers assigning work must pick the employee — otherwise the task never
        # appears under the employee's «من المدير» tab.
        if role in ("HEAD", "DEPARTMENT_MANAGER") and not assignee and forced_source != "CONTRACT":
            return {
                "status": "error",
                "message": "اختر الموظف المسؤول لتعيين المهمة (تظهر له في تاب من المدير)",
            }

        # Employees creating their own task: default assignee = self
        if not assignee and caller_emp and role not in ("HEAD", "DEPARTMENT_MANAGER"):
            assignee = caller_emp
        if not assignee and caller_emp and forced_source == "CONTRACT":
            assignee = caller_emp

        if forced_source:
            task_source = forced_source
        else:
            task_source = _resolve_task_source(
                user.get("role_code"),
                caller_emp,
                assignee,
            )

        if req.task_type == "recurring" and not template_id:
            return {"status": "error", "message": "اختر قالب المهمة المتكررة"}

        if custom_steps:
            total_weight = sum(float(s.get("weight") or 0) for s in custom_steps)
            if abs(total_weight - 100) > 0.01:
                return {"status": "error", "message": f"مجموع أوزان الخطوات يجب أن يكون 100% (حالياً: {total_weight}%)"}

        assignee_name = None
        if assignee:
            cur.execute("SELECT EmployeeName FROM PM_Employees WHERE CardGuide = ?", (assignee,))
            erow = cur.fetchone()
            if erow:
                assignee_name = erow[0]
        
        cur.execute("""
        INSERT INTO PM_Tasks
        (CardGuide, TaskName, TaskTitle, TaskType, TemplateGuide, ClientGuide, 
         AssignedToEmployee, Status, ProgressPercentage, DueDate, Description, AssignedTo,
         TaskSource, SourceReference, CreatedByEmployee)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, CAST(? AS DECIMAL(5,2)), ?, ?, ?, ?, ?, ?)
        """, (task_id, req.task_name, req.task_name, req.task_type,
              template_id,
              req.client_id if req.client_id else None,
              assignee,
              'pending', Decimal("0.00"),
              parse_sql_datetime(req.due_date, "due_date"),
              req.description or '',
              assignee_name or 'system',
              task_source,
              source_ref,
              caller_emp))

        # Prefer explicit steps from the form; otherwise copy from template
        if custom_steps:
            for idx, step in enumerate(custom_steps, 1):
                step_id = str(uuid.uuid4())
                weight = _to_progress(step.get("weight") or 0)
                cur.execute("""
                INSERT INTO PM_TaskSteps
                (CardGuide, TaskGuide, StepNumber, StepDescription, WeightPercentage, IsCompleted)
                VALUES (?, ?, ?, ?, CAST(? AS DECIMAL(5,2)), 0)
                """, (step_id, task_id, idx,
                      step.get("description", f"خطوة {idx}"),
                      weight))
        elif template_id:
            cur.execute("""
            SELECT StepNumber, StepDescription, WeightPercentage
            FROM PM_TaskTemplateSteps
            WHERE TemplateGuide = ?
            ORDER BY StepNumber
            """, (template_id,))
            template_steps = cur.fetchall()
            for step in template_steps:
                step_id = str(uuid.uuid4())
                cur.execute("""
                INSERT INTO PM_TaskSteps
                (CardGuide, TaskGuide, StepNumber, StepDescription, WeightPercentage, IsCompleted)
                VALUES (?, ?, ?, ?, CAST(? AS DECIMAL(5,2)), 0)
                """, (step_id, task_id, step[0], step[1], _to_progress(step[2])))

        # Link back to contract service when created from «مهام العقود»
        if source_ref and task_source == "CONTRACT":
            try:
                _ensure_contract_services_table(conn)
                cur.execute("""
                    UPDATE PM_ContractServices
                    SET TaskGuide = ?, UpdatedAt = GETDATE()
                    WHERE CardGuide = ?
                """, (task_id, source_ref))
            except Exception:
                pass
        
        conn.commit()
        return {
            "status": "success",
            "id": task_id,
            "task_source": task_source,
            "message": "تم إنشاء المهمة بنجاح",
        }
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


@router.patch("/tasks/{task_id}/update")
def update_task(task_id: str, req: TaskCreateV2):
    """تحديث مهمة"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        
        cur.execute("""
        UPDATE PM_Tasks
        SET TaskName = ?, TaskTitle = ?, ClientGuide = ?, 
            AssignedToEmployee = ?, Status = 'pending', DueDate = ?, Description = ?, UpdatedAt = GETDATE()
        WHERE CardGuide = ?
        """, (req.task_name, req.task_name,
              req.client_id if req.client_id else None,
              req.employee_id if req.employee_id else None,
              req.due_date[:10] if req.due_date else None,
              req.description or '',
              task_id))
        
        conn.commit()
        return {"status": "success", "message": "تم تحديث المهمة بنجاح"}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


@router.delete("/tasks/{task_id}")
def delete_task(task_id: str):
    """حذف مهمة"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        
        # حذف الخطوات أولاً
        cur.execute("DELETE FROM PM_TaskSteps WHERE TaskGuide = ?", (task_id,))
        # ثم حذف التذكيرات
        cur.execute("DELETE FROM PM_Reminders WHERE TaskGuide = ?", (task_id,))
        # أخيراً حذف المهمة
        cur.execute("DELETE FROM PM_Tasks WHERE CardGuide = ?", (task_id,))
        
        conn.commit()
        return {"status": "success", "message": "تم حذف المهمة بنجاح"}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


class TemplateCreate(BaseModel):
    template_name: str
    description: Optional[str] = None
    recurrence_type: str = "monthly"  # daily, weekly, monthly, quarterly, yearly
    recurrence_day: int = 1
    steps: Optional[list] = None


@router.post("/task-templates/create")
def create_template(req: TemplateCreate, request: Request):
    """إنشاء قالب مهمة خاص بالموظف الحالي"""
    user = _request_user(request)
    if not user:
        raise HTTPException(401, "Login required")
    me = user.get("employee_id")
    if not me:
        return {"status": "error", "message": "Your user is not linked to an employee profile"}

    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "Database connection failed")
    try:
        _ensure_templates_owner_col(conn)
        cur = conn.cursor()
        template_id = str(uuid.uuid4())
        created_by = user.get("username") or user.get("full_name") or "user"

        cur.execute("""
        INSERT INTO PM_TaskTemplates
        (CardGuide, TemplateName, Description, RecurrenceType, RecurrenceDay, IsActive, CreatedBy, OwnerEmployeeGuide)
        VALUES (?, ?, ?, ?, ?, 1, ?, ?)
        """, (template_id, req.template_name, req.description or '',
              req.recurrence_type, req.recurrence_day, created_by, me))

        if req.steps:
            for idx, step in enumerate(req.steps, 1):
                step_id = str(uuid.uuid4())
                weight = _to_progress(step.get('weight', 100 // max(len(req.steps), 1)))
                cur.execute("""
                INSERT INTO PM_TaskTemplateSteps
                (CardGuide, TemplateGuide, StepNumber, StepDescription, WeightPercentage)
                VALUES (?, ?, ?, ?, CAST(? AS DECIMAL(5,2)))
                """, (step_id, template_id, idx,
                      step.get('description', f'خطوة {idx}'),
                      weight))

        conn.commit()
        return {"status": "success", "id": template_id, "message": "Template created"}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": _sql_error_en(e)}
    finally:
        conn.close()


@router.patch("/task-templates/{template_id}/update")
def update_template(template_id: str, req: TemplateCreate, request: Request):
    """تحديث قالب — للمالك فقط"""
    user = _request_user(request)
    if not user:
        raise HTTPException(401, "Login required")
    me = user.get("employee_id")

    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "Database connection failed")
    try:
        _ensure_templates_owner_col(conn)
        cur = conn.cursor()
        if not _template_owned_by(cur, template_id, me):
            raise HTTPException(403, "You can only edit your own templates")

        cur.execute("""
        UPDATE PM_TaskTemplates
        SET TemplateName = ?, Description = ?, RecurrenceType = ?, RecurrenceDay = ?, UpdatedAt = GETDATE()
        WHERE CardGuide = ? AND OwnerEmployeeGuide = ?
        """, (req.template_name, req.description or '',
              req.recurrence_type, req.recurrence_day, template_id, me))

        if req.steps is not None:
            cur.execute("DELETE FROM PM_TaskTemplateSteps WHERE TemplateGuide = ?", (template_id,))
            for idx, step in enumerate(req.steps, 1):
                step_id = str(uuid.uuid4())
                weight = _to_progress(step.get('weight', 100 // max(len(req.steps), 1)))
                cur.execute("""
                INSERT INTO PM_TaskTemplateSteps
                (CardGuide, TemplateGuide, StepNumber, StepDescription, WeightPercentage)
                VALUES (?, ?, ?, ?, CAST(? AS DECIMAL(5,2)))
                """, (step_id, template_id, idx,
                      step.get('description', f'خطوة {idx}'),
                      weight))

        conn.commit()
        return {"status": "success", "message": "Template updated"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": _sql_error_en(e)}
    finally:
        conn.close()


@router.delete("/task-templates/{template_id}")
def delete_template(template_id: str, request: Request):
    """حذف قالب — للمالك فقط"""
    user = _request_user(request)
    if not user:
        raise HTTPException(401, "Login required")
    me = user.get("employee_id")

    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "Database connection failed")
    try:
        _ensure_templates_owner_col(conn)
        cur = conn.cursor()
        if not _template_owned_by(cur, template_id, me):
            raise HTTPException(403, "You can only delete your own templates")

        cur.execute("DELETE FROM PM_TaskTemplateSteps WHERE TemplateGuide = ?", (template_id,))
        cur.execute(
            "DELETE FROM PM_TaskTemplates WHERE CardGuide = ? AND OwnerEmployeeGuide = ?",
            (template_id, me),
        )

        conn.commit()
        return {"status": "success", "message": "Template deleted"}
    except HTTPException:
        raise
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": _sql_error_en(e)}
    finally:
        conn.close()


class ClientRequestCreate(BaseModel):
    client_id: str
    request_type: str  # document, consultation, analysis, service
    description: str
    priority: int = 2


@router.post("/client-requests/create")
def create_client_request(req: ClientRequestCreate):
    """إنشاء طلب عميل جديد"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        req_id = str(uuid.uuid4())
        
        cur.execute("""
        INSERT INTO PM_ClientRequests
        (CardGuide, ClientGuide, RequestType, Description, Status, Priority, CanBeConvertedToTask, CreatedBy)
        VALUES (?, ?, ?, ?, ?, ?, 1, ?)
        """, (req_id, req.client_id, req.request_type, req.description,
              'pending', req.priority, 'system'))
        
        conn.commit()
        return {"status": "success", "id": req_id, "message": "تم إنشاء الطلب بنجاح"}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


@router.patch("/client-requests/{request_id}/update")
def update_client_request(request_id: str, req: ClientRequestCreate):
    """تحديث طلب عميل"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        
        cur.execute("""
        UPDATE PM_ClientRequests
        SET RequestType = ?, Description = ?, Priority = ?
        WHERE CardGuide = ?
        """, (req.request_type, req.description, req.priority, request_id))
        
        conn.commit()
        return {"status": "success", "message": "تم تحديث الطلب بنجاح"}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


@router.delete("/client-requests/{request_id}")
def delete_client_request(request_id: str):
    """حذف طلب عميل"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM PM_ClientRequests WHERE CardGuide = ?", (request_id,))
        conn.commit()
        return {"status": "success", "message": "تم حذف الطلب بنجاح"}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()


@router.post("/client-requests/{request_id}/convert-to-task")
def convert_request_to_task(request_id: str):
    """تحويل طلب عميل إلى مهمة"""
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "فشل الاتصال")
    try:
        cur = conn.cursor()
        
        # احصل على معلومات الطلب
        cur.execute("""
        SELECT ClientGuide, Description FROM PM_ClientRequests
        WHERE CardGuide = ?
        """, (request_id,))
        
        row = cur.fetchone()
        if not row:
            return {"status": "error", "message": "الطلب غير موجود"}
        
        client_id, description = row[0], row[1]
        task_id = str(uuid.uuid4())
        
        # أنشئ مهمة
        cur.execute("""
        INSERT INTO PM_Tasks
        (CardGuide, TaskName, TaskTitle, TaskType, ClientGuide, Status, Description, AssignedTo)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (task_id, description, description, 'adhoc', client_id,
              'pending', f'محول من طلب عميل: {request_id}', 'system'))
        
        # حدّث حالة الطلب
        cur.execute("""
        UPDATE PM_ClientRequests SET Status = 'converted' WHERE CardGuide = ?
        """, (request_id,))
        
        conn.commit()
        return {"status": "success", "task_id": task_id, "message": "تم تحويل الطلب إلى مهمة"}
    except Exception as e:
        conn.rollback()
        return {"status": "error", "message": str(e)}
    finally:
        conn.close()
