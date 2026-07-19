#!/usr/bin/env python
from config import get_connection_string
import pyodbc

conn = pyodbc.connect(get_connection_string())
cursor = conn.cursor()

# Get list of tables
cursor.execute("SELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_TYPE='BASE TABLE' ORDER BY TABLE_NAME")
all_tables = [row[0] for row in cursor.fetchall()]

print("Portal tables check:")
portal_tables = ['sys_settings', 'client_users', 'client_requests', 'client_notifications', 'client_reports', 'email_templates']
for t in portal_tables:
    if t in all_tables:
        print(f"  ✅ {t}")
    else:
        print(f"  ❌ {t}")

print(f"\nTotal tables in database: {len(all_tables)}")
print("\nAll table names:")
for t in sorted(all_tables):
    print(f"  - {t}")

conn.close()
