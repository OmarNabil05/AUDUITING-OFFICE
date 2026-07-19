# سكربتات SQL — Practice Management

## الترتيب

نفّذ السكربتات بالترتيب التالي (أو نفّذ كل ملف يدوياً):

| # | الملف | الوظيفة |
|---|-------|---------|
| 01 | `01_pm_cost_centers.sql` | مراكز التكلفة (أقسام المكتب) |
| 02 | `02_pm_clients.sql` | العملاء |
| 03 | `03_pm_contracts.sql` | العقود |
| 04 | `04_pm_tasks.sql` | المهام |
| 05 | `05_pm_missions.sql` | المأموريات |
| 06 | `06_pm_documents.sql` | المستندات |
| 07 | `07_pm_employees.sql` | الموظفون |
| 08 | `08_pm_gps_log.sql` | تتبع GPS |
| 09 | `09_pm_activity_log.sql` | سجل النشاط |
| 10 | `10_seed_cost_centers.sql` | بيانات أولية لمراكز التكلفة |
| 11 | `11_pm_approvals.sql` | أعمدة الموافقة على المهام |
| 12 | `12_pm_emails.sql` | جدول تكامل الإيميل |

## التنفيذ

```sql
-- في SQL Server: أنشئ قاعدة جديدة أو استخدم قائمة
USE PracticeManagement;
GO

-- نفّذ كل ملف بالترتيب من 01 إلى 09
```

## الربط مع إكسترا

- **TBL016** (إكسترا) = العملاء/الأطراف
- **PM_Clients** = ملف العميل في Practice Management
- الحقل `AgentGuide` في PM_Clients يربط مع TBL016.CardGuide

راجع `docs/XTRA_TABLES_REFERENCE.md` للتفاصيل.
