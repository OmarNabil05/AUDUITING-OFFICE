"""
Employee problem reports — POST create, GET by id / pending.
Agent-facing GETs accept office JWT or PROBLEMS_AGENT_TOKEN.
"""
from __future__ import annotations

import json
import logging
import os
import secrets
import uuid
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.security import HTTPAuthorizationCredentials

from auth import get_current_user, require_auth, security
from cursor_webhook import dispatch_cursor_notify

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/pm/problems", tags=["Problems"])

_get_connection = None

# Map UI codes (and Arabic labels) → stored Arabic values
_TYPE_MAP = {
    "bug": "مشكلة / خطأ",
    "suggestion": "اقتراح",
    "improvement": "تحسين",
    "other": "أخرى",
    "مشكلة / خطأ": "مشكلة / خطأ",
    "اقتراح": "اقتراح",
    "تحسين": "تحسين",
    "أخرى": "أخرى",
}

_PRIORITY_MAP = {
    "normal": "عادي",
    "important": "مهم",
    "urgent": "عاجل",
    "عادي": "عادي",
    "مهم": "مهم",
    "عاجل": "عاجل",
}

_ALLOWED_IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
_MAX_SCREENSHOT_BYTES = 5 * 1024 * 1024  # 5 MB

_UPLOAD_DIR = Path(__file__).resolve().parents[1] / "ui" / "assets" / "problem-screenshots"
_UPLOAD_URL_PREFIX = "/static/assets/problem-screenshots"


