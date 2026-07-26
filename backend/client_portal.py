"""
Client Portal APIs
For client request management, notifications, and reports
"""
from fastapi import APIRouter, HTTPException, Query, Body, UploadFile, File, Form
from pydantic import BaseModel
from datetime import datetime
from pathlib import Path
import hashlib
import re
import secrets
import string
import uuid
import pyodbc
from typing import Optional, List

# Request Models
class ClientRequestCreate(BaseModel):
    client_id: int
    title: str
    description: str
    request_type: str = "general"
    priority: str = "normal"
    attachment_url: Optional[str] = None
    drive_link: Optional[str] = None
    contact_email: Optional[str] = None
    attachment_name: Optional[str] = None
    submitted_by: Optional[int] = None

class NotificationCreate(BaseModel):
    client_user_id: int
    notification_type: str
    title: str
    body: str
    action_url: str = None

class ReportCreate(BaseModel):
    client_id: int
    title: str
    report_type: str
    file_url: str
    file_size: int
    visibility: str = "private"

class ClientAccessCreate(BaseModel):
    client_id: int
    full_name: str
    username: str
    email: Optional[str] = None
    phone: Optional[str] = None
    temporary_password: Optional[str] = None

class ClientLogin(BaseModel):
    username: str
    password: str

router = APIRouter(prefix="/api/client-portal", tags=["Client Portal"])

BASE_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BASE_DIR / "ui" / "assets" / "client-portal-uploads"
UPLOAD_URL_PREFIX = "/static/assets/client-portal-uploads"

def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def _generate_temp_password(length: int = 10) -> str:
    chars = string.ascii_letters + string.digits + "@#$_-"
    return "".join(secrets.choice(chars) for _ in range(length))

def _normalize_notification_text(value: Optional[str], fallback: str) -> str:
    text = (value or "").strip()
    if not text:
        return fallback
    # If there are no readable letters and the value is mostly replacement symbols, use fallback.
    has_letters = re.search(r"[A-Za-z\u0600-\u06FF]", text) is not None
    if not has_letters and re.search(r"[\?\u061F\uFFFD]", text):
        return fallback
    q_like_count = sum(ch in {"?", "؟", "�"} for ch in text)
    if q_like_count >= 2 and q_like_count / max(len(text), 1) >= 0.2:
        return fallback
    return text

def _is_valid_email(value: str) -> bool:
    return re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", value or "") is not None

def _is_valid_http_url(value: str) -> bool:
    return re.match(r"^https?://", value or "", re.IGNORECASE) is not None

def get_db_connection():
    """Get database connection"""
    try:
        from config import get_connection_string
        import pyodbc
        conn = pyodbc.connect(get_connection_string(), timeout=10)
        return conn
    except Exception as e:
        print(f"Connection error: {e}")
        return None

# ============= CLIENT REQUESTS =============

