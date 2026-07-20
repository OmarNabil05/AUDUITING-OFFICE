$projectRoot = if ($PSScriptRoot) {
    $PSScriptRoot
} elseif (Test-Path "E:\AUDUITING OFFICE\backend") {
    "E:\AUDUITING OFFICE"
} else {
    throw "تعذر تحديد مسار المشروع. شغل الملف من داخل المشروع أو عدل المسار الثابت."
}

$uiDir = Join-Path $projectRoot "ui"
if (Test-Path (Join-Path $uiDir "package.json")) {
    Push-Location $uiDir
    if (-not (Test-Path "node_modules")) {
        Write-Host "تثبيت حزم واجهة المستخدم..."
        npm install
    }
    Write-Host "بناء ملفات CSS..."
    npm run build:css
    Pop-Location
}

Set-Location (Join-Path $projectRoot "backend")
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
Write-Host "تشغيل نظام إدارة الممارسة..."
Write-Host "الواجهة: http://127.0.0.1:3333/"
python -m uvicorn api_server:app --host 127.0.0.1 --port 3333
