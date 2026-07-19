from config import get_connection_string
import pyodbc

try:
    conn = pyodbc.connect(get_connection_string(), timeout=5)
    cur = conn.cursor()
    
    # جداول Enterprise - بدون Foreign Keys لأن الجداول المرجعية لم تُنشأ بعد
    tables_sql = [
        # RBAC - Roles
        """IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'PM_Roles_Full')
CREATE TABLE PM_Roles_Full (
    RoleGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleCode NVARCHAR(50) UNIQUE NOT NULL,
    RoleName NVARCHAR(200) NOT NULL,
    RoleLevel INT DEFAULT 0,
    Description NVARCHAR(MAX),
    IsActive BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
)""",
        # Cases - الحالات/الملفات
        """IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'PM_Cases')
CREATE TABLE PM_Cases (
    CaseGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    ClientGuide UNIQUEIDENTIFIER NOT NULL,
    CaseCode NVARCHAR(50),
    CaseName NVARCHAR(300) NOT NULL,
    CaseType NVARCHAR(100),
    Status NVARCHAR(50) DEFAULT 'مفتوحة',
    RiskLevel INT DEFAULT 1,
    OwnerGuide UNIQUEIDENTIFIER,
    ManagerGuide UNIQUEIDENTIFIER,
    SLADays INT DEFAULT 0,
    StartDate DATETIME DEFAULT GETDATE(),
    DueDate DATETIME,
    ApprovedAt DATETIME,
    ApprovedBy UNIQUEIDENTIFIER,
    ClosedAt DATETIME,
    Budget DECIMAL(18,2),
    ActualCost DECIMAL(18,2),
    CreatedAt DATETIME DEFAULT GETDATE()
)""",
        # Workflow Tasks - مهام سير العمل
        """IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'PM_WorkflowTasks')
CREATE TABLE PM_WorkflowTasks (
    TaskGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    CaseGuide UNIQUEIDENTIFIER NOT NULL,
    ClientGuide UNIQUEIDENTIFIER,
    TaskCode NVARCHAR(50),
    TaskName NVARCHAR(300) NOT NULL,
    TaskType NVARCHAR(100),
    Sequence INT DEFAULT 0,
    Status NVARCHAR(50) DEFAULT 'مفتوحة',
    Priority INT DEFAULT 3,
    AssignedToGuide UNIQUEIDENTIFIER,
    ReviewedByGuide UNIQUEIDENTIFIER,
    StartDate DATETIME,
    DueDate DATETIME,
    ActualDuration INT,
    EstimatedDuration INT,
    CompletedAt DATETIME,
    Notes NVARCHAR(MAX),
    CreatedAt DATETIME DEFAULT GETDATE()
)""",
        # Permissions - الصلاحيات
        """IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'PM_Permissions_Full')
CREATE TABLE PM_Permissions_Full (
    PermGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    RoleGuide UNIQUEIDENTIFIER NOT NULL,
    Module NVARCHAR(50),
    Action NVARCHAR(50),
    CanDo BIT DEFAULT 1,
    CreatedAt DATETIME DEFAULT GETDATE()
)""",
        # Hierarchy - الهيكل التنظيمي
        """IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'PM_Hierarchy')
CREATE TABLE PM_Hierarchy (
    HierarchyGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EmployeeGuide UNIQUEIDENTIFIER NOT NULL,
    ManagerGuide UNIQUEIDENTIFIER,
    DepartmentGuide UNIQUEIDENTIFIER,
    ReportingLevel INT DEFAULT 0,
    EffectiveDate DATE DEFAULT CAST(GETDATE() AS DATE),
    EndDate DATE,
    IsActive BIT DEFAULT 1
)""",
        # Audit Log - سجل التدقيق
        """IF NOT EXISTS (SELECT 1 FROM sys.tables WHERE name = 'PM_AuditLog')
CREATE TABLE PM_AuditLog (
    LogGuide UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
    EntityType NVARCHAR(100),
    EntityGuide UNIQUEIDENTIFIER,
    Action NVARCHAR(50),
    ChangedByGuide UNIQUEIDENTIFIER,
    OldValue NVARCHAR(MAX),
    NewValue NVARCHAR(MAX),
    Reason NVARCHAR(500),
    IPAddress NVARCHAR(50),
    Timestamp DATETIME DEFAULT GETDATE()
)"""
    ]
    
    for sql in tables_sql:
        try:
            cur.execute(sql)
            conn.commit()
            # استخراج اسم الجدول من SQL
            table_name = sql.split("'")[1]
            print(f"✅ {table_name} - تم الإنشاء أو موجود")
        except Exception as e:
            print(f"⚠️ خطأ: {e}")
    
    # إدراج الأدوار الأساسية (5 مستويات)
    try:
        cur.execute("SELECT 1 FROM PM_Roles_Full WHERE RoleCode = 'PARTNER'")
        if not cur.fetchone():
            roles = [
                ('PARTNER', 'شريك/صاحب المكتب', 1),
                ('DIRECTOR', 'مدير قطاع', 2),
                ('MANAGER', 'مدير', 3),
                ('SENIOR', 'محاسب أول', 4),
                ('JUNIOR', 'محاسب مبتدئ', 5),
            ]
            for code, name, level in roles:
                cur.execute(
                    "INSERT INTO PM_Roles_Full (RoleCode, RoleName, RoleLevel) VALUES (?, ?, ?)",
                    (code, name, level)
                )
            conn.commit()
            print("✅ تم إنشاء 5 أدوار أساسية")
    except Exception as e:
        print(f"⚠️ خطأ في إدراج الأدوار: {e}")
    
    conn.close()
    print("\n✅ اكتمل إعداد قاعدة البيانات بنجاح!")
    
except Exception as e:
    print(f"❌ خطأ في الاتصال: {e}")
