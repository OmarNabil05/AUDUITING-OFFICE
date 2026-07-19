# نظام الإعدادات والبورتال — Settings & Portal System v2.0

## 📋 نظرة عامة

نظام متكامل لإدارة إعدادات النظام، البرندينج، والبورتال العملاء مع تهيئة سهلة للجداول والـ APIs.

---

## 🚀 البدء السريع

### 1️⃣ تثبيت الـ Dependencies

```bash
cd backend
pip install -r requirements.txt
```

**الحزم الجديدة:**
- `bcrypt` - لتجزيج كلمات المرور
- `python-jose` - للـ JWT tokens
- `email-validator` - للتحقق من البريد
- `python-dotenv` - لإدارة المتغيرات

### 2️⃣ تهيئة قاعدة البيانات

**الخيار أ: عبر الواجهة (الأسهل)**
1. شغّل الخادم: `python backend/api_server.py`
2. اذهب إلى: `http://127.0.0.1:3333/app-settings`
3. انقر: "⚙️ التهيئة" → "🚀 تهيئة الجداول"

**الخيار ب: يدوياً (SQL Server)**
```sql
-- في SQL Server Management Studio
USE PracticeManagement;
GO

-- قم بتنفيذ ملف SQL
:r "sql/18_system_settings_and_portal.sql"
GO
```

### 3️⃣ تشغيل الخادم

```bash
cd backend
python api_server.py
```

---

## 🏢 إدارة الإعدادات

### الوصول إلى لوحة الإعدادات
- **URL**: `http://127.0.0.1:3333/app-settings`
- **الأدوار**: لكل الموظفين (معلومات نشاط فقط للآخرين)
- **للمطورين فقط**: تهيئة الجداول، فحص الصحة

### التبويبات الرئيسية

#### 1️⃣ النظام
- **اسم المكتب**: `مكتب كمال عبود للمحاسبة والمراجعة`
- **البريد الإلكتروني**: للإرسال التلقائي
- **مدة الجلسة**: 30 دقيقة (قابل للتغيير)
- **تفعيل المميزات**: بورتال العملاء، الإشعارات

#### 2️⃣ العلامة التجارية
- **صورة الخلفية**: `/static/assets/kamalPhoto.jpeg`
- **الشفافية**: من 0.0 (شفاف تماماً) إلى 1.0 (معتم تماماً)
- **الألوان**: اللون الأساسي #7c4dff، الثانوي #38bdf8
- **الموضع**: وسط، أعلى، أسفل، إلخ

#### 3️⃣ التهيئة (للمطورين فقط)
- **تهيئة الجداول**: إنشاء جميع جداول البورتال
- **فحص الصحة**: عرض إحصائيات النظام الحية
- **الإحصائيات**: عدد العملاء، المستخدمين، الطلبات

#### 4️⃣ قاعدة البيانات
- **إعدادات الاتصال**: السيرفر، البورت، البيانات الاعتماديّة
- **اختبار الاتصال**: التحقق من الاتصال

---

## 📊 الجداول الجديدة

### 1. `sys_settings` (إعدادات النظام)
```sql
SELECT * FROM sys_settings;
```

| Column | Type | الوصف |
|--------|------|---------|
| setting_key | NVARCHAR(100) | مفتاح الإعداد |
| setting_value | NVARCHAR(MAX) | قيمة الإعداد |
| setting_type | NVARCHAR(50) | نوع: string, number, boolean |
| is_sensitive | BIT | هل بيانات حساسة (API key)؟ |

### 2. `client_users` (مستخدمو العملاء)
```sql
-- إنشاء مستخدم عميل جديد
INSERT INTO client_users (client_id, username, email, password_hash, full_name, role)
VALUES (1, 'ahmed@company.com', 'ahmed@company.com', 'hashed_password', 'أحمد محمد', 'client');
```

| Column | Type | الوصف |
|--------|------|---------|
| client_id | INT | معرف العميل (من pm_clients) |
| username | NVARCHAR(100) | اسم المستخدم (فريد) |
| password_hash | NVARCHAR(500) | bcrypt hash |
| role | NVARCHAR(50) | client, manager, developer |
| is_active | BIT | هل نشط؟ |
| last_login | DATETIME | آخر دخول |

