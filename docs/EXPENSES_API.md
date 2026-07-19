# 📋 دليل نظام المصروفات (Expenses API)

## نظرة عامة
نظام شامل لتسجيل وإدارة والموافقة على المصروفات. يوفر:
- 📝 تسجيل المصروفات الجديدة
- ✅ سير عمل الموافقة
- 📊 إحصائيات وتقارير مفصلة
- 🏷️ تصنيف حسب الفئة والحالة

## Base URL
```
http://127.0.0.1:3333/api/expenses
```

---

## 1️⃣ تسجيل مصروف جديد

### Endpoint
```
POST /
```

### Request Body
```json
{
    "employee_id": 1,
    "category": "office_supplies",
    "amount": 250.50,
    "expense_date": "2026-07-11",
    "description": "مستلزمات مكتبية",
    "notes": "أقلام وأوراق وملفات"
}
```

### Response ✅
```json
{
    "status": "success",
    "message": "Expense recorded successfully",
    "expense_id": 1,
    "amount": 250.5
}
```

### الفئات المدعومة
| الفئة | الوصف |
|------|-------|
| `office_supplies` | مستلزمات المكتب |
| `utilities` | الخدمات (كهرباء، مياه، غاز) |
| `salaries` | الرواتب والمستحقات |
| `rent` | الإيجار |
| `travel` | السفر والانتقالات |
| `meals` | الطعام والشراب |
| `training` | التدريب والتطوير |
| `maintenance` | الصيانة والإصلاح |
| `insurance` | التأمين |
| `other` | أخرى |

---

## 2️⃣ عرض قائمة المصروفات

### Endpoint
```
GET /
```

### Parameters
```
employee_id=1       (اختياري - معرف الموظف)
category=travel     (اختياري - الفئة)
status=approved     (اختياري - الحالة)
skip=0              (اختياري - البدء من)
limit=50            (اختياري - العدد)
```

### Response
```json
{
    "status": "success",
    "data": [
        {
            "id": 1,
            "employee_id": 1,
            "category": "office_supplies",
            "amount": 250.5,
            "expense_date": "2026-07-11",
            "description": "مستلزمات مكتبية",
            "status": "approved",
            "created_at": "2026-07-11T00:00:00"
        }
    ]
}
```

### حالات المصروف
| الحالة | الوصف |
|-------|-------|
| `draft` | مسودة (غير مرسلة) |
| `submitted` | قيد الموافقة |
| `approved` | معتمدة |
| `rejected` | مرفوضة |
| `paid` | تم الدفع |

---

## 3️⃣ عرض تفاصيل مصروف

### Endpoint
```
GET /{id}
```

### Response
```json
{
    "status": "success",
    "data": {
        "id": 1,
        "employee_id": 1,
        "category": "office_supplies",
        "amount": 250.5,
        "expense_date": "2026-07-11",
        "description": "مستلزمات مكتبية",
        "notes": "أقلام وأوراق وملفات",
        "status": "approved",
        "approved_by": 5,
        "approval_date": "2026-07-11T01:00:00",
        "approval_notes": "تم الموافقة",
        "created_at": "2026-07-11T00:00:00"
    }
}
```

---

## 4️⃣ إرسال مصروف للموافقة

### Endpoint
```
PUT /{id}/submit
```

### Request Body
```json
{}
```

### Response
```json
{
    "status": "success",
    "message": "Expense submitted for approval"
}
```

### الشرط
- يجب أن يكون المصروف في حالة `draft`

---

## 5️⃣ الموافقة أو الرفض

### Endpoint
```
POST /{id}/approval
```

### Request Body (للموافقة)
```json
{
    "expense_id": 1,
    "action": "approve",
    "approval_notes": "تم الموافقة بناءً على السياسة"
}
```

### Request Body (للرفض)
```json
{
    "expense_id": 1,
    "action": "reject",
    "approval_notes": "لا يتوافق مع السياسة المالية"
}
```

### Response
```json
{
    "status": "success",
    "message": "Expense approved successfully",
    "new_status": "approved"
}
```

### القرارات المتاحة
- `approve` - الموافقة على المصروف
- `reject` - رفض المصروف

---

## 6️⃣ إحصائيات المصروفات

### Endpoint
```
GET /stats/summary
```

### Response
```json
{
    "status": "success",
    "data": {
        "totals": {
            "draft": 0,
            "submitted": 500.0,
            "approved": 250.5,
            "rejected": 0,
            "paid": 0,
            "grand_total": 750.5
        },
        "by_category": {
            "office_supplies": {
                "count": 1,
                "total": 250.5
            },
            "travel": {
                "count": 1,
                "total": 500.0
            }
        }
    }
}
```

