-- =====================================================
-- مراكز التكلفة — Practice Management
-- أقسام المكتب (ضرائب، مراجعة، محاسبة، مأموريات…)
-- منفصل عن TBL005 في إكسترا (دليل محاسبي)
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_CostCenters')
CREATE TABLE PM_CostCenters (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    CostCenterCode NVARCHAR(20) NOT NULL,
    CostCenterName NVARCHAR(150) NOT NULL,
    CostCenterNameEn NVARCHAR(150),
    ParentGuide UNIQUEIDENTIFIER REFERENCES PM_CostCenters(CardGuide),
    IsActive BIT DEFAULT 1,
    SortOrder INT DEFAULT 0,
    Notes NVARCHAR(500),
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
);

-- فهرس للبحث
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_CostCenters_Code' AND object_id = OBJECT_ID('PM_CostCenters'))
CREATE UNIQUE INDEX IX_PM_CostCenters_Code ON PM_CostCenters(CostCenterCode);