### 3. `client_requests` (طلبات العملاء)
```sql
-- إدراج طلب جديد
INSERT INTO client_requests (client_id, submitted_by, title, description, request_type, priority)
VALUES (1, 5, 'طلب تقرير', 'أحتاج تقرير المراجعة للربع الأول', 'report', 'high');
```

| Column | Type | الوصف |
|--------|------|---------|
| request_type | NVARCHAR(50) | inquiry, report, issue, service |
| status | NVARCHAR(50) | pending, in_progress, completed, rejected |
| priority | NVARCHAR(20) | low, normal, high, urgent |
| assigned_to | INT | معرف الموظف المسؤول |

### 4. `client_notifications` (التنبيهات)
```sql
-- إرسال إشعار للعميل
INSERT INTO client_notifications (client_user_id, notification_type, title, body, sent_via)
VALUES (5, 'report', 'تقريرك جاهز', 'التقرير المطلوب متوفر الآن', 'email');
```

### 5. `client_reports` (التقارير)
### 6. `email_templates` (قوالب الإيميلات)

---

## 🔌 API Endpoints

### إعدادات النظام
```bash
# الحصول على جميع الإعدادات
GET /api/settings/system

# تحديث إعداد واحد
PUT /api/settings/system/office_name
Body: {"value": "الاسم الجديد"}

# تحديث عدة إعدادات دفعة واحدة
POST /api/settings/system/batch-update
Body: {
  "office_name": "الاسم",
  "background_opacity": "0.85",
  "primary_color": "#7c4dff"
}
```

### مستخدمو العملاء
```bash
# إنشاء مستخدم عميل جديد
POST /api/settings/client-users
Params:
  - client_id (int)
  - username (string)
  - email (string)
  - full_name (string)
  - password (string)
  - role (string): client, manager

# الحصول على جميع مستخدمي العميل
GET /api/settings/client-users/{client_id}
```

### قوالب الإيميل
```bash
# جميع القوالب الفعّالة
GET /api/settings/email-templates

# تحديث قالب
PUT /api/settings/email-templates/{template_name}
Body: {
  "subject_template": "الموضوع",
  "body_template": "<html>...</html>"
}
```

### التهيئة والفحص
```bash
# تهيئة الجداول (للمطورين فقط)
POST /api/settings/initialize-tables
Params: drop_existing (bool): false

# فحص صحة النظام
GET /api/settings/health-check

# Response:
{
  "status": "healthy",
  "database": "connected",
  "statistics": {
    "total_clients": 10,
    "total_users": 25,
    "client_requests": 42
  }
}
```

---

## 📧 قوالب الإيميلات

تم إضافة 3 قوالب افتراضية:

### 1. `request_received` (تم استقبال الطلب)
```html
<h2>يا {{client_name}}</h2>
<p>تم استقبال طلبك بنجاح برقم {{request_id}}</p>
<a href="{{action_url}}">عرض التفاصيل</a>
```

### 2. `report_ready` (التقرير جاهز)
```html
<h2>يا {{client_name}}</h2>
<p>التقرير الذي طلبته جاهز الآن</p>
<a href="{{download_url}}" style="background: green; color: white; padding: 10px 20px; border-radius: 5px;">
  📥 تنزيل التقرير
</a>
```

### 3. `approval_needed` (نحتاج موافقتك)
```html
<h2>يا {{client_name}}</h2>
<p>نحتاج موافقتك على الإجراء التالي</p>
<a href="{{action_url}}?action=approve" style="background: green; padding: 10px 20px; color: white; text-decoration: none; border-radius: 5px;">
  ✅ وافق
</a>
<a href="{{action_url}}?action=reject" style="background: red; padding: 10px 20px; color: white; text-decoration: none; border-radius: 5px; margin-left: 10px;">
  ❌ رفض
</a>
```

---

## 🔐 الأمان والصلاحيات

### RBAC (Role-Based Access Control)

#### العميل (Client)
```
✅ عرض طلباته الخاصة فقط
✅ إرسال طلبات جديدة
✅ تنزيل التقارير
❌ عرض بيانات عملاء آخرين
❌ تغيير الإعدادات
```

