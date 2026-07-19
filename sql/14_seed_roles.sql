-- بيانات أولية — الأدوار
IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
AND NOT EXISTS (SELECT 1 FROM PM_Roles)
BEGIN
    INSERT INTO PM_Roles (CardGuide, RoleCode, RoleName, SortOrder) VALUES
        (NEWID(), 'PARTNER', N'شريك', 1),
        (NEWID(), 'DIRECTOR', N'مدير قطاع', 2),
        (NEWID(), 'MANAGER', N'مدير', 3),
        (NEWID(), 'SENIOR', N'أقدم', 4),
        (NEWID(), 'JUNIOR', N'مبتدئ', 5),
        (NEWID(), 'BILLING', N'الفوترة', 6),
        (NEWID(), 'HR', N'موارد بشرية', 7),
        (NEWID(), 'ADMIN', N'مدير نظام', 8);
    PRINT 'تم إدراج الأدوار.';
END
