# 📄 دليل نظام الفوترة والتحصيل (Invoicing API)

## نظرة عامة
نظام متكامل لإدارة الفواتير والمدفوعات والتحصيل من العملاء. يوفر إمكانيات:
- 🧾 إنشاء وإدارة الفواتير
- 💳 تسجيل المدفوعات
- 📊 إحصائيات التحصيل المفصلة
- 🔍 تقارير الفواتير المتأخرة

## Base URL
```
http://127.0.0.1:3333/api/invoicing
```

---

## 1️⃣ إنشاء فاتورة جديدة

### Endpoint
```
POST /invoices
```

### Request Body
```json
{
    "client_id": 1,
    "invoice_number": "INV-2026-001",
    "issue_date": "2026-07-11",
    "due_date": "2026-08-11",
    "tax_percentage": 15,
    "notes": "شروط الدفع: 30 يوم",
    "items": [
        {
            "description": "استشارات محاسبية",
            "quantity": 10,
            "unit_price": 500
        },
        {
            "description": "مراجعة حسابات",
            "quantity": 1,
            "unit_price": 2000
        }
    ]
}
```

### Response ✅
```json
{
    "status": "success",
    "message": "Invoice created successfully",
    "invoice_id": 1,
    "invoice_number": "INV-2026-001",
    "total_amount": 8050.0
}
```

### الحسابات
- **الإجمالي الفرعي**: 10 × 500 + 1 × 2000 = 7000
- **مبلغ الضريبة**: 7000 × (15/100) = 1050
- **المبلغ الإجمالي**: 7000 + 1050 = 8050

---

## 2️⃣ عرض قائمة الفواتير

### Endpoint
```
GET /invoices
```

### Parameters
```
client_id=1         (اختياري - معرف العميل)
status=issued       (اختياري - الحالة)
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
            "invoice_number": "INV-2026-001",
            "client_id": 1,
            "issue_date": "2026-07-11",
            "due_date": "2026-08-11",
            "subtotal": 7000.0,
            "tax_amount": 1050.0,
            "total_amount": 8050.0,
            "paid_amount": 3000.0,
            "remaining_amount": 5050.0,
            "status": "partially_paid",
            "created_at": "2026-07-11T00:00:00"
        }
    ]
}
```

### حالات الفاتورة
- `issued` - مصدرة للتو
- `partially_paid` - تم دفع جزء منها
- `paid` - تم الدفع كاملة
- `overdue` - متأخرة عن السداد

---

## 3️⃣ عرض تفاصيل فاتورة

### Endpoint
```
GET /invoices/{id}
```

### Response
```json
{
    "status": "success",
    "data": {
        "id": 1,
        "invoice_number": "INV-2026-001",
        "client_id": 1,
        "issue_date": "2026-07-11",
        "due_date": "2026-08-11",
        "subtotal": 7000.0,
        "tax_percentage": 15,
        "tax_amount": 1050.0,
        "total_amount": 8050.0,
        "paid_amount": 3000.0,
        "remaining_amount": 5050.0,
        "status": "partially_paid",
        "notes": "شروط الدفع: 30 يوم",
        "items": [
            {
                "description": "استشارات محاسبية",
                "quantity": 10,
                "unit_price": 500,
                "line_total": 5000
            },
            {
                "description": "مراجعة حسابات",
                "quantity": 1,
                "unit_price": 2000,
                "line_total": 2000
            }
        ]
    }
}
```

---

## 4️⃣ تسجيل دفعة

### Endpoint
```
POST /payments
```

### Request Body
```json
{
    "invoice_id": 1,
    "amount": 3000,
    "payment_date": "2026-07-11",
    "payment_method": "bank_transfer",
    "reference_number": "TR12345"
}
```

### Response
```json
{
    "status": "success",
    "message": "Payment recorded successfully",
    "payment_id": 2,
    "new_paid_amount": 6000.0,
    "remaining_amount": 2050.0,
    "invoice_status": "partially_paid"
}
```

### طرق الدفع المدعومة
- `bank_transfer` - تحويل بنكي
- `cash` - دفع نقدي
- `check` - شيك
- `card` - بطاقة ائتمان

---

## 5️⃣ عرض سجل الدفعات

### Endpoint
```
GET /payments/{invoice_id}
```

### Response
```json
{
    "status": "success",
    "data": [
        {
            "id": 1,
            "invoice_id": 1,
            "amount": 3000.0,
            "payment_date": "2026-07-11",
            "payment_method": "bank_transfer",
            "reference_number": "TR12345",
            "status": "completed",
            "created_at": "2026-07-11T00:07:00"
        },
        {
            "id": 2,
            "invoice_id": 1,
            "amount": 3000.0,
            "payment_date": "2026-07-11",
            "payment_method": "bank_transfer",
            "reference_number": "TR12345",
            "status": "completed",
            "created_at": "2026-07-11T00:07:00"
        }
    ]
}
```

---

## 6️⃣ إحصائيات التحصيل

### Endpoint
```
GET /collection-summary/{client_id}
```

### Response
```json
{
    "status": "success",
    "data": {
        "total_invoiced": 8050.0,
        "total_paid": 6000.0,
        "overdue_amount": 2050.0,
        "collection_rate": 74.5
    }
}
```

### الشرح
- `total_invoiced` - إجمالي الفواتير
- `total_paid` - ما تم تحصيله فعلياً
- `overdue_amount` - المتعثرة
- `collection_rate` - نسبة التحصيل كنسبة مئوية

---

## 7️⃣ تحديث حالة الفاتورة

### Endpoint
```
PUT /invoices/{id}/status
```

### Request Body
```json
{
    "new_status": "paid"
}
```

### Response
```json
{
    "status": "success",
    "message": "Invoice status updated to paid"
}
```

---

## 🛠️ أمثلة PowerShell

### إنشاء فاتورة
```powershell
$body = @{
    client_id = 1
    invoice_number = "INV-2026-002"
    issue_date = "2026-07-11"
    due_date = "2026-08-11"
    tax_percentage = 15
    items = @(
        @{ description = "استشارات"; quantity = 5; unit_price = 1000 }
    )
} | ConvertTo-Json -Depth 3

$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/invoicing/invoices" `
    -Method POST -ContentType "application/json" -Body $body

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

### تسجيل دفعة
```powershell
$body = @{
    invoice_id = 1
    amount = 4000
    payment_date = "2026-07-12"
    payment_method = "check"
    reference_number = "CHK-98765"
} | ConvertTo-Json

$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/invoicing/payments" `
    -Method POST -ContentType "application/json" -Body $body

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

### عرض الفواتير
```powershell
$resp = Invoke-WebRequest -Uri "http://127.0.0.1:3333/api/invoicing/invoices?client_id=1" `
    -Method GET

$resp.Content | ConvertFrom-Json | ConvertTo-Json
```

---

## 📊 حالات الخطأ

### 404 - الفاتورة غير موجودة
```json
{
    "detail": "Invoice not found"
}
```

### 400 - المبلغ يتجاوز الفاتورة
```json
{
    "detail": "Payment exceeds invoice total"
}
```

### 500 - خطأ في الاتصال
```json
{
    "detail": "Database connection failed"
}
```

---

## 📈 سير العمل الموصى به

1. **إنشاء الفاتورة** ← POST /invoices
2. **عرض الفواتير** ← GET /invoices
3. **تسجيل دفعة** ← POST /payments
4. **عرض الإحصائيات** ← GET /collection-summary/{id}
5. **متابعة السجل** ← GET /payments/{invoice_id}

---

**آخر تحديث**: 11 يوليو 2026
**الإصدار**: 1.0.0
