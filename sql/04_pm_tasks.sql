-- =====================================================
-- المهام — Practice Management
-- Tasks مع ربط بالعميل وWorkflow
-- =====================================================

IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
CREATE TABLE PM_Tasks (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER REFERENCES PM_Clients(CardGuide),
    TaskTitle NVARCHAR(300) NOT NULL,
    TaskType NVARCHAR(50),
    Status NVARCHAR(50) DEFAULT N'مفتوحة',
    Priority INT DEFAULT 0,
    AssignedTo NVARCHAR(100),
    DueDate DATE,
    CompletedAt DATETIME,
    SLA_Days INT,
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE(),
    WorkflowTemplateId UNIQUEIDENTIFIER
);

IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Tasks_Client' AND object_id = OBJECT_ID('PM_Tasks'))
CREATE INDEX IX_PM_Tasks_Client ON PM_Tasks(ClientGuide);
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_PM_Tasks_Status' AND object_id = OBJECT_ID('PM_Tasks'))
CREATE INDEX IX_PM_Tasks_Status ON PM_Tasks(Status);
