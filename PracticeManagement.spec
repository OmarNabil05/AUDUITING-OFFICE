# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec — Practice Management one-folder build
import os
from PyInstaller.utils.hooks import collect_submodules, collect_data_files

block_cipher = None
ROOT = os.path.abspath(SPECPATH)
BACKEND = os.path.join(ROOT, 'backend')
UI = os.path.join(ROOT, 'ui')
CONFIG = os.path.join(ROOT, 'config')

hidden = []
for pkg in ('uvicorn', 'fastapi', 'starlette', 'anyio', 'pydantic', 'jose', 'passlib', 'multipart'):
    try:
        hidden += collect_submodules(pkg)
    except Exception:
        pass

# Local backend modules
hidden += [
    'api_server', 'api_pm', 'auth', 'config', 'pm_schema', 'settings',
    'people', 'role_pages', 'correspondence', 'document_workflow',
    'client_portal', 'expenses', 'invoicing', 'management',
    'phase2_identity', 'phase3_task_sources', 'task_scheduler',
    'notifications_service', 'run_app',
]

datas = [
    (UI, 'ui'),
]
if os.path.isdir(CONFIG):
    datas.append((CONFIG, 'config'))

a = Analysis(
    [os.path.join(BACKEND, 'run_app.py')],
    pathex=[BACKEND, ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hidden,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PracticeManagement',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='PracticeManagement',
)
