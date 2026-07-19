"""Create correspondence tables + backfill existing portal requests as inbound."""
from config import get_connection_string
import pyodbc
from pm_schema import ensure_all_tables
from correspondence import create_inbound_from_portal

conn = pyodbc.connect(get_connection_string(), timeout=15)
print(ensure_all_tables(conn))

cur = conn.cursor()
cur.execute(
    """
    SELECT id, client_id, title, description, priority
    FROM client_requests
    WHERE id NOT IN (
        SELECT PortalRequestId FROM PM_Correspondence
        WHERE PortalRequestId IS NOT NULL AND Direction = 'IN'
    )
    """
)
rows = cur.fetchall()
print("backfill candidates:", len(rows))
for r in rows:
    gid = create_inbound_from_portal(
        conn,
        portal_request_id=int(r[0]),
        portal_client_id=int(r[1]),
        subject=r[2] or f"طلب #{r[0]}",
        body=r[3],
        priority=r[4] or "normal",
    )
    print("  inbound", r[0], "->", gid)

cur.execute("SELECT COUNT(*) FROM PM_Correspondence")
print("PM_Correspondence count:", cur.fetchone()[0])
conn.close()
print("done")
