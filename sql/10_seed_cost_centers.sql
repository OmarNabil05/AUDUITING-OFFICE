-- =====================================================
-- بيانات أولية — مراكز التكلفة
-- نفّذ بعد 01_pm_cost_centers.sql
-- =====================================================

IF EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_CostCenters')
AND NOT EXISTS (SELECT 1 FROM PM_CostCenters)
BEGIN
    INSERT INTO PM_CostCenters (CardGuide, CostCenterCode, CostCenterName, SortOrder)
    VALUES
        (NEWID(), 'TAX', N'الضرائب', 1),
        (NEWID(), 'AUDIT', N'المراجعة', 2),
        (NEWID(), 'ACC', N'المحاسبة', 3),
        (NEWID(), 'MISS', N'المأموريات', 4),
        (NEWID(), 'CONS', N'الاستشارات', 5);
    PRINT 'تم إدراج مراكز التكلفة الافتراضية.';
END
