-- =====================================================
-- العملاء — Practice Management
-- ملف العميل 360° — منفصل عن TBL016 (إكسترا)
-- يمكن ربط AgentGuide بـ TBL016 للتوافق مع الفواتير
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Clients')
CREATE TABLE PM_Clients (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientName NVARCHAR(200) NOT NULL,
    CardNumber NVARCHAR(50),
    TaxCode NVARCHAR(50),
    Phone NVARCHAR(50),
    Mobile NVARCHAR(50),
    Email NVARCHAR(100),
    Address NVARCHAR(500),
    RiskScore INT DEFAULT 0,
    SLA_Days INT DEFAULT 7,
    ETA_Status NVARCHAR(50),
    CostCenterGuide UNIQUEIDENTIFIER REFERENCES PM_CostCenters(CardGuide),
    AgentGuide UNIQUEIDENTIFIER,  -- ربط مع TBL016 (العملاء في إكسترا)
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
);

-- فهرس
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Clients_TaxCode' AND object_id = OBJECT_ID('PM_Clients'))
CREATE INDEX IX_PM_Clients_TaxCode ON PM_Clients(TaxCode);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Clients_AgentGuide' AND object_id = OBJECT_ID('PM_Clients'))
CREATE INDEX IX_PM_Clients_AgentGuide ON PM_Clients(AgentGuide);