#### المدير (Manager)
```
✅ كل صلاحيات العميل
✅ عرض جميع الطلبات
✅ إضافة عملاء جدد
✅ معالجة طلبات العملاء
❌ تغيير إعدادات النظام
```

#### المطور (Developer)
```
✅ صلاحيات إدارية كاملة
✅ تهيئة الجداول
✅ فحص صحة النظام
✅ تغيير إعدادات النظام
```

### تأمين كلمات المرور
```python
# تجزيج كلمة المرور (bcrypt)
import bcrypt

password = "user_password"
hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt(12))

# التحقق
if bcrypt.checkpw(password.encode('utf-8'), hashed):
    print("Password correct!")
```

---

## 🎨 تخصيص العلامة التجارية

### تغيير الخلفية والألوان برمجياً

```python
import requests

# تحديث عدة إعدادات
response = requests.post(
    'http://127.0.0.1:3333/api/settings/system/batch-update',
    json={
        'office_name': 'مكتب جديد',
        'background_opacity': '0.9',
        'background_position': 'center left',
        'primary_color': '#3b82f6'
    }
)

print(response.json())
```

### في الـ HTML/CSS

الخلفية تُطبق تلقائياً من `sys_settings`:

```css
html {
  background-image: url('/static/assets/kamalPhoto.jpeg');
  background-attachment: fixed;
  opacity: 0.95; /* من sys_settings.background_opacity */
}
```

---

## 📝 أمثلة عملية

### إنشاء عميل ومستخدمه

```python
import requests

# 1. إنشاء عميل (من خلال API الموجودة)
client = requests.post('http://127.0.0.1:3333/api/pm/clients', json={
    'name': 'شركة التقنية المتقدمة',
    'email': 'info@tech-advanced.com'
}).json()

client_id = client['id']

# 2. إنشاء مستخدم للعميل
user = requests.post('http://127.0.0.1:3333/api/settings/client-users',
    params={
        'client_id': client_id,
        'username': 'admin@tech-advanced.com',
        'email': 'admin@tech-advanced.com',
        'full_name': 'محمد علي',
        'password': 'SecurePassword123!',
        'role': 'manager'
    }
).json()

print(f"✅ User created: {user['user_id']}")
```

### إرسال طلب من العميل

```python
# 1. العميل يسجل الدخول (ستُضاف لاحقاً)
# token = login_response['access_token']

# 2. إرسال طلب (سيتم بناء endpoint لهذا)
request_data = {
    'client_id': client_id,
    'submitted_by': user_id,
    'title': 'طلب تقرير مالي',
    'description': 'أحتاج تقرير الأرباح والخسائر للسنة المالية',
    'request_type': 'report',
    'priority': 'high'
}
```

---

## 🐛 استكشاف الأخطاء

### 1. خطأ: "Table already exists"
```
✅ هذا عادي في أول تشغيل. النظام سيتجاهل الخطأ.
```

### 2. خطأ: "Connection refused"
```bash
# تحقق من:
1. هل السيرفر يعمل؟
2. هل SQL Server متصل؟
3. جرّب: ping localhost:1411
```

### 3. خطأ: "bcrypt not found"
```bash
pip install bcrypt
```

---

## 📚 الملفات المتعلقة

| الملف | الغرض |
|------|--------|
| `sql/18_system_settings_and_portal.sql` | إنشاء الجداول |
| `backend/settings.py` | API Endpoints |
| `backend/api_server.py` | تسجيل الـ Router |
| `backend/requirements.txt` | الـ Dependencies |
| `ui/app_settings.html` | لوحة الإعدادات |
| `docs/SETTINGS_GUIDE.md` | هذا الملف |

---

## 🔄 الخطوات التالية

- [ ] استكمال نظام البورتال (login, dashboard)
- [ ] نظام إدارة طلبات العملاء
- [ ] تكامل الإيميلات
- [ ] التنبيهات والإشعارات
- [ ] Mobile app (React Native)

---

**آخر تحديث**: 2026-07-10  
**النسخة**: 2.0.0
