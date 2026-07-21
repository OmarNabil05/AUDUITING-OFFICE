"""
Expenses Management System APIs
نظام تسجيل المصروفات
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from datetime import datetime
import pyodbc
from enum import Enum

class ExpenseCategory(str, Enum):
    OFFICE_SUPPLIES = "office_supplies"
    UTILITIES = "utilities"
    SALARIES = "salaries"
    RENT = "rent"
    TRAVEL = "travel"
    MEALS = "meals"
    TRAINING = "training"
    MAINTENANCE = "maintenance"
    INSURANCE = "insurance"
    OTHER = "other"

class ExpenseStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    PAID = "paid"

class ExpenseCreate(BaseModel):
    employee_id: int
    category: str
    amount: float
    expense_date: str
    description: str
    receipt_url: str = ""
    project_id: int = None
    notes: str = ""

class ExpenseApproval(BaseModel):
    expense_id: int
    action: str  # approve or reject
    approval_notes: str = ""

router = APIRouter(prefix="/api/expenses", tags=["Expenses Management"])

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

# ============= EXPENSES =============

@router.post("/")
async def create_expense(expense_data: ExpenseCreate):
    """Create a new expense"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        expense_date = parse_sql_datetime(expense_data.expense_date, "expense_date")
        
        cursor.execute("""
            INSERT INTO expenses
            (employee_id, category, amount, expense_date, description, receipt_url, project_id, notes, status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'draft', GETDATE(), GETDATE())
        """, (expense_data.employee_id, expense_data.category, expense_data.amount, expense_date,
              expense_data.description, expense_data.receipt_url, expense_data.project_id, expense_data.notes))
        
        cursor.execute("SELECT @@IDENTITY")
        expense_id = cursor.fetchone()[0]
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Expense recorded successfully",
            "expense_id": expense_id,
            "amount": expense_data.amount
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

@router.get("/")
async def list_expenses(
    employee_id: int = None,
    category: str = None,
    status: str = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100)
):
    """List expenses with filtering"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        query = """
            SELECT id, employee_id, category, amount, expense_date, 
                   description, status, created_at
            FROM expenses
            WHERE 1=1
        """
        params = []
        
        if employee_id:
            query += " AND employee_id = ?"
            params.append(employee_id)
        
        if category:
            query += " AND category = ?"
            params.append(category)
        
        if status:
            query += " AND status = ?"
            params.append(status)
        
        query += " ORDER BY expense_date DESC OFFSET ? ROWS FETCH NEXT ? ROWS ONLY"
        params.extend([skip, limit])
        
        cursor.execute(query, params)
        
        expenses = []
        for row in cursor.fetchall():
            expenses.append({
                "id": row[0],
                "employee_id": row[1],
                "category": row[2],
                "amount": row[3],
                "expense_date": row[4].isoformat() if row[4] else None,
                "description": row[5],
                "status": row[6],
                "created_at": row[7].isoformat() if row[7] else None
            })
        
        return {
            "status": "success",
            "data": expenses,
            "count": len(expenses)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.get("/{expense_id}")
async def get_expense(expense_id: int):
    """Get expense details"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id, employee_id, category, amount, expense_date, 
                   description, receipt_url, project_id, notes, status, 
                   approved_by, approval_date, approval_notes, created_at
            FROM expenses
            WHERE id = ?
        """, (expense_id,))
        
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Expense not found")
        
        return {
            "status": "success",
            "data": {
                "id": row[0],
                "employee_id": row[1],
                "category": row[2],
                "amount": row[3],
                "expense_date": row[4].isoformat() if row[4] else None,
                "description": row[5],
                "receipt_url": row[6],
                "project_id": row[7],
                "notes": row[8],
                "status": row[9],
                "approved_by": row[10],
                "approval_date": row[11].isoformat() if row[11] else None,
                "approval_notes": row[12],
                "created_at": row[13].isoformat() if row[13] else None
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.put("/{expense_id}/submit")
async def submit_expense_for_approval(expense_id: int):
    """Submit expense for approval"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE expenses
            SET status = 'submitted', updated_at = GETDATE()
            WHERE id = ? AND status = 'draft'
        """, (expense_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=400, detail="Expense must be in draft status")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Expense submitted for approval"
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

@router.post("/{expense_id}/approval")
async def approve_expense(expense_id: int, approval_data: ExpenseApproval):
    """Approve or reject an expense"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        new_status = "approved" if approval_data.action == "approve" else "rejected"
        
        cursor.execute("""
            UPDATE expenses
            SET status = ?, approved_by = 1, approval_date = GETDATE(), approval_notes = ?, updated_at = GETDATE()
            WHERE id = ? AND status = 'submitted'
        """, (new_status, approval_data.approval_notes, expense_id))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=400, detail="Expense not found or not in submitted status")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": f"Expense {approval_data.action}d successfully",
            "new_status": new_status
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

@router.get("/stats/summary")
async def get_expenses_summary(start_date: str = None, end_date: str = None):
    """Get expenses summary"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        # Total expenses by category (all open statuses so dashboard matches totals)
        cursor.execute("""
            SELECT category, COUNT(*) as count, SUM(amount) as total
            FROM expenses
            WHERE status IN ('draft', 'submitted', 'approved', 'paid')
            GROUP BY category
        """)
        
        by_category = {}
        for row in cursor.fetchall():
            by_category[row[0]] = {
                "count": row[1],
                "total": row[2]
            }
        
        # Total by status
        cursor.execute("""
            SELECT status, COUNT(*) as count, SUM(amount) as total
            FROM expenses
            GROUP BY status
        """)
        
        by_status = {}
        for row in cursor.fetchall():
            by_status[row[0]] = {
                "count": row[1],
                "total": row[2]
            }
        
        # Overall totals
        cursor.execute("""
            SELECT 
                SUM(CASE WHEN status='draft' THEN amount ELSE 0 END) as draft_total,
                SUM(CASE WHEN status='submitted' THEN amount ELSE 0 END) as submitted_total,
                SUM(CASE WHEN status='approved' THEN amount ELSE 0 END) as approved_total,
                SUM(CASE WHEN status='rejected' THEN amount ELSE 0 END) as rejected_total,
                SUM(CASE WHEN status='paid' THEN amount ELSE 0 END) as paid_total
            FROM expenses
        """)
        
        totals_row = cursor.fetchone()
        
        return {
            "status": "success",
            "data": {
                "by_category": by_category,
                "by_status": by_status,
                "totals": {
                    "draft": totals_row[0] or 0,
                    "submitted": totals_row[1] or 0,
                    "approved": totals_row[2] or 0,
                    "rejected": totals_row[3] or 0,
                    "paid": totals_row[4] or 0,
                    "grand_total": (totals_row[0] or 0) + (totals_row[1] or 0) + (totals_row[2] or 0) + (totals_row[3] or 0) + (totals_row[4] or 0)
                }
            }
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass

@router.delete("/{expense_id}")
async def delete_expense(expense_id: int):
    """Delete an expense (only draft status)"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            DELETE FROM expenses
            WHERE id = ? AND status = 'draft'
        """, (expense_id,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=400, detail="Only draft expenses can be deleted")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": "Expense deleted successfully"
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