def init_problems(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn


def _conn():
    if not _get_connection:
        raise HTTPException(500, "تعذر إرسال البلاغ. حاول مرة أخرى.")
    conn = _get_connection()
    if not conn:
        raise HTTPException(500, "تعذر إرسال البلاغ. حاول مرة أخرى.")
    return conn


def _safe_error():
    raise HTTPException(500, "تعذر إرسال البلاغ. حاول مرة أخرى.")


def get_problems_agent_token() -> str:
    env = (os.environ.get("PROBLEMS_AGENT_TOKEN") or "").strip()
    if env:
        return env
    try:
        from config import BASE_DIR
        path = os.path.join(BASE_DIR, "config", "settings.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return (data.get("problems_agent_token") or "").strip()
    except Exception:
        pass
    return ""


def require_problems_reader(
    request: Request,
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """
    Allow either a logged-in office user (JWT) or the server-side agent token.
    Agent token: Authorization Bearer <token> or X-Problems-Agent-Token.
    """
    user = get_current_user(request, credentials)
    if user:
        return {"auth": "user", "user": user}

    configured = get_problems_agent_token()
    if not configured:
        raise HTTPException(401, "مطلوب تسجيل الدخول")

    presented = ""
    if credentials and credentials.credentials:
        presented = credentials.credentials.strip()
    if not presented:
        presented = (request.headers.get("X-Problems-Agent-Token") or "").strip()

    if presented and secrets.compare_digest(presented, configured):
        return {"auth": "agent", "user": None}

    raise HTTPException(401, "مطلوب تسجيل الدخول")


def _normalize_type(raw: Optional[str]) -> str:
    key = (raw or "").strip()
    mapped = _TYPE_MAP.get(key)
    if not mapped:
        raise HTTPException(400, "نوع البلاغ غير صالح")
    return mapped


def _normalize_priority(raw: Optional[str]) -> str:
    key = (raw or "").strip()
    mapped = _PRIORITY_MAP.get(key)
    if not mapped:
        raise HTTPException(400, "الأولوية غير صالحة")
    return mapped


def _parse_context(raw: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    """Returns (context_json_str, application_version)."""
    if raw is None or str(raw).strip() == "":
        return None, None
    text = str(raw).strip()
    try:
        obj = json.loads(text)
    except Exception:
        raise HTTPException(400, "بيانات السياق غير صالحة")
    if not isinstance(obj, dict):
        raise HTTPException(400, "بيانات السياق غير صالحة")
    # Re-serialize to a clean JSON string (no arbitrary non-JSON junk)
    clean = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    app_ver = obj.get("appVersion") or obj.get("applicationVersion") or None
    if app_ver is not None:
        app_ver = str(app_ver).strip()[:50] or None
    return clean, app_ver


def _ext_from_bytes(content: bytes, content_type: Optional[str], filename: Optional[str]) -> str:
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"GIF87a") or content.startswith(b"GIF89a"):
        return ".gif"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"

    ctype = (content_type or "").lower().split(";")[0].strip()
    by_type = {
        "image/jpeg": ".jpg",
        "image/jpg": ".jpg",
        "image/png": ".png",
        "image/gif": ".gif",
        "image/webp": ".webp",
    }
    if ctype in by_type:
        return by_type[ctype]

    if filename:
        ext = Path(filename).suffix.lower()
        if ext in _ALLOWED_IMAGE_EXT:
            return ".jpg" if ext == ".jpeg" else ext

    raise HTTPException(400, "يرجى اختيار صورة فقط")


async def _save_screenshot(file: UploadFile) -> str:
    content = await file.read()
    if not content:
        raise HTTPException(400, "ملف الصورة فارغ")
    if len(content) > _MAX_SCREENSHOT_BYTES:
        raise HTTPException(400, "حجم الصورة كبير جداً")

    ext = _ext_from_bytes(content, file.content_type, file.filename)
    if ext not in _ALLOWED_IMAGE_EXT and ext != ".jpeg":
        raise HTTPException(400, "يرجى اختيار صورة فقط")

    _UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex}{ext}"
    path = _UPLOAD_DIR / safe_name
    with open(path, "wb") as out:
        out.write(content)
    return f"{_UPLOAD_URL_PREFIX}/{safe_name}"


def _resolve_employee_guide(cur, user_guide: str) -> Optional[str]:
    cur.execute(
        "SELECT EmployeeGuide FROM PM_Users WHERE CardGuide = ?",
        (user_guide,),
    )
    row = cur.fetchone()
    if not row or not row[0]:
        return None
    return str(row[0])


def _row_to_problem(row) -> dict[str, Any]:
    # ProblemId, Description, ProblemType, Priority, ScreenshotPath,
    # ApplicationVersion, ContextJson, Status, CreatedAt, UpdatedAt,
    # UserGuide, EmployeeGuide
    ctx = row[6]
    if ctx is not None and not isinstance(ctx, str):
        ctx = str(ctx)
    return {
        "problemId": str(row[0]),
        "description": row[1],
        "problemType": row[2],
        "priority": row[3],
        "screenshotPath": row[4],
        "applicationVersion": row[5],
        "contextJson": ctx,
        "status": row[7],
        "createdAt": row[8].isoformat() if row[8] else None,
        "updatedAt": row[9].isoformat() if row[9] else None,
        "userGuide": str(row[10]) if row[10] else None,
        "employeeGuide": str(row[11]) if row[11] else None,
    }


@router.post("")
@router.post("/")
async def create_problem(
    background_tasks: BackgroundTasks,
    description: str = Form(...),
    type: str = Form(...),
    priority: str = Form(...),
    context: Optional[str] = Form(None),
    screenshot: Optional[UploadFile] = File(None),
    user: dict = Depends(require_auth),
):
    desc = (description or "").strip()
    if not desc:
        raise HTTPException(400, "يرجى كتابة وصف المشكلة")

    problem_type = _normalize_type(type)
    problem_priority = _normalize_priority(priority)
    context_json, app_version = _parse_context(context)

    user_guide = (user.get("user_id") or "").strip()
    if not user_guide:
        raise HTTPException(401, "مطلوب تسجيل الدخول")

    screenshot_path = None
    if screenshot is not None and (screenshot.filename or screenshot.content_type):
        # Empty optional file inputs sometimes still send a part
        try:
            peek = await screenshot.read(1)
            await screenshot.seek(0)
        except Exception:
            peek = b""
        if peek or (screenshot.filename and screenshot.filename.strip()):
            screenshot_path = await _save_screenshot(screenshot)

    conn = _conn()
    try:
        cur = conn.cursor()
        employee_guide = _resolve_employee_guide(cur, user_guide)

        cur.execute(
            """
            INSERT INTO PM_Problems (
                UserGuide, EmployeeGuide, Description, ProblemType, Priority,
                ScreenshotPath, ApplicationVersion, ContextJson,
                CursorNotifyStatus, CursorNotifyAttempts
            )
            OUTPUT INSERTED.ProblemId
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, N'Pending', 0)
            """,
            (
                user_guide,
                employee_guide,
                desc,
                problem_type,
                problem_priority,
                screenshot_path,
                app_version,
                context_json,
            ),
        )
        row = cur.fetchone()
        conn.commit()
        if not row or not row[0]:
            logger.error("PM_Problems insert returned no ProblemId")
            _safe_error()
        problem_id = str(row[0])
        # Employee success must not depend on Cursor availability
        background_tasks.add_task(dispatch_cursor_notify, problem_id, _get_connection)
        return {"success": True, "problemId": problem_id}
    except HTTPException:
        raise
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        logger.exception("PM_Problems insert failed: %s", e)
        _safe_error()
    finally:
        try:
            conn.close()
        except Exception:
            pass


@router.get("/pending")
def list_pending_problems(auth: dict = Depends(require_problems_reader)):
    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ProblemId, Description, ProblemType, Priority, ScreenshotPath,
                   ApplicationVersion, ContextJson, Status, CreatedAt, UpdatedAt,
                   UserGuide, EmployeeGuide
            FROM PM_Problems
            WHERE Status = N'New'
            ORDER BY CreatedAt ASC
            """
        )
        rows = cur.fetchall()
        return {
            "success": True,
            "count": len(rows),
            "problems": [_row_to_problem(r) for r in rows],
        }
    except Exception as e:
        logger.exception("PM_Problems pending failed: %s", e)
        raise HTTPException(500, "تعذر جلب البلاغات")
    finally:
        try:
            conn.close()
        except Exception:
            pass


@router.get("/{problem_id}")
def get_problem(problem_id: str, auth: dict = Depends(require_problems_reader)):
    pid = (problem_id or "").strip()
    try:
        uuid.UUID(pid)
    except Exception:
        raise HTTPException(400, "معرف البلاغ غير صالح")

    conn = _conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT ProblemId, Description, ProblemType, Priority, ScreenshotPath,
                   ApplicationVersion, ContextJson, Status, CreatedAt, UpdatedAt,
                   UserGuide, EmployeeGuide
            FROM PM_Problems
            WHERE ProblemId = ?
            """,
            (pid,),
        )
        row = cur.fetchone()
        if not row:
            raise HTTPException(404, "البلاغ غير موجود")
        return {"success": True, "problem": _row_to_problem(row)}
    except HTTPException:
        raise
    except Exception as e:
        logger.exception("PM_Problems get failed: %s", e)
        raise HTTPException(500, "تعذر جلب البلاغ")
    finally:
        try:
            conn.close()
        except Exception:
            pass
