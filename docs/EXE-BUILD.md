# Practice Management — Desktop EXE

## Output
`dist/PracticeManagement/PracticeManagement.exe`

## Prerequisites (machine that runs the EXE)
1. **Microsoft ODBC Driver 17 or 18 for SQL Server** (required)
2. SQL Server reachable with the connection saved in Settings
3. No separate Python install needed for the EXE itself

## Build (developer PC)
```bat
build_exe.bat
```
or:
```bat
python -m PyInstaller --noconfirm --clean PracticeManagement.spec
```

## First run
1. Double-click `PracticeManagement.exe`
2. Browser opens `http://127.0.0.1:3333/`
3. Open **إعدادات → قاعدة البيانات** and set server / DB / user
4. Open **إعدادات → التهيئة** and click **تهيئة الجداول**

## Notes
- Writable `config/settings.json` is created next to the EXE
- UI files are bundled inside `_internal/ui`
- ODBC drivers are **not** bundled (native Windows install required)
