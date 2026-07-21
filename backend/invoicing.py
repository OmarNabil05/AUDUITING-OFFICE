"""
Invoicing & Collection System APIs
فوترة وتحصيل
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime, timedelta
from decimal import Decimal
import pyodbc
from enum import Enum

class InvoiceStatus(str, Enum):
    DRAFT = "draft"
    ISSUED = "issued"
    SENT = "sent"
    PARTIALLY_PAID = "partially_paid"
    PAID = "paid"
    OVERDUE = "overdue"
    CANCELLED = "cancelled"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"
    REFUNDED = "refunded"

class InvoiceCreate(BaseModel):
    client_id: int
    invoice_number: str
    issue_date: str
    due_date: str
    description: str = ""
    items: list = []  # List of {description, quantity, unit_price}
    tax_percentage: float = 0.0
    notes: str = ""

class PaymentCreate(BaseModel):
    invoice_id: int
    amount: float
    payment_date: str
    payment_method: str = "bank_transfer"  # bank_transfer, cash, check, card
    reference_number: str = ""
    notes: str = ""

router = APIRouter(prefix="/api/invoicing", tags=["Invoicing & Collection"])

def get_db_connection():
    """Get database connection"""
    try:
        from config import get_connection_string
        conn = pyodbc.connect(get_connection_string(), timeout=10)
        return conn
    except Exception as e:
        print(f"Connection error: {e}")
        return None

def parse_sql_datetime(value: str, field_name: str = "date") -> datetime:
    """Parse ISO/HTML date strings into datetime for typed ODBC binding.
    Avoids SQL Server locale issues with nvarchar date conversion (error 242).
    """
    if isinstance(value, datetime):
        return value
    s = (value or "").strip()
    if not s:
        raise HTTPException(status_code=400, detail=f"{field_name} is required")
    try:
        if "T" in s:
            return datetime.fromisoformat(s.replace("Z", ""))
        if " " in s:
            return datetime.fromisoformat(s)
        return datetime.strptime(s[:10], "%Y-%m-%d")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid {field_name} format: {value}")

# ============= INVOICES =============

@router.post("/invoices")
async def create_invoice(invoice_data: InvoiceCreate):
    """Create a new invoice"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        # Calculate totals
        subtotal = 0.0
        for item in invoice_data.items:
            subtotal += item['quantity'] * item['unit_price']
        
        tax_amount = subtotal * (invoice_data.tax_percentage / 100)
        total_amount = subtotal + tax_amount
        issue_date = parse_sql_datetime(invoice_data.issue_date, "issue_date")
        due_date = parse_sql_datetime(invoice_data.due_date, "due_date")
        
        # Insert invoice
        cursor.execute("""
            INSERT INTO invoices 
            (client_id, invoice_number, issue_date, due_date, subtotal, tax_percentage, tax_amount, total_amount, description, notes, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'draft', GETDATE(), GETDATE())
        """, (invoice_data.client_id, invoice_data.invoice_number, issue_date, due_date, 
              subtotal, invoice_data.tax_percentage, tax_amount, total_amount, invoice_data.description, invoice_data.notes))
        
        cursor.execute("SELECT @@IDENTITY")
        invoice_id = cursor.fetchone()[0]
        
        # Insert items
        for item in invoice_data.items:
            cursor.execute("""
                INSERT INTO invoice_items 
                (invoice_id, description, quantity, unit_price, line_total)
                VALUES (?, ?, ?, ?, ?)
            """, (invoice_id, item['description'], item['quantity'], item['unit_price'], 
                  item['quantity'] * item['unit_price']))
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Invoice created successfully",
            "invoice_id": invoice_id,
            "invoice_number": invoice_data.invoice_number,
            "total_amount": total_amount
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/invoices")
async def list_invoices(
    client_id: int = None,
    status: str = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100)
):
    """List invoices with filtering"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        query = """
            SELECT id, client_id, invoice_number, issue_date, due_date, 
                   subtotal, tax_amount, total_amount, paid_amount, status, created_at
            FROM invoices
            WHERE 1=1
        """
        params = []
        
        if client_id:
            query += " AND client_id = ?"
            params.append(client_id)
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        query += " ORDER BY issue_date DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
        params.extend([skip, limit])
        
        cursor.execute(query, params)
        
        invoices = []
        for row in cursor.fetchall():
            remaining = row[7] - (row[8] or 0)  # total - paid
            invoices.append({
                "id": row[0],
                "client_id": row[1],
                "invoice_number": row[2],
                "issue_date": row[3].isoformat() if row[3] else None,
                "due_date": row[4].isoformat() if row[4] else None,
                "subtotal": row[5],
                "tax_amount": row[6],
                "total_amount": row[7],
                "paid_amount": row[8] or 0,
                "remaining_amount": remaining,
                "status": row[9],
                "created_at": row[10].isoformat() if row[10] else None
            })
        
        return {
            "status": "success",
            "data": invoices,
            "count": len(invoices)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/invoices/{invoice_id}")
async def get_invoice(invoice_id: int):
    """Get invoice details with items"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        # Get invoice
        cursor.execute("""
            SELECT id, client_id, invoice_number, issue_date, due_date, 
                   subtotal, tax_percentage, tax_amount, total_amount, paid_amount, 
                   status, description, notes, created_at
            FROM invoices
            WHERE id = ?
        """, (invoice_id,))
        
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Invoice not found")
        
        # Get items
        cursor.execute("""
            SELECT description, quantity, unit_price, line_total
            FROM invoice_items
            WHERE invoice_id = ?
        """, (invoice_id,))
        
        items = []
        for item_row in cursor.fetchall():
            items.append({
                "description": item_row[0],
                "quantity": item_row[1],
                "unit_price": item_row[2],
                "line_total": item_row[3]
            })
        
        remaining = row[8] - (row[9] or 0)
        
        return {
            "status": "success",
            "data": {
                "id": row[0],
                "client_id": row[1],
                "invoice_number": row[2],
                "issue_date": row[3].isoformat() if row[3] else None,
                "due_date": row[4].isoformat() if row[4] else None,
                "subtotal": row[5],
                "tax_percentage": row[6],
                "tax_amount": row[7],
                "total_amount": row[8],
                "paid_amount": row[9] or 0,
                "remaining_amount": remaining,
                "status": row[10],
                "description": row[11],
                "notes": row[12],
                "created_at": row[13].isoformat() if row[13] else None,
                "items": items
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.put("/invoices/{invoice_id}/status")
async def update_invoice_status(invoice_id: int, new_status: str):
    """Update invoice status"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE invoices
            SET status = ?, updated_at = GETDATE()
            WHERE id = ?
        """, (new_status, invoice_id))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Invoice not found")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": f"Invoice status updated to {new_status}"
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

# ============= PAYMENTS & COLLECTION =============

@router.post("/payments")
async def record_payment(payment_data: PaymentCreate):
    """Record a payment for an invoice"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        # Get invoice info
        cursor.execute("""
            SELECT total_amount, paid_amount, status
            FROM invoices
            WHERE id = ?
        """, (payment_data.invoice_id,))
        
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Invoice not found")
        
        total_amount = float(row[0])
        previously_paid = float(row[1] or 0)
        current_status = row[2]
        
        new_paid_amount = previously_paid + float(payment_data.amount)
        
        if new_paid_amount > total_amount:
            raise HTTPException(status_code=400, detail="Payment exceeds invoice total")
        
        # Determine new status
        if new_paid_amount >= total_amount:
            new_status = "paid"
        elif new_paid_amount > 0:
            new_status = "partially_paid"
        else:
            new_status = current_status
        
        # Record payment
        payment_date = parse_sql_datetime(payment_data.payment_date, "payment_date")
        cursor.execute("""
            INSERT INTO payments
            (invoice_id, amount, payment_date, payment_method, reference_number, notes, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'completed', GETDATE())
        """, (payment_data.invoice_id, payment_data.amount, payment_date,
              payment_data.payment_method, payment_data.reference_number, payment_data.notes))
        
        cursor.execute("SELECT @@IDENTITY")
        payment_id = cursor.fetchone()[0]
        
        # Update invoice
        cursor.execute("""
            UPDATE invoices
            SET paid_amount = ?, status = ?, updated_at = GETDATE()
            WHERE id = ?
        """, (new_paid_amount, new_status, payment_data.invoice_id))
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Payment recorded successfully",
            "payment_id": payment_id,
            "new_paid_amount": new_paid_amount,
            "remaining_amount": total_amount - new_paid_amount,
            "invoice_status": new_status
        }
        
    except Exception as e:
        try:
            conn.rollback()
        except:
            pass
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/payments/{invoice_id}")
async def get_invoice_payments(invoice_id: int):
    """Get all payments for an invoice"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, amount, payment_date, payment_method, reference_number, status, created_at
            FROM payments
            WHERE invoice_id = ?
            ORDER BY payment_date DESC
        """, (invoice_id,))
        
        payments = []
        for row in cursor.fetchall():
            payments.append({
                "id": row[0],
                "amount": row[1],
                "payment_date": row[2].isoformat() if row[2] else None,
                "payment_method": row[3],
                "reference_number": row[4],
                "status": row[5],
                "created_at": row[6].isoformat() if row[6] else None
            })
        
        return {
            "status": "success",
            "data": payments,
            "count": len(payments)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/collection-summary/{client_id}")
async def get_collection_summary(client_id: int):
    """Get collection summary for a client"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        # Total invoiced
        cursor.execute("""
            SELECT COALESCE(SUM(total_amount), 0)
            FROM invoices
            WHERE client_id = ? AND status != 'cancelled'
        """, (client_id,))
        total_invoiced = cursor.fetchone()[0]
        
        # Total paid
        cursor.execute("""
            SELECT COALESCE(SUM(paid_amount), 0)
            FROM invoices
            WHERE client_id = ? AND status != 'cancelled'
        """, (client_id,))
        total_paid = cursor.fetchone()[0]
        
        # Overdue amount
        cursor.execute("""
            SELECT COALESCE(SUM(total_amount - COALESCE(paid_amount, 0)), 0)
            FROM invoices
            WHERE client_id = ? AND status = 'overdue'
        """, (client_id,))
        overdue_amount = cursor.fetchone()[0]
        
        # Unpaid invoices count
        cursor.execute("""
            SELECT COUNT(*)
            FROM invoices
            WHERE client_id = ? AND status IN ('issued', 'sent', 'partially_paid', 'overdue')
        """, (client_id,))
        unpaid_count = cursor.fetchone()[0]
        
        return {
            "status": "success",
            "data": {
                "total_invoiced": total_invoiced,
                "total_paid": total_paid,
                "total_outstanding": total_invoiced - total_paid,
                "overdue_amount": overdue_amount,
                "unpaid_invoices_count": unpaid_count,
                "collection_rate": round((total_paid / total_invoiced * 100) if total_invoiced > 0 else 0, 2)
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass
