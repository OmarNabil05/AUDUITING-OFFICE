"""
نظام إدارة الممارسة — Practice Management
مكتب محاسبة — مستقل 100% — متصل بـ SQL Server
"""
import os
import sys
from fastapi import FastAPI, HTTPException, Body
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.requests import Request
from pathlib import Path
import json

# المجلد الجذر — يدعم التشغيل من المصدر أو من ملف exe (PyInstaller)
def _resolve_roots():
    if getattr(sys, "frozen", False):
        app_root = Path(sys.executable).resolve().parent
        bundle = Path(getattr(sys, "_MEIPASS", str(app_root)))
    else:
        app_root = Path(__file__).resolve().parents[1]
        bundle = app_root
    return app_root, bundle


APP_ROOT, BUNDLE_ROOT = _resolve_roots()
BASE_DIR = APP_ROOT
UI_DIR = BUNDLE_ROOT / "ui"
# Fallback: ui next to exe (onedir copy)
if not UI_DIR.exists():
    alt = APP_ROOT / "ui"
    if alt.exists():
        UI_DIR = alt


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

UI_BUILD = "20260802a"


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
from auth import auth_router, init_auth, verify_token
init_auth(get_pm_connection)
app.include_router(auth_router)

# الموظفون والمستخدمون (هوية موحّدة)
from people import router as people_router, init_people
init_people(get_pm_connection)
app.include_router(people_router)

# إدارة فريق القسم
from management import router as management_router, init_management
init_management(get_pm_connection)
app.include_router(management_router)

# بلاغات الموظفين
from problems import router as problems_router, init_problems
init_problems(get_pm_connection)
app.include_router(problems_router)


@app.middleware("http")
async def require_office_auth(request: Request, call_next):
    """Protect office APIs. Portal + login + static remain public.
    Accepts Authorization Bearer or pm_auth_token cookie (same-origin modules).
    """
    path = request.url.path
    if request.method == "OPTIONS":
        return await call_next(request)
    if not path.startswith("/api/"):
        return await call_next(request)
    if path.startswith("/api/auth/login"):
        return await call_next(request)
    if path.startswith("/api/client-portal"):
        return await call_next(request)
    if path in ("/api/health", "/api/pm/settings") or path.startswith("/api/settings"):
        return await call_next(request)
    # Problems API: route-level auth (JWT for POST; JWT or agent token for GET)
    if path.startswith("/api/pm/problems"):
        return await call_next(request)
    if (
        path.startswith("/api/pm")
        or path.startswith("/api/auth")
        or path.startswith("/api/expenses")
        or path.startswith("/api/invoicing")
    ):
        auth_header = request.headers.get("authorization") or request.headers.get("Authorization") or ""
        token = ""
        if auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1].strip()
        if not token:
            token = request.cookies.get("pm_auth_token") or ""
        user = verify_token(token) if token else None
        if not user:
            return JSONResponse({"detail": "مطلوب تسجيل الدخول"}, status_code=401)
        request.state.user = user
    return await call_next(request)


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

    # Phase 2 identity migration (roles + 1:1 user↔employee)
    try:
        from phase2_identity import run_phase2_identity_migration
        conn = get_pm_connection()
        if conn:
            report = run_phase2_identity_migration(conn)
            conn.close()
            print("✅ ترحيل الهوية Phase 2 جاهز")
            print(f"   أدوار: {len(report.get('roles_ensured', []))}")
            print(f"   إعادة تعيين أدوار: {len(report.get('users_role_mapped', []))}")
            print(f"   ربط موظفين: {len(report.get('users_employee_linked', []))}")
            print(f"   موظفون بلا دخول: {len(report.get('employees_without_login', []))}\n")
    except Exception as e:
        print(f"⚠️  تحذير: ترحيل الهوية Phase 2 - {str(e)}\n")

    # Role → Allowed Pages (editable, including HEAD)
    try:
        from role_pages import ensure_role_pages_table, init_role_pages
        init_role_pages(get_pm_connection)
        conn = get_pm_connection()
        if conn:
            rp = ensure_role_pages_table(conn)
            conn.close()
            print("✅ جداول صفحات الأدوار جاهزة")
            if rp.get("seeded_roles"):
                print(f"   تهيئة أدوار: {', '.join(rp['seeded_roles'])}\n")
            else:
                print("   (صفحات الأدوار موجودة مسبقاً)\n")
    except Exception as e:
        print(f"⚠️  تحذير: صفحات الأدوار - {str(e)}\n")

    # Phase 3 task sources (TaskSource + backfill)
    try:
        from phase3_task_sources import run_phase3_task_source_migration
        conn = get_pm_connection()
        if conn:
            report3 = run_phase3_task_source_migration(conn)
            conn.close()
            print("✅ ترحيل مصادر المهام Phase 3 جاهز")
            print(f"   أعمدة: {', '.join(report3.get('columns_ensured') or [])}")
            print(f"   توجيه CS: {report3.get('routing_mapped', 0)}")
            print(f"   افتراضي SELF: {report3.get('self_defaulted', 0)}\n")
    except Exception as e:
        print(f"⚠️  تحذير: ترحيل مصادر المهام Phase 3 - {str(e)}\n")

    # جداول تداول/طلبات المستندات
    try:
        conn = get_pm_connection()
        if conn:
            ensure_document_workflow_tables(conn)
            conn.close()
            print("✅ جداول تداول المستندات جاهزة\n")
    except Exception as e:
        print(f"⚠️  تحذير: تهيئة جداول المستندات - {str(e)}\n")

    # قوالب المهام — ملكية لكل موظف
    try:
        from pm_schema import ensure_task_templates_owner
        conn = get_pm_connection()
        if conn:
            ensure_task_templates_owner(conn)
            conn.close()
            print("✅ ملكية قوالب المهام جاهزة\n")
    except Exception as e:
        print(f"⚠️  تحذير: تهيئة ملكية القوالب - {str(e)}\n")

    # خدمات العقود (PM_ContractServices)
    try:
        from pm_schema import ensure_contract_services
        conn = get_pm_connection()
        if conn:
            ensure_contract_services(conn)
            conn.close()
            print("✅ جدول خدمات العقود جاهز\n")
    except Exception as e:
        print(f"⚠️  تحذير: تهيئة خدمات العقود - {str(e)}\n")
    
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
        from config import get_settings, get_odbc_driver_name
        d = get_settings()
        return {
            "server": d.get("server", ""),
            "port": d.get("port", 1411),
            "database": d.get("database", ""),
            "uid": d.get("uid", ""),
            "password": d.get("password", ""),
            "odbc_driver": get_odbc_driver_name(),
        }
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

@app.get("/login")
@app.get("/office-login")
def office_login_page():
    """بوابة دخول موظفي المكتب."""
    fp = UI_DIR / "office-login.html"
    if fp.exists():
        return FileResponse(str(fp))
    raise HTTPException(404, "Not found")

@app.get("/report-problem")
def report_problem_page():
    """صفحة إبلاغ الموظفين عن مشكلة (واجهة فقط في هذه المرحلة)."""
    fp = UI_DIR / "report-problem.html"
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