### الشرح
- `totals` - إجمالي المصروفات حسب الحالة
- `by_category` - التوزيع حسب الفئة
- `grand_total` - الإجمالي الكلي

---

## 7️⃣ حذف مصروف

### Endpoint
```
DELETE /{id}
```

### Response
```json
{
    "status": "success",
    "message": "Expense deleted successfully"
}
```

### الشرط
- يجب أن يكون المصروف في حالة `draft`

---

## 🛠️ أمثلة PowerShell

### تسجيل مصروف جديد
```powershell
$body = @{
    employee_id = 1
    category = "travel"
    amount = 500
    expense_date = "2026-07-11"
    description = "رحلة عمل إلى الرياض"
    notes = "اجتماع مع العميل ABC"
} | ConvertTo-Json

$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/expenses/" `
    -Method POST -ContentType "application/json" -Body $body

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

### إرسال مصروف للموافقة
```powershell
$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/expenses/1/submit" `
    -Method PUT -ContentType "application/json" -Body "{}"

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

### الموافقة على مصروف
```powershell
$body = @{
    expense_id = 1
    action = "approve"
    approval_notes = "تم الموافقة"
} | ConvertTo-Json

$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/expenses/1/approval" `
    -Method POST -ContentType "application/json" -Body $body

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

### رفض مصروف
```powershell
$body = @{
    expense_id = 1
    action = "reject"
    approval_notes = "يتجاوز الحد المسموح"
} | ConvertTo-Json

$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/expenses/1/approval" `
    -Method POST -ContentType "application/json" -Body $body

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

### عرض الإحصائيات
```powershell
$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/expenses/stats/summary" `
    -Method GET

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

### عرض مصروفات قيد الموافقة
```powershell
$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/expenses/?status=submitted" `
    -Method GET

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

---

## 📊 سير العمل

```
إنشاء (draft)
    ↓
إرسال (submitted)
    ↓
   ┌─────────────────────┐
   │                     │
الموافقة (approved)    رفض (rejected)
   │                     │
   ↓                     ↓
الدفع (paid)          الأرشيف
```

### خطوات العملية

1. **إنشاء المصروف** (draft)
   ```bash
   POST /expenses
   ```

2. **الإرسال للموافقة** (submitted)
   ```bash
   PUT /expenses/{id}/submit
   ```

3. **الموافقة** (approved) أو **الرفض** (rejected)
   ```bash
   POST /expenses/{id}/approval
   ```

4. **تحديد حالة الدفع** (paid)
   ```bash
   PUT /expenses/{id}/submit  # يتم من خلال واجهة المستخدم
   ```

---

## 🔍 البحث والتصفية

### بحث حسب الموظف والحالة
```
GET /?employee_id=1&status=approved
```

### بحث حسب الفئة
```
GET /?category=travel&status=submitted
```

### عرض المصروفات المعتمدة
```
GET /?status=approved&limit=100
```

---

## 📈 تقارير الكيف

### المصروفات حسب الموظف
```powershell
# الحصول على جميع المصروفات
$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/expenses/?limit=1000"
$expenses = $resp.Content | ConvertFrom-Json | Select-Object -ExpandProperty data

# تجميع حسب الموظف
$expenses | Group-Object employee_id | ForEach-Object {
    $emp = $_.Name
    $total = ($_.Group | Measure-Object -Property amount -Sum).Sum
    Write-Host "$emp: $total SAR"
}
```

### المصروفات حسب الفئة
```powershell
$expenses | Group-Object category | ForEach-Object {
    $cat = $_.Name
    $total = ($_.Group | Measure-Object -Property amount -Sum).Sum
    Write-Host "$cat: $total SAR"
}
```

---

## ⚠️ رسائل الخطأ

### 404 - المصروف غير موجود
```json
{
    "detail": "Expense not found"
}
```

### 400 - المصروف في حالة خاطئة
```json
{
    "detail": "Expense is not in draft state"
}
```

### 400 - الحالة غير صحيحة
```json
{
    "detail": "Invalid action"
}
```

### 500 - خطأ في الاتصال
```json
{
    "detail": "Database connection failed"
}
```

---

## 💡 أفضل الممارسات

1. **التصنيف الصحيح**: استخدم الفئات المناسبة
2. **المذكرات التفصيلية**: أضف شرح واضح للمصروف
3. **المتابعة**: راجع الإحصائيات بانتظام
4. **الأرشفة**: احذف المسودات غير المستخدمة
5. **التدقيق**: راجع المصروفات المعتمدة

---

**آخر تحديث**: 11 يوليو 2026
**الإصدار**: 1.0.0
