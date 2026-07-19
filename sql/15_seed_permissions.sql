-- صلاحيات افتراضية لمدير النظام (ADMIN)
-- يُنفّذ بعد 14_seed_roles
DECLARE @AdminRole UNIQUEIDENTIFIER;
SELECT TOP 1 @AdminRole = CardGuide FROM PM_Roles WHERE RoleCode = 'ADMIN';

IF @AdminRole IS NOT NULL AND EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Permissions')
AND NOT EXISTS (SELECT 1 FROM PM_Permissions WHERE RoleGuide = @AdminRole)
BEGIN
    INSERT INTO PM_Permissions (CardGuide, RoleGuide, PermissionCode, PermissionName, CanView, CanCreate, CanEdit, CanDelete, CanApprove) VALUES
        (NEWID(), @AdminRole, 'PM_CLIENTS', N'العملاء', 1, 1, 1, 1, 0),
        (NEWID(), @AdminRole, 'PM_TASKS', N'المهام', 1, 1, 1, 1, 1),
        (NEWID(), @AdminRole, 'PM_MISSIONS', N'المأموريات', 1, 1, 1, 1, 1),
        (NEWID(), @AdminRole, 'PM_COST_CENTERS', N'مراكز التكلفة', 1, 1, 1, 1, 0),
        (NEWID(), @AdminRole, 'PM_APPROVALS', N'الموافقات', 1, 0, 0, 0, 1),
        (NEWID(), @AdminRole, 'PM_USERS', N'إدارة المستخدمين', 1, 1, 1, 1, 0),
        (NEWID(), @AdminRole, 'PM_PERMISSIONS', N'الصلاحيات', 1, 1, 1, 1, 0),
        (NEWID(), @AdminRole, 'PM_SETTINGS', N'الإعدادات', 1, 1, 1, 1, 0),
        (NEWID(), @AdminRole, 'PM_REPORTS', N'التقارير', 1, 0, 0, 0, 0);
    PRINT 'تم إدراج صلاحيات ADMIN.';
END
