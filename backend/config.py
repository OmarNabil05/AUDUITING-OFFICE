"""
إعدادات الاتصال بقاعدة البيانات — Practice Management
يستخدم config/settings.json أو القيم الافتراضية
"""
import json
import os

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_settings_path = os.path.join(BASE_DIR, "config", "settings.json")

# افتراضي
SERVER = 'localhost'
PORT = 1411
DATABASE = 'PracticeManagement'
USERNAME = 'sa'
PASSWORD = ''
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
    """Prefer newer SQL Server ODBC drivers when 17 is not installed."""
    try:
        import pyodbc
        names = pyodbc.drivers()
        for candidate in (
            "ODBC Driver 18 for SQL Server",
            "ODBC Driver 17 for SQL Server",
            "ODBC Driver 11 for SQL Server",
            "SQL Server Native Client 11.0",
            "SQL Server",
        ):
            if candidate in names:
                return candidate
    except Exception:
        pass
    return "ODBC Driver 17 for SQL Server"

def build_connection_string(server, port, database, uid="", password="", use_windows_auth=False):
    """Build an ODBC connection string from explicit values (used by settings UI test)."""
    host = f"{server},{port}" if port else server
    driver = _odbc_driver()
    encrypt = "Encrypt=no;" if "18" in driver else ""
    if use_windows_auth:
        return f'DRIVER={{{driver}}};SERVER={host};DATABASE={database};Trusted_Connection=yes;{encrypt}'
    return f'DRIVER={{{driver}}};SERVER={host};DATABASE={database};UID={uid};PWD={password};{encrypt}'

def get_connection_string():
    _load_settings()
    return build_connection_string(
        SERVER, PORT, DATABASE, USERNAME, PASSWORD, USE_WINDOWS_AUTH
    )

def get_settings():
    _load_settings()
    return {
        "server": SERVER,
        "port": PORT,
        "database": DATABASE,
        "uid": USERNAME,
        "password": PASSWORD,
    }
