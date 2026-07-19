"""
اختبارات سريعة للـ Settings APIs
يمكن تشغيله مع postman أو curl
"""

# ===== 1. تهيئة الجداول =====
POST /api/settings/initialize-tables
Content-Type: application/json

Response:
{
  "status": "success",
  "message": "تم تهيئة جميع الجداول بنجاح ✅",
  "tables_created": [
    "sys_settings",
    "client_users",
    "client_requests",
    "client_notifications",
    "client_reports",
    "email_templates"
  ],
  "timestamp": "2026-07-10T12:34:56"
}

# ===== 2. الحصول على جميع الإعدادات =====
GET /api/settings/system
Content-Type: application/json

Response:
{
  "status": "success",
  "data": {
    "office_name": "مكتب كمال عبود للمحاسبة والمراجعة",
    "office_logo_url": "/static/assets/sir_consult_logo.jpg",
    "background_image_url": "/static/assets/kamalPhoto.jpeg",
    "background_opacity": 0.95,
    "background_position": "center right",
    "primary_color": "#7c4dff",
    "secondary_color": "#38bdf8",
    "email_from_address": "noreply@kamalaboud.com",
    "email_from_name": "مكتب كمال عبود",
    "enable_client_portal": true,
    "enable_email_notifications": true,
    "session_timeout_minutes": 30
  },
  "count": 12
}

# ===== 3. تحديث إعداد واحد =====
PUT /api/settings/system/office_name
Content-Type: application/json

Body:
{
  "value": "المكتب المحاسبي الحديث"
}

Response:
{
  "status": "success",
  "message": "تم تحديث 'office_name' بنجاح",
  "setting_key": "office_name",
  "new_value": "المكتب المحاسبي الحديث"
}

# ===== 4. تحديث عدة إعدادات =====
POST /api/settings/system/batch-update
Content-Type: application/json

Body:
{
  "office_name": "مكتب نور المحاسبة",
  "background_opacity": "0.85",
  "primary_color": "#6366f1"
}

Response:
{
  "status": "success",
  "message": "تم تحديث 3 إعداد",
  "updated_count": 3,
  "failed": [],
  "total_attempted": 3
}

# ===== 5. إنشاء مستخدم عميل =====
POST /api/settings/client-users?client_id=1&username=ahmed@company.com&email=ahmed@company.com&full_name=أحمد محمد&password=Password123!&role=client

Response:
{
  "status": "success",
  "message": "تم إنشاء المستخدم 'ahmed@company.com' بنجاح",
  "user_id": 5
}

# ===== 6. الحصول على مستخدمي العميل =====
GET /api/settings/client-users/1

Response:
{
  "status": "success",
  "data": [
    {
      "id": 5,
      "username": "ahmed@company.com",
      "email": "ahmed@company.com",
      "full_name": "أحمد محمد",
      "role": "client",
      "is_active": true,
      "created_at": "2026-07-10T12:34:56",
      "last_login": null
    }
  ],
  "count": 1
}

# ===== 7. الحصول على قوالب الإيميلات =====
GET /api/settings/email-templates

Response:
{
  "status": "success",
  "data": [
    {
      "id": 1,
      "name": "request_received",
      "subject": "تم استقبال طلبك - {{request_title}}",
      "body": "<h2>يا {{client_name}}</h2>...",
      "is_active": true
    },
    {
      "id": 2,
      "name": "report_ready",
      "subject": "تقريرك جاهز - {{report_title}}",
      "body": "...",
      "is_active": true
    },
    {
      "id": 3,
      "name": "approval_needed",
      "subject": "نحتاج موافقتك - {{request_title}}",
      "body": "...",
      "is_active": true
    }
  ],
  "count": 3
}

# ===== 8. تحديث قالب إيميل =====
PUT /api/settings/email-templates/request_received
Content-Type: application/json

Body:
{
  "subject_template": "تنبيه: استُقبل طلبك الجديد {{request_id}}",
  "body_template": "<h2>مرحباً {{client_name}}</h2><p>شكراً لطلبك!</p>"
}

Response:
{
  "status": "success",
  "message": "تم تحديث قالب 'request_received' بنجاح"
}

# ===== 9. فحص صحة النظام =====
GET /api/settings/health-check

Response:
{
  "status": "healthy",
  "database": "connected",
  "statistics": {
    "total_clients": 15,
    "total_users": 28,
    "client_requests": 42
  },
  "timestamp": "2026-07-10T12:34:56"
}

# ===== أمثلة الـ Curl =====

# 1. تهيئة الجداول
curl -X POST "http://127.0.0.1:3333/api/settings/initialize-tables" \
  -H "Content-Type: application/json"

# 2. الحصول على الإعدادات
curl -X GET "http://127.0.0.1:3333/api/settings/system"

# 3. تحديث الإعداد
curl -X PUT "http://127.0.0.1:3333/api/settings/system/office_name" \
  -H "Content-Type: application/json" \
  -d '{"value":"مكتب جديد"}'

# 4. تحديث جماعي
curl -X POST "http://127.0.0.1:3333/api/settings/system/batch-update" \
  -H "Content-Type: application/json" \
  -d '{
    "office_name": "مكتب نور",
    "background_opacity": "0.80",
    "primary_color": "#3b82f6"
  }'

# 5. إنشاء مستخدم عميل
curl -X POST "http://127.0.0.1:3333/api/settings/client-users?client_id=1&username=test@test.com&email=test@test.com&full_name=Test User&password=Pass123!&role=client" \
  -H "Content-Type: application/json"

# 6. الحصول على مستخدمي العميل
curl -X GET "http://127.0.0.1:3333/api/settings/client-users/1"

# 7. فحص الصحة
curl -X GET "http://127.0.0.1:3333/api/settings/health-check"
