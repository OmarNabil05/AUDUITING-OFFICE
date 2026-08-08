"""
Entry point for Practice Management (dev + frozen exe).
Opens the API + UI on http://127.0.0.1:3333
"""
from __future__ import annotations

import os
import sys
import threading
import time
import webbrowser


def _prepare_paths():
    """Ensure backend package is importable and config folder exists."""
    if getattr(sys, "frozen", False):
        app_root = os.path.dirname(os.path.abspath(sys.executable))
        # PyInstaller extracts to _MEIPASS; backend modules live there
        meipass = getattr(sys, "_MEIPASS", app_root)
        if meipass not in sys.path:
            sys.path.insert(0, meipass)
        backend_dir = os.path.join(meipass, "backend")
        if os.path.isdir(backend_dir) and backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)
    else:
        app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        if backend_dir not in sys.path:
            sys.path.insert(0, backend_dir)
        if app_root not in sys.path:
            sys.path.insert(0, app_root)

    cfg_dir = os.path.join(app_root, "config")
    os.makedirs(cfg_dir, exist_ok=True)
    settings_path = os.path.join(cfg_dir, "settings.json")
    if not os.path.exists(settings_path):
        # Seed from bundled config if present
        candidates = []
        if getattr(sys, "frozen", False):
            meipass = getattr(sys, "_MEIPASS", app_root)
            candidates.append(os.path.join(meipass, "config", "settings.json"))
        candidates.append(os.path.join(app_root, "config", "settings.json"))
        seeded = False
        for src in candidates:
            if os.path.isfile(src) and os.path.abspath(src) != os.path.abspath(settings_path):
                try:
                    import shutil
                    shutil.copy2(src, settings_path)
                    seeded = True
                    break
                except Exception:
                    pass
        if not seeded:
            import json
            with open(settings_path, "w", encoding="utf-8") as f:
                json.dump(
                    {
                        "server": "localhost",
                        "port": 1433,
                        "database": "PracticeManagement",
                        "uid": "sa",
                        "password": "",
                        "use_windows_auth": False,
                    },
                    f,
                    indent=2,
                    ensure_ascii=False,
                )
    return app_root


def _open_browser(url: str, delay: float = 1.5):
    def _go():
        time.sleep(delay)
        try:
            webbrowser.open(url)
        except Exception:
            pass

    threading.Thread(target=_go, daemon=True).start()


def main():
    app_root = _prepare_paths()
    host = os.environ.get("PM_HOST", "127.0.0.1")
    port = int(os.environ.get("PM_PORT", "3333"))
    url = f"http://{host}:{port}/"

    print("=" * 60)
    print("  Practice Management — مكتب كمال عبود")
    print("=" * 60)
    print(f"  App root : {app_root}")
    print(f"  UI       : {url}")
    print(f"  Login    : {url}login")
    print(f"  Settings : {url}app-settings")
    print("  Requires : ODBC Driver 17 or 18 for SQL Server")
    try:
        from config import get_odbc_driver_name
        print(f"  ODBC     : {get_odbc_driver_name()}")
    except Exception as e:
        print(f"  ODBC     : {e}")
    print("=" * 60)

    _open_browser(url)

    import uvicorn
    # Import app after path setup
    from api_server import app

    uvicorn.run(app, host=host, port=port, log_level="info")


if __name__ == "__main__":
    main()
