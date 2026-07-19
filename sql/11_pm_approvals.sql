-- =====================================================
-- نظام الموافقات — إضافة أعمدة للمهام
-- نفّذ بعد 04_pm_tasks.sql
-- =====================================================

IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
AND NOT EXISTS (SELECT * FROM sys.columns WHERE object_id = OBJECT_ID('PM_Tasks') AND name = 'ApprovalStatus')
BEGIN
    ALTER TABLE PM_Tasks ADD ApprovalStatus NVARCHAR(50) DEFAULT N'لا يتطلب';  -- لا يتطلب | بانتظار الموافقة | معتمد | مرفوض
    ALTER TABLE PM_Tasks ADD ApprovedBy NVARCHAR(100);
    ALTER TABLE PM_Tasks ADD ApprovedAt DATETIME;
    ALTER TABLE PM_Tasks ADD RejectionNote NVARCHAR(500);
    PRINT 'تم إضافة أعمدة الموافقة.';
END
