"""
Settings & Initialization APIs
Developer Only
"""
from fastapi import APIRouter, HTTPException
from datetime import datetime
import os
import pyodbc

router = APIRouter(prefix="/api/settings", tags=["Settings"])

def get_db_connection():
    """Get database connection"""
    try:
        from config import get_connection_string
        import pyodbc
        conn = pyodbc.connect(get_connection_string(), timeout=10)
        return conn
    except Exception as e:
        print(f"Connection error: {e}")
        return None

def init_settings_db(connection):
    """Compatibility function"""
    pass

@router.post("/initialize-tables")
async def initialize_tables():
    """Create all missing Practice Management / portal / billing tables (IF NOT EXISTS only)."""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    try:
        from pm_schema import ensure_all_tables
        return ensure_all_tables(conn)
    except Exception as e:
        try:
            conn.rollback()
        except Exception:
            pass
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")
    finally:
        try:
            conn.close()
        except Exception:
            pass

@router.get("/system")
async def get_system_settings():
    """Get system settings"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT setting_key, setting_value, setting_type 
            FROM sys_settings 
            WHERE is_sensitive = 0
            ORDER BY setting_key
        """)
        
        settings = {}
        for row in cursor.fetchall():
            key, value, type_ = row[0], row[1], row[2]
            
            if type_ == 'number':
                settings[key] = float(value) if value else 0
            elif type_ == 'boolean':
                settings[key] = value == '1' or value.lower() == 'true'
            else:
                settings[key] = value
        
        return {
            "status": "success",
            "data": settings,
            "count": len(settings)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        try:
            conn.close()
        except:
            pass


@router.put("/system/{setting_key}")
async def update_system_setting(setting_key: str, value: str):
    """Update a system setting"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id FROM sys_settings WHERE setting_key = ?
        """, (setting_key,))
        
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail=f"Setting '{setting_key}' not found")
        
        cursor.execute("""
            UPDATE sys_settings 
            SET setting_value = ?, updated_at = GETDATE()
            WHERE setting_key = ?
        """, (value, setting_key))
        
        conn.commit()
        
        return {
            "status": "success",
            "message": f"Setting '{setting_key}' updated successfully",
            "setting_key": setting_key,
            "new_value": value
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

@router.post("/system/batch-update")
async def batch_update_settings(updates: dict):
    """Batch update settings"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        updated_count = 0
        failed = []
        
        for key, value in updates.items():
            try:
                cursor.execute("""
                    UPDATE sys_settings 
                    SET setting_value = ?, updated_at = GETDATE()
                    WHERE setting_key = ?
                """, (value, key))
                
                if cursor.rowcount > 0:
                    updated_count += 1
                else:
                    failed.append(key)
                    
            except Exception as e:
                failed.append(f"{key}: {str(e)}")
        
        conn.commit()
        
        return {
            "status": "success" if not failed else "partial",
            "message": f"Updated {updated_count} settings",
            "updated_count": updated_count,
            "failed": failed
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

@router.post("/system")
async def create_system_setting(setting_key: str, setting_value: str, setting_type: str = "string", description: str = ""):
    """Create a new system setting"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        # Check if setting already exists
        cursor.execute("SELECT id FROM sys_settings WHERE setting_key = ?", (setting_key,))
        if cursor.fetchone():
            raise HTTPException(status_code=409, detail=f"Setting '{setting_key}' already exists")
        
        cursor.execute("""
            INSERT INTO sys_settings (setting_key, setting_value, setting_type, description, created_at, updated_at)
            VALUES (?, ?, ?, ?, GETDATE(), GETDATE())
        """, (setting_key, setting_value, setting_type, description))
        
        conn.commit()
        
        return {
            "status": "success",
            "message": f"Setting '{setting_key}' created successfully",
            "setting_key": setting_key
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

@router.patch("/system/{setting_key}")
async def patch_system_setting(setting_key: str, setting_value: str = None, description: str = None):
    """Patch a system setting (update specific fields)"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        if setting_value is not None:
            cursor.execute("""
                UPDATE sys_settings 
                SET setting_value = ?, updated_at = GETDATE()
                WHERE setting_key = ?
            """, (setting_value, setting_key))
        
        if description is not None:
            cursor.execute("""
                UPDATE sys_settings 
                SET description = ?, updated_at = GETDATE()
                WHERE setting_key = ?
            """, (description, setting_key))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail=f"Setting '{setting_key}' not found")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": f"Setting '{setting_key}' patched successfully"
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

@router.delete("/system/{setting_key}")
async def delete_system_setting(setting_key: str):
    """Delete a system setting"""
    conn = get_db_connection()
    if not conn:
        raise HTTPException(status_code=500, detail="Database connection failed")
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM sys_settings WHERE setting_key = ?", (setting_key,))
        
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail=f"Setting '{setting_key}' not found")
        
        conn.commit()
        
        return {
            "status": "success",
            "message": f"Setting '{setting_key}' deleted successfully"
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

@router.get("/health-check")
async def health_check():
    """System health check"""
    conn = get_db_connection()
    if not conn:
        return {"status": "error", "message": "No database connection"}
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM pm_clients")
        clients_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM pm_users")
        users_count = cursor.fetchone()[0]
        
        cursor.execute("SELECT COUNT(*) FROM client_requests")
        requests_count = cursor.fetchone()[0]
        
        return {
            "status": "healthy",
            "database": "connected",
            "statistics": {
                "total_clients": clients_count,
                "total_users": users_count,
                "client_requests": requests_count
            },
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": str(e)
        }
    finally:
        try:
            conn.close()
        except:
            pass
