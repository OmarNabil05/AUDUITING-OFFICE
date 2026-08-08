"""
إعدادات الاتصال بقاعدة البيانات — Practice Management
يستخدم config/settings.json أو القيم الافتراضية
"""
import json
import os
import sys


def _app_root() -> str:
    """Writable project root (next to exe when frozen)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _bundle_root() -> str:
    """Read-only assets root (ui) — sys._MEIPASS when frozen onefile/onedir."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return sys._MEIPASS
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


BASE_DIR = _app_root()
BUNDLE_DIR = _bundle_root()
_settings_path = os.path.join(BASE_DIR, "config", "settings.json")

# افتراضي
SERVER = "localhost"
PORT = 1433
DATABASE = "kamal_abood_1"
USERNAME = "sa"
PASSWORD = "123"
USE_WINDOWS_AUTH = False


def _load_settings():
    global SERVER, PORT, DATABASE, USERNAME, PASSWORD, USE_WINDOWS_AUTH
    if os.path.exists(_settings_path):
        try:
            with open(_settings_path, "r", encoding="utf-8") as f:
                d = json.load(f)
            s = (d.get("server") or "localhost").strip()
            if "," in s:
                SERVER, PORT = s.split(",", 1)[0], int(s.split(",", 1)[1] or 1411)
            else:
                SERVER = s
                PORT = int(d.get("port") or 1411)
            DATABASE = (d.get("database") or "PracticeManagement").strip()
            USERNAME = (d.get("uid") or "sa").strip()
            PASSWORD = d.get("password") or ""
            USE_WINDOWS_AUTH = bool(d.get("use_windows_auth"))
        except Exception:
            pass


def _odbc_driver():
    """Require ODBC Driver 18 or 17 for SQL Server."""
    preferred = (
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
    )
    try:
        import pyodbc
        names = list(pyodbc.drivers())
        for candidate in preferred:
            if candidate in names:
                return candidate
        available = [n for n in names if "SQL Server" in n]
        raise RuntimeError(
            "ODBC Driver 17 or 18 for SQL Server is required. "
            f"Found: {available or names or ['(none)']}. "
            "Install Microsoft ODBC Driver 17/18 for SQL Server."
        )
    except RuntimeError:
        raise
    except Exception:
        return "ODBC Driver 18 for SQL Server"


def get_connection_string():
    _load_settings()
    server = f"{SERVER},{PORT}" if PORT else SERVER
    driver = _odbc_driver()
    # Driver 18 defaults to Encrypt=yes; local/dev SQL often has no trusted cert
    encrypt = "Encrypt=no;" if "18" in driver else ""
    if USE_WINDOWS_AUTH:
        return (
            f"DRIVER={{{driver}}};SERVER={server};DATABASE={DATABASE};"
            f"Trusted_Connection=yes;{encrypt}"
        )
    return (
        f"DRIVER={{{driver}}};SERVER={server};DATABASE={DATABASE};"
        f"UID={USERNAME};PWD={PASSWORD};{encrypt}"
    )


def get_settings():
    _load_settings()
    return {
        "server": SERVER,
        "port": PORT,
        "database": DATABASE,
        "uid": USERNAME,
        "password": PASSWORD,
        "odbc_driver": None,
    }


def get_odbc_driver_name():
    try:
        return _odbc_driver()
    except Exception as e:
        return str(e)


def build_connection_string(
    server,
    port,
    database,
    uid,
    password,
    use_windows_auth: bool = False,
):
    """Build a connection string for the settings test UI."""
    driver = _odbc_driver()
    encrypt = "Encrypt=no;" if "18" in driver else ""
    host = f"{server},{port}" if port else server
    if use_windows_auth:
        return (
            f"DRIVER={{{driver}}};SERVER={host};DATABASE={database};"
            f"Trusted_Connection=yes;{encrypt}"
        )
    return (
        f"DRIVER={{{driver}}};SERVER={host};DATABASE={database};"
        f"UID={uid};PWD={password};{encrypt}"
    )