@router.post("/requests")
async def create_client_request(request_data: ClientRequestCreate):
    """Create a new client request"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()

        drive_link = (request_data.drive_link or "").strip() if request_data.drive_link else ""
        contact_email = (request_data.contact_email or "").strip() if request_data.contact_email else ""
        attachment_url = (request_data.attachment_url or "").strip() if request_data.attachment_url else ""

        if drive_link and not _is_valid_http_url(drive_link):
            raise HTTPException(status_code=400, detail="Drive link must start with http:// or https://")

        if contact_email and not _is_valid_email(contact_email):
            raise HTTPException(status_code=400, detail="Invalid contact email format")

        chosen_attachment = attachment_url or drive_link or None

        normalized_description = (request_data.description or "").strip()
        if request_data.attachment_name:
            normalized_description += f"\n\nملف مرفق: {request_data.attachment_name.strip()}"
        if drive_link:
            normalized_description += f"\nرابط Google Drive: {drive_link}"
        if contact_email:
            normalized_description += f"\nبريد التواصل: {contact_email}"
        
        cursor.execute("""
            INSERT INTO client_requests 
            (client_id, submitted_by, request_type, title, description, priority, attachment_url, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', GETDATE(), GETDATE())
        """, (
            request_data.client_id,
            request_data.submitted_by,
            request_data.request_type,
            request_data.title,
            normalized_description,
            request_data.priority,
            chosen_attachment,
        ))
        
        cursor.execute("SELECT @@IDENTITY")
        request_id = cursor.fetchone()[0]
        conn.commit()

        # Auto-create وارد correspondence for Customer Service desk
        try:
            from correspondence import create_inbound_from_portal
            create_inbound_from_portal(
                conn,
                portal_request_id=int(request_id),
                portal_client_id=int(request_data.client_id),
                subject=request_data.title,
                body=normalized_description,
                priority=request_data.priority or "normal",
            )
        except Exception as corr_err:
            print(f"Warning: correspondence inbound not created: {corr_err}")
        
        return {
            "status": "success",
            "message": "Request created successfully",
            "request_id": request_id,
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/requests")
async def list_client_requests(
    client_id: int = None,
    status: str = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100)
):
    """List client requests with optional filtering"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        query = "SELECT id, client_id, submitted_by, title, description, priority, attachment_url, status, created_at, updated_at, due_date, response_notes, responded_at FROM client_requests WHERE 1=1"
        params = []
        
        if client_id:
            query += " AND client_id = ?"
            params.append(client_id)
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        query += " ORDER BY created_at DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
        params.extend([skip, limit])
        
        cursor.execute(query, params)
        
        requests = []
        for row in cursor.fetchall():
            requests.append({
                "id": row[0],
                "client_id": row[1],
                "submitted_by": row[2],
                "title": row[3],
                "description": row[4],
                "priority": row[5],
                "attachment_url": row[6],
                "status": row[7],
                "created_at": row[8].isoformat() if row[8] else None,
                "updated_at": row[9].isoformat() if row[9] else None,
                "due_date": row[10].isoformat() if row[10] else None,
                "response_notes": row[11],
                "responded_at": row[12].isoformat() if row[12] else None
            })
        
        return {
            "status": "success",
            "data": requests,
            "count": len(requests)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/requests/{request_id}")
async def get_client_request(request_id: int):
    """Get a specific client request"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, client_id, title, description, priority, status, 
                     attachment_url, created_at, updated_at, due_date, response_notes, responded_at
            FROM client_requests
            WHERE id = ?
        """, (request_id,))
        
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Request not found")
        
        return {
            "status": "success",
            "data": {
                "id": row[0],
                "client_id": row[1],
                "title": row[2],
                "description": row[3],
                "priority": row[4],
                "status": row[5],
                "attachment_url": row[6],
                "created_at": row[7].isoformat() if row[7] else None,
                "updated_at": row[8].isoformat() if row[8] else None,
                "due_date": row[9].isoformat() if row[9] else None,
                "response_notes": row[10],
                "responded_at": row[11].isoformat() if row[11] else None
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.put("/requests/{request_id}")
async def update_client_request(
    request_id: int,
    status: str = None,
    response_notes: str = None,
    priority: str = None
):
    """Update a client request"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        updates = []
        params = []
        
        if status:
            updates.append("status = ?")
            params.append(status)
        
        if response_notes:
            updates.append("response_notes = ?")
            params.append(response_notes)
            updates.append("responded_at = GETDATE()")
        
        if priority:
            updates.append("priority = ?")
            params.append(priority)
        
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")
        
        updates.append("updated_at = GETDATE()")
        params.append(request_id)
        
        query = f"UPDATE client_requests SET {', '.join(updates)} WHERE id = ?"
        cursor.execute(query, params)
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Request not found")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Request updated successfully"
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.delete("/requests/{request_id}")
async def delete_client_request(request_id: int):
    """Delete a client request"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM client_requests WHERE id = ?", (request_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Request not found")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Request deleted successfully"
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

# ============= NOTIFICATIONS =============

@router.post("/notifications")
async def create_notification(notif_data: NotificationCreate):
    """Create a notification for a client user"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO client_notifications 
            (client_user_id, notification_type, title, body, action_url, sent_at, is_read, created_at)
            VALUES (?, ?, ?, ?, ?, GETDATE(), 0, GETDATE())
        """, (notif_data.client_user_id, notif_data.notification_type, notif_data.title, notif_data.body, notif_data.action_url))
        
        cursor.execute("SELECT @@IDENTITY")
        notification_id = cursor.fetchone()[0]
        conn.commit()
        
        return {
            "status": "success",
            "message": "Notification created successfully",
            "notification_id": notification_id
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.post("/login")
async def client_login(payload: ClientLogin):
    """تسجيل دخول عميل من البورتال الخارجي. يستخدم استعلامات معلمة بالكامل ضد حقن SQL."""
    username = (payload.username or "").strip()
    password = payload.password or ""
    if not username or not password:
        raise HTTPException(status_code=400, detail="أدخل اسم المستخدم وكلمة المرور")

    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")

    try:
        cursor = conn.cursor()
        # استعلام معلم (?) — لا يتم دمج أي إدخال من المستخدم في نص SQL
        try:
            cursor.execute(
                "SELECT id, client_id, password_hash, full_name, is_active, pm_client_guide "
                "FROM client_users WHERE username = ?",
                (username,),
            )
            row = cursor.fetchone()
            client_guide = str(row[5]) if (row and row[5]) else None
        except Exception:
            # قواعد بيانات قديمة بدون عمود pm_client_guide
            cursor.execute(
                "SELECT id, client_id, password_hash, full_name, is_active "
                "FROM client_users WHERE username = ?",
                (username,),
            )
            row = cursor.fetchone()
            client_guide = None

        # رسالة موحدة لتفادي كشف وجود المستخدم من عدمه
        invalid = HTTPException(status_code=401, detail="اسم المستخدم أو كلمة المرور غير صحيحة")
        if not row:
            raise invalid

        user_id, client_id, password_hash, full_name, is_active = row[0], row[1], row[2], row[3], row[4]
        if not is_active:
            raise HTTPException(status_code=403, detail="الحساب موقوف. تواصل مع المكتب.")
        if not password_hash or _hash_password(password) != password_hash:
            raise invalid

        try:
            cursor.execute("UPDATE client_users SET last_login = GETDATE() WHERE id = ?", (user_id,))
            conn.commit()
        except Exception:
            pass

        return {
            "status": "success",
            "client_user_id": int(user_id),
            "client_id": int(client_id),
            "full_name": full_name,
            "pm_client_guide": client_guide,
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.post("/users/create-access")
async def create_client_access(payload: ClientAccessCreate):
    """Create a client portal user and return username/password package for sharing."""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")

    try:
        cursor = conn.cursor()
        password_plain = payload.temporary_password or _generate_temp_password()
        password_hash = _hash_password(password_plain)

        cursor.execute("""
            INSERT INTO client_users
            (client_id, username, email, password_hash, full_name, phone, role, is_active, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, 'client', 1, GETDATE(), GETDATE())
        """, (
            payload.client_id,
            payload.username,
            payload.email,
            password_hash,
            payload.full_name,
            payload.phone,
        ))

        cursor.execute("SELECT @@IDENTITY")
        user_id = cursor.fetchone()[0]
        conn.commit()

        login_url = "/modules/pm-client-portal/index.html"
        message = (
            f"مرحباً {payload.full_name}\n"
            f"تم إنشاء حسابك في بورتال العملاء.\n"
            f"اسم المستخدم: {payload.username}\n"
            f"كلمة المرور المؤقتة: {password_plain}\n"
            f"رابط الدخول: {login_url}\n"
            "يرجى تغيير كلمة المرور بعد أول تسجيل دخول."
        )

        return {
            "status": "success",
            "user_id": user_id,
            "username": payload.username,
            "temporary_password": password_plain,
            "login_url": login_url,
            "message_template": message,
        }
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/notifications/{user_id}")
async def get_user_notifications(
    user_id: int,
    unread_only: bool = False,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50)
):
    """Get notifications for a client user"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        query = """
            SELECT id, notification_type, title, body, action_type, action_url, sent_at, is_read, created_at
            FROM client_notifications
            WHERE client_user_id = ?
        """
        params = [user_id]
        
        if unread_only:
            query += " AND is_read = 0"
        
        query += " ORDER BY created_at DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
        params.extend([skip, limit])
        
        cursor.execute(query, params)
        
        notifications = []
        for row in cursor.fetchall():
            safe_title = _normalize_notification_text(row[2], "تعليمات من المكتب")
            safe_body = _normalize_notification_text(row[3], "تم إرسال تعليمات جديدة. يرجى المتابعة.")
            notifications.append({
                "id": row[0],
                "type": row[1],
                "title": safe_title,
                "body": safe_body,
                "action_type": row[4],
                "action_url": row[5],
                "sent_at": row[6].isoformat() if row[6] else None,
                "is_read": bool(row[7]),
                "created_at": row[8].isoformat() if row[8] else None
            })
        
        return {
            "status": "success",
            "data": notifications,
            "count": len(notifications)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.put("/notifications/{notification_id}/mark-read")
async def mark_notification_read(notification_id: int):
    """Mark a notification as read"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE client_notifications
            SET is_read = 1, read_at = GETDATE()
            WHERE id = ?
        """, (notification_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Notification not found")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Notification marked as read"
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

# ============= REPORTS =============

@router.post("/reports")
async def create_report(report_data: ReportCreate):
    """Create a new report for client"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO client_reports 
            (client_id, title, report_type, file_url, file_size, visibility, can_download, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 1, GETDATE())
        """, (report_data.client_id, report_data.title, report_data.report_type, report_data.file_url, report_data.file_size, report_data.visibility))
        
        cursor.execute("SELECT @@IDENTITY")
        report_id = cursor.fetchone()[0]
        conn.commit()
        
        return {
            "status": "success",
            "message": "Report created successfully",
            "report_id": report_id
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/reports/{client_id}")
async def get_client_reports(
    client_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50)
):
    """Get reports for a client (portal table + office documents linked to the same client)."""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, title, report_type, file_url, file_size, visibility, created_at, viewed_at, downloaded_at
            FROM client_reports
            WHERE client_id = ?
            ORDER BY created_at DESC
        """, (client_id,))
        
        reports = []
        seen_urls = set()
        for row in cursor.fetchall():
            url = row[3] or ""
            seen_urls.add(url)
            reports.append({
                "id": row[0],
                "title": row[1],
                "type": row[2],
                "file_url": row[3],
                "file_size": row[4],
                "visibility": row[5],
                "created_at": row[6].isoformat() if row[6] else None,
                "viewed_at": row[7].isoformat() if row[7] else None,
                "downloaded_at": row[8].isoformat() if row[8] else None,
                "source": "portal"
            })

        # أضف مستندات المكتب المرتبطة بنفس العميل (إن لم تكن منشورة مسبقاً)
        try:
            cursor.execute(
                "SELECT TOP 1 pm_client_guide FROM client_users WHERE client_id = ?",
                (client_id,),
            )
            grow = cursor.fetchone()
            if grow and grow[0]:
                cursor.execute("""
                    SELECT CardGuide, DocumentName, DocumentType, DriveWebLink, FileSize, UploadedAt
                    FROM PM_Documents
                    WHERE CONVERT(NVARCHAR(50), ClientGuide) = ?
                    ORDER BY UploadedAt DESC
                """, (str(grow[0]),))
                for row in cursor.fetchall():
                    url = row[3] or ""
                    if url and url in seen_urls:
                        continue
                    reports.append({
                        "id": f"doc-{row[0]}",
                        "title": row[1],
                        "type": row[2] or "document",
                        "file_url": url or None,
                        "file_size": row[4],
                        "visibility": "client",
                        "created_at": row[5].isoformat() if row[5] else None,
                        "viewed_at": None,
                        "downloaded_at": None,
                        "source": "office"
                    })
        except Exception:
            pass

        reports = reports[skip: skip + limit]
        
        return {
            "status": "success",
            "data": reports,
            "count": len(reports)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.put("/reports/{report_id}/track-download")
async def track_report_download(report_id: int):
    """Track report download"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE client_reports
            SET downloaded_at = GETDATE()
            WHERE id = ?
        """, (report_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Report not found")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Download tracked successfully"
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.post("/uploads")
async def upload_client_asset(
    file: UploadFile = File(...),
    client_id: Optional[int] = None,
    client_guide: Optional[str] = None,
    document_name: Optional[str] = Form(None),
    document_type: Optional[str] = Form(None),
):
    """Upload a client file, return a public URL, and register it in office documents when name/type are provided."""
    try:
        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

        original_name = file.filename or "upload"
        extension = Path(original_name).suffix.lower()
        safe_name = f"{uuid.uuid4().hex}{extension}"
        target_path = UPLOAD_DIR / safe_name

        content = await file.read()
        with open(target_path, "wb") as target_file:
            target_file.write(content)

        file_url = f"{UPLOAD_URL_PREFIX}/{safe_name}"
        doc_name = (document_name or "").strip() or None
        doc_type = (document_type or "").strip() or None
        result = {
            "status": "success",
            "file_name": original_name,
            "document_name": doc_name or original_name,
            "document_type": doc_type,
            "file_url": file_url,
            "file_size": len(content),
            "mime_type": file.content_type,
            "saved_to_office": False,
        }

        # تسجيل في أرشيف المكتب فقط عند إدخال اسم ونوع مستند (من تبويب رفع الملفات)
        resolved_guide = (client_guide or "").strip() or None
        portal_client_id = client_id
        if doc_name and doc_type:
            conn = get_db_connection()
            if conn:
                try:
                    cursor = conn.cursor()
                    if not resolved_guide and portal_client_id:
                        cursor.execute(
                            "SELECT TOP 1 pm_client_guide FROM client_users WHERE client_id = ?",
                            (portal_client_id,),
                        )
                        grow = cursor.fetchone()
                        if grow and grow[0]:
                            resolved_guide = str(grow[0])
                    if resolved_guide and not portal_client_id:
                        cursor.execute(
                            "SELECT TOP 1 client_id FROM client_users WHERE pm_client_guide = ?",
                            (resolved_guide,),
                        )
                        crow = cursor.fetchone()
                        if crow:
                            portal_client_id = int(crow[0])

                    if resolved_guide:
                        doc_id = str(uuid.uuid4())
                        cursor.execute("""
                            INSERT INTO PM_Documents
                            (CardGuide, ClientGuide, DocumentName, DocumentType, DriveWebLink, FileSize, UploadedBy)
                            VALUES (?, ?, ?, ?, ?, ?, ?)
                        """, (
                            doc_id,
                            resolved_guide,
                            doc_name,
                            doc_type,
                            file_url,
                            len(content),
                            "client_portal",
                        ))
                        result["saved_to_office"] = True
                        result["document_id"] = doc_id

                    conn.commit()
                except Exception as e:
                    try:
                        conn.rollback()
                    except Exception:
                        pass
                    result["office_error"] = str(e)
                finally:
                    try:
                        conn.close()
                    except Exception:
                        pass

        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/reports/{report_id}")
async def delete_report(report_id: int):
    """Delete a report"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM client_reports WHERE id = ?", (report_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Report not found")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Report deleted successfully"
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

# ============= STATS =============

@router.get("/stats/{client_id}")
async def get_portal_stats(client_id: int):
    """Get portal statistics for a client"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        # Count requests
        cursor.execute("SELECT COUNT(*) FROM client_requests WHERE client_id = ?", (client_id,))
        total_requests = cursor.fetchone()[0]
        
        # Count unresolved requests
        cursor.execute(
            "SELECT COUNT(*) FROM client_requests WHERE client_id = ? AND status != 'resolved'",
            (client_id,)
        )
        pending_requests = cursor.fetchone()[0]
        
        # Count users
        cursor.execute("SELECT COUNT(*) FROM client_users WHERE client_id = ?", (client_id,))
        total_users = cursor.fetchone()[0]
        
        # Count reports
        cursor.execute("SELECT COUNT(*) FROM client_reports WHERE client_id = ?", (client_id,))
        total_reports = cursor.fetchone()[0]
        
        return {
            "status": "success",
            "data": {
                "total_requests": total_requests,
                "pending_requests": pending_requests,
                "total_users": total_users,
                "total_reports": total_reports
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass
