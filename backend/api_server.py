"""
نظام إدارة الممارسة — Practice Management
مكتب محاسبة — مستقل 100% — متصل بـ SQL Server
"""
import os
from fastapi import FastAPI, HTTPException, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from pathlib import Path
import json

# المجلد الجذر للمشروع
BASE_DIR = Path(__file__).resolve().parents[1]
UI_DIR = BASE_DIR / "ui"


class PrettyJSONResponse(JSONResponse):
    def render(self, content) -> bytes:
        return json.dumps(content, indent=2, ensure_ascii=False).encode("utf-8")


app = FastAPI(
    title="نظام إدارة الممارسة — Practice Management",
    version="2.0.0",
    default_response_class=PrettyJSONResponse
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UI_BUILD = "20260720c"


@app.middleware("http")
async def disable_browser_cache(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if (
        path == "/"
        or path.startswith("/modules/")
        or path.startswith("/static/")
        or path.endswith((".html", ".css", ".js"))
    ):
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"
    return response


# دالة الاتصال بقاعدة البيانات
def get_pm_connection():
    try:
        from config import get_connection_string
        import pyodbc
        return pyodbc.connect(get_connection_string(), timeout=10)
    except Exception as e:
        print("خطأ اتصال:", e)
        return None

# تسجيل APIs
from api_pm import router as pm_router
import api_pm
api_pm.init_db(get_pm_connection)
app.include_router(pm_router)

# نظام المصادقة والصلاحيات
from auth import auth_router, init_auth
init_auth(get_pm_connection)
app.include_router(auth_router)

# نظام الإعدادات والتهيئة
from settings import router as settings_router
import settings as settings_module
settings_module.init_settings_db(get_pm_connection())
app.include_router(settings_router)

# بورتال العملاء (الطلبات والتنبيهات والتقارير)
from client_portal import router as client_portal_router
app.include_router(client_portal_router)

# نظام الفوترة والتحصيل
from invoicing import router as invoicing_router
app.include_router(invoicing_router)

# نظام المصروفات
from expenses import router as expenses_router
app.include_router(expenses_router)

# المراسلات وارد/صادر + توجيه خدمة العملاء
from correspondence import router as correspondence_router, init_correspondence
init_correspondence(get_pm_connection)
app.include_router(correspondence_router)

# تداول المستندات + طلبات المستندات
from document_workflow import (
    router as document_workflow_router,
    init_document_workflow,
    ensure_document_workflow_tables,
)
init_document_workflow(get_pm_connection)
app.include_router(document_workflow_router)

# نظام المهام المتكررة والتنبيهات
@app.on_event("startup")
async def startup_event():
    """تهيئة الخدمات عند بدء التطبيق"""
    print("\n" + "="*80)
    print("🚀 بدء تشغيل الخدمات الخلفية".center(80))
    print("="*80 + "\n")

    # جداول تداول/طلبات المستندات
    try:
        conn = get_pm_connection()
        if conn:
            ensure_document_workflow_tables(conn)
            conn.close()
            print("✅ جداول تداول المستندات جاهزة\n")
    except Exception as e:
        print(f"⚠️  تحذير: تهيئة جداول المستندات - {str(e)}\n")
    
    # بدء مجدول المهام المتكررة
    try:
        from task_scheduler import start_scheduler_background
        scheduler_thread = start_scheduler_background()
        print("✅ مجدول المهام المتكررة جاهز\n")
    except Exception as e:
        print(f"⚠️  تحذير: فشل تشغيل المجدول - {str(e)}\n")
    
    # بدء خدمة التنبيهات
    try:
        from notifications_service import start_notifications_background
        notif_thread = start_notifications_background()
        print("✅ خدمة التنبيهات جاهزة\n")
    except Exception as e:
        print(f"⚠️  تحذير: فشل تشغيل التنبيهات - {str(e)}\n")

    # ضمان وجود عمود ربط بورتال العملاء بجدول العملاء الرئيسي
    try:
        from config import get_connection_string
        import pyodbc
        _conn = pyodbc.connect(get_connection_string(), timeout=10)
        _cur = _conn.cursor()
        _cur.execute(
            "IF EXISTS (SELECT * FROM sys.tables WHERE name='client_users') "
            "AND COL_LENGTH('client_users','pm_client_guide') IS NULL "
            "ALTER TABLE client_users ADD pm_client_guide NVARCHAR(50) NULL"
        )
        _conn.commit()
        _conn.close()
        print("✅ عمود ربط بورتال العملاء جاهز\n")
    except Exception as e:
        print(f"⚠️  تحذير: فشل تهيئة عمود بورتال العملاء - {str(e)}\n")

# إعدادات الاتصال
@app.get("/api/pm/settings")
def pm_settings():
    try:
        from config import get_settings
        return get_settings()
    except Exception:
        return {"server": "", "port": 1411, "database": ""}

@app.get("/api/settings/connection")
def api_settings_get():
    try:
        from config import get_settings
        d = get_settings()
        return {"server": d.get("server", ""), "port": d.get("port", 1411), "database": d.get("database", ""), "uid": d.get("uid", ""), "password": d.get("password", "")}
    except Exception:
        return {"server": "", "port": 1411, "database": "", "uid": "", "password": ""}

@app.put("/api/settings/connection")
def api_settings_put(body: dict = Body(default={})):
    p = BASE_DIR / "config" / "settings.json"
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump({
                "server": body.get("server", ""),
                "port": body.get("port", 1411),
                "database": body.get("database", ""),
                "uid": body.get("uid", ""),
                "password": body.get("password", "")
            }, f, indent=2, ensure_ascii=False)
        return {"ok": True}
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/api/settings/test-connection")
def api_settings_test_connection(body: dict = Body(default={})):
    try:
        import pyodbc
        from config import build_connection_string
        s = (body.get("server") or "").strip()
        port = body.get("port", 1411)
        db = (body.get("database") or "").strip()
        uid = (body.get("uid") or "").strip()
        pwd = body.get("password") or ""
        if not s or not db:
            return {"ok": False, "detail": "السيرفر واسم القاعدة مطلوبان"}
        conn_str = build_connection_string(s, port, db, uid, pwd)
        conn = pyodbc.connect(conn_str, timeout=10)
        conn.close()
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "detail": str(e)}

@app.get("/api/health")
def health():
    pm_ok = get_pm_connection() is not None
    return {"status": "ok", "pm_db": pm_ok}

@app.get("/api/pm/reminders")
def get_reminders(limit: int = 10):
    """احصل على التنبيهات المعلقة"""
    try:
        from notifications_service import get_pending_reminders
        reminders = get_pending_reminders(limit)
        return {
            "status": "success",
            "reminders": [
                {
                    "id": r[0],
                    "task_id": r[1],
                    "type": r[2],
                    "message": r[3],
                    "employee": r[4],
                    "time": str(r[5])
                }
                for r in reminders
            ]
        }
    except Exception as e:
        return {"status": "error", "message": str(e), "reminders": []}

# الصفحة الرئيسية
@app.get("/")
def root():
    idx = UI_DIR / "index.html"
    if idx.exists():
        return FileResponse(str(idx))
    return {"message": "Practice Management API", "docs": "/docs"}

@app.get("/approvals-mobile")
@app.get("/mobile/approvals")
def approvals_mobile_page():
    fp = UI_DIR / "approvals-mobile.html"
    if fp.exists():
        return FileResponse(str(fp))
    raise HTTPException(404, "Not found")

@app.get("/app-settings")
@app.get("/settings")
def settings_page():
    fp = UI_DIR / "app_settings.html"
    if fp.exists():
        return FileResponse(str(fp))
    raise HTTPException(404, "Not found")

@app.get("/dashboard")
def dashboard_page():
    fp = UI_DIR / "dashboard.html"
    if fp.exists():
        return FileResponse(str(fp))
    raise HTTPException(404, "Not found")

@app.get("/portal")
@app.get("/client-login")
@app.get("/client-portal-login")
def client_portal_login_page():
    """بوابة دخول العملاء الخارجية (منفصلة عن نظام المكتب)."""
    fp = UI_DIR / "client-portal-login.html"
    if fp.exists():
        return FileResponse(str(fp))
    raise HTTPException(404, "Not found")

# ملفات ثابتة — يجب أن تكون في النهاية بعد جميع الـ routes
if UI_DIR.exists():
    modules_dir = UI_DIR / "modules"
    if modules_dir.exists():
        app.mount("/modules", StaticFiles(directory=str(modules_dir)), name="modules")
    app.mount("/static", StaticFiles(directory=str(UI_DIR)), name="static")
