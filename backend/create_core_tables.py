import os
import sys
sys.path.insert(0, os.path.dirname(__file__))
from config import get_connection_string
import pyodbc

conn = pyodbc.connect(get_connection_string(), timeout=10)
cursor = conn.cursor()

# Create PM_CostCenters
sql = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_CostCenters')
CREATE TABLE PM_CostCenters (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    CostCenterCode NVARCHAR(20) NOT NULL,
    CostCenterName NVARCHAR(150) NOT NULL,
    CostCenterNameEn NVARCHAR(150),
    ParentGuide UNIQUEIDENTIFIER,
    IsActive BIT DEFAULT 1,
    SortOrder INT DEFAULT 0,
    Notes NVARCHAR(500),
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql)
    conn.commit()
    print("✅ PM_CostCenters created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Clients
sql2 = """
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
    CostCenterGuide UNIQUEIDENTIFIER,
    AgentGuide UNIQUEIDENTIFIER,
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql2)
    conn.commit()
    print("✅ PM_Clients created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Employees
sql3 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Employees')
CREATE TABLE PM_Employees (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeName NVARCHAR(200) NOT NULL,
    Role NVARCHAR(100),
    CostCenterGuide UNIQUEIDENTIFIER,
    Phone NVARCHAR(50),
    Email NVARCHAR(100),
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE(),
    UpdatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql3)
    conn.commit()
    print("✅ PM_Employees created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Users
sql4 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Users')
CREATE TABLE PM_Users (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    UserName NVARCHAR(100) UNIQUE NOT NULL,
    FullName NVARCHAR(200),
    PasswordHash NVARCHAR(200),
    Email NVARCHAR(100),
    Phone NVARCHAR(50),
    RoleGuide UNIQUEIDENTIFIER,
    IsActive BIT DEFAULT 1,
    LastLoginAt DATETIME,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql4)
    conn.commit()
    print("✅ PM_Users created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Roles
sql5 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Roles')
CREATE TABLE PM_Roles (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleCode NVARCHAR(50) UNIQUE NOT NULL,
    RoleName NVARCHAR(200) NOT NULL,
    RoleLevel INT DEFAULT 0,
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql5)
    conn.commit()
    print("✅ PM_Roles created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Tasks
sql6 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Tasks')
CREATE TABLE PM_Tasks (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER,
    TaskTitle NVARCHAR(300) NOT NULL,
    Status NVARCHAR(50) DEFAULT 'مفتوحة',
    AssignedTo NVARCHAR(200),
    DueDate DATETIME,
    Priority INT DEFAULT 2,
    Notes NVARCHAR(MAX),
    ApprovalStatus NVARCHAR(50),
    ApprovalNote NVARCHAR(500),
    ApprovedBy NVARCHAR(200),
    ApprovedAt DATETIME,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql6)
    conn.commit()
    print("✅ PM_Tasks created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Missions
sql7 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Missions')
CREATE TABLE PM_Missions (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER,
    MissionNumber NVARCHAR(50),
    Authority NVARCHAR(200),
    MissionDate DATETIME DEFAULT GETDATE(),
    AssignedTo NVARCHAR(200),
    Status NVARCHAR(50) DEFAULT 'مجدول',
    GPS_Lat FLOAT,
    GPS_Long FLOAT,
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql7)
    conn.commit()
    print("✅ PM_Missions created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Contracts
sql8 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Contracts')
CREATE TABLE PM_Contracts (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER,
    ContractNumber NVARCHAR(100),
    StartDate DATETIME,
    EndDate DATETIME,
    ServiceType NVARCHAR(200),
    Amount DECIMAL(18,2),
    CurrencyCode NVARCHAR(10) DEFAULT 'EGP',
    Notes NVARCHAR(MAX),
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql8)
    conn.commit()
    print("✅ PM_Contracts created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Documents
sql9 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Documents')
CREATE TABLE PM_Documents (
    CardGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER,
    MissionGuide UNIQUEIDENTIFIER,
    TaskGuide UNIQUEIDENTIFIER,
    DocumentName NVARCHAR(300) NOT NULL,
    DocumentType NVARCHAR(100),
    DriveFileId NVARCHAR(500),
    DriveWebLink NVARCHAR(1000),
    FileSize BIGINT,
    Version INT DEFAULT 1,
    UploadedBy NVARCHAR(200),
    UploadedAt DATETIME DEFAULT GETDATE(),
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql9)
    conn.commit()
    print("✅ PM_Documents created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_GpsLog
sql10 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_GpsLog')
CREATE TABLE PM_GpsLog (
    LogGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeGuide UNIQUEIDENTIFIER NOT NULL,
    MissionGuide UNIQUEIDENTIFIER,
    Latitude FLOAT NOT NULL,
    Longitude FLOAT NOT NULL,
    EventType NVARCHAR(50) DEFAULT 'check-in',
    RecordedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql10)
    conn.commit()
    print("✅ PM_GpsLog created")
except Exception as e:
    print(f"❌ {e}")

# Create PM_Emails
sql11 = """
IF NOT EXISTS (SELECT * FROM sys.tables WHERE name = 'PM_Emails')
CREATE TABLE PM_Emails (
    EmailGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    Subject NVARCHAR(500),
    FromAddress NVARCHAR(200),
    ToAddress NVARCHAR(MAX),
    Body NVARCHAR(MAX),
    ReceivedAt DATETIME DEFAULT GETDATE(),
    ClientGuide UNIQUEIDENTIFIER,
    TaskGuide UNIQUEIDENTIFIER,
    IsProcessed BIT DEFAULT 0,
    CreatedAt DATETIME DEFAULT GETDATE()
)
"""
try:
    cursor.execute(sql11)
    conn.commit()
    print("✅ PM_Emails created")
except Exception as e:
    print(f"❌ {e}")

# Seed admin user  
try:
    cursor.execute("SELECT 1 FROM PM_Users WHERE UserName = 'admin'")
    if not cursor.fetchone():
        import hashlib
        pw_hash = hashlib.sha256('admin123'.encode()).hexdigest()
        cursor.execute("""
            INSERT INTO PM_Users (UserName, FullName, PasswordHash, Email, IsActive)
            VALUES ('admin', 'مدير النظام', ?, 'admin@office.com', 1)
        """, (pw_hash,))
        conn.commit()
        print("✅ تم إنشاء مستخدم admin (كلمة المرور: admin123)")
except Exception as e:
    print(f"❌ خطأ في إنشاء المستخدم: {e}")

conn.close()
print("\n✅ اكتملت عملية إنشاء الجداول!")
