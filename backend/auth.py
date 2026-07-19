"""
نظام المصادقة والصلاحيات — JWT + RBAC
"""
from fastapi import APIRouter, HTTPException, Request, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from typing import Optional
import jwt
import hashlib
from datetime import datetime, timedelta

auth_router = APIRouter(prefix="/api/auth", tags=["Authentication"])

# سيُحقن من api_server
_get_connection = None
JWT_SECRET = "pm-office-secret-2024-x9z"  # في الإنتاج: يُحمل من env variable
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 12

security = HTTPBearer(auto_error=False)


def init_auth(get_conn_fn):
    global _get_connection
    _get_connection = get_conn_fn


def _hash_password(p: str) -> str:
    return hashlib.sha256(p.encode()).hexdigest()


def create_token(user_data: dict) -> str:
    payload = {
        **user_data,
        "exp": datetime.utcnow() + timedelta(hours=JWT_EXPIRE_HOURS),
        "iat": datetime.utcnow()
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def verify_token(token: str) -> Optional[dict]:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except Exception:
        return None


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Optional[dict]:
    """استخراج المستخدم الحالي من JWT — لا يرفع خطأ إذا لم يوجد"""
    if not credentials:
        return None
    return verify_token(credentials.credentials)


def require_auth(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    """التحقق الإلزامي من المصادقة"""
    if not credentials:
        raise HTTPException(401, "مطلوب تسجيل الدخول")
    user = verify_token(credentials.credentials)
    if not user:
        raise HTTPException(401, "الجلسة منتهية — يرجى تسجيل الدخول من جديد")
    return user


# خريطة الصلاحيات حسب الدور
ROLE_PERMISSIONS = {
    "PARTNER": {
        # الشريك يرى كل شيء ويعتمد فقط
        "clients": ["view", "create", "edit", "delete"],
        "contracts": ["view", "create", "edit", "delete"],
        "cases": ["view", "create", "edit", "delete", "approve"],
        "tasks": ["view", "create", "edit", "delete", "approve"],
        "missions": ["view", "create", "edit", "delete"],
        "employees": ["view", "create", "edit", "delete"],
        "users": ["view", "create", "edit", "delete"],
        "documents": ["view", "create", "edit", "delete"],
        "reports": ["view", "export"],
        "kpi": ["view"],
        "settings": ["view", "edit"],
    },
    "DIRECTOR": {
        "clients": ["view", "create", "edit"],
        "contracts": ["view", "create", "edit", "delete"],
        "cases": ["view", "create", "edit", "approve"],
        "tasks": ["view", "create", "edit", "approve"],
        "missions": ["view", "create", "edit"],
        "employees": ["view", "create", "edit"],
        "users": ["view"],
        "documents": ["view", "create", "edit"],
        "reports": ["view", "export"],
        "kpi": ["view"],
        "settings": ["view"],
    },
    "MANAGER": {
        "clients": ["view", "create", "edit"],
        "contracts": ["view", "create", "edit"],
        "cases": ["view", "create", "edit"],
        "tasks": ["view", "create", "edit", "approve"],
        "missions": ["view", "create", "edit"],
        "employees": ["view"],
        "documents": ["view", "create", "edit"],
        "reports": ["view"],
        "kpi": ["view"],
    },
    "SENIOR": {
        "clients": ["view"],
        "contracts": ["view"],
        "cases": ["view", "edit"],
        "tasks": ["view", "create", "edit"],
        "missions": ["view", "create"],
        "documents": ["view", "create"],
        "reports": ["view"],
    },
    "JUNIOR": {
        "clients": ["view"],
        "cases": ["view"],
        "tasks": ["view", "edit"],  # يعدّل فقط مهامه المُسندة
        "missions": ["view"],
        "documents": ["view", "create"],
    },
    "SUPPORT": {
        "clients": ["view"],
        "tasks": ["view"],
        "missions": ["view"],
        "documents": ["view"],
    },
    "CS": {
        # خدمة العملاء: صندوق الوارد + التوجيه + الصادر
        "clients": ["view"],
        "correspondence": ["view", "route", "reply"],
        "tasks": ["view", "create", "edit"],
        "documents": ["view", "create"],
        "cases": ["view"],
    },
}


def check_permission(user: dict, module: str, action: str) -> bool:
    """التحقق من صلاحية محددة"""
    role_code = user.get("role_code", "JUNIOR")
    role_perms = ROLE_PERMISSIONS.get(role_code, {})
    module_perms = role_perms.get(module, [])
    return action in module_perms


def require_permission(module: str, action: str):
    """Dependency للتحقق من صلاحية معينة"""
    def _check(user: dict = Depends(require_auth)):
        if not check_permission(user, module, action):
            raise HTTPException(403, f"ليس لديك صلاحية: {action} على {module}")
        return user
    return _check


# === Endpoints ===
class LoginRequest(BaseModel):
    username: str
    password: str


@auth_router.post("/login")
def login(req: LoginRequest):
    """تسجيل الدخول — يعيد JWT Token"""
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
        
        # تحديث وقت آخر دخول
        cur.execute("UPDATE PM_Users SET LastLoginAt = GETDATE() WHERE CardGuide = ?", (str(row[0]),))
        conn.commit()
        
        user_data = {
            "user_id": str(row[0]),
            "username": row[1],
            "full_name": row[2],
            "role_guide": str(row[3]) if row[3] else None,
            "role_name": row[4] or "مستخدم",
            "role_code": row[5] or "JUNIOR",
        }
        token = create_token(user_data)
        
        return {
            "access_token": token,
            "token_type": "bearer",
            "expires_in": JWT_EXPIRE_HOURS * 3600,
            "user": user_data,
            "permissions": ROLE_PERMISSIONS.get(user_data["role_code"], {})
        }
    finally:
        conn.close()


@auth_router.get("/me")
def get_me(user: dict = Depends(require_auth)):
    """معلومات المستخدم الحالي"""
    return {
        "user": user,
        "permissions": ROLE_PERMISSIONS.get(user.get("role_code", "JUNIOR"), {})
    }


@auth_router.get("/permissions/{module}")
def get_module_permissions(module: str, user: dict = Depends(require_auth)):
    """الصلاحيات المتاحة لمديول معين"""
    role_code = user.get("role_code", "JUNIOR")
    perms = ROLE_PERMISSIONS.get(role_code, {}).get(module, [])
    return {
        "module": module,
        "role": role_code,
        "permissions": perms,
        "can_view": "view" in perms,
        "can_create": "create" in perms,
        "can_edit": "edit" in perms,
        "can_delete": "delete" in perms,
        "can_approve": "approve" in perms,
    }
