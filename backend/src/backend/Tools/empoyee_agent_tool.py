from langchain_core.tools import tool
from sqlalchemy import text

from backend.database.connectiondb import AsyncSessionLocal

LEAVE_COLUMNS = {"casual": "casual_leave", "sick": "sick_leave", "earned": "earned_leave"}


async def run_query(sql: str, params: dict) -> list[dict]:
    """Run a SQL query and return the rows as a list of dicts."""
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(text(sql), params)).mappings().all()
        return [{k: str(v) if hasattr(v, "isoformat") else v for k, v in row.items()} for row in rows]


@tool
async def get_employee_details(employee_id: int | None = None, name: str | None = None):
    """Get employee details (id, name, email, department, joining_date) by employee_id or name."""
    if employee_id:
        rows = await run_query("SELECT * FROM employees WHERE employee_id = :id", {"id": employee_id})
    elif name:
        rows = await run_query("SELECT * FROM employees WHERE name ILIKE :name", {"name": f"%{name}%"})
    else:
        return {"success": False, "message": "Give employee_id or name"}

    if not rows:
        return {"success": False, "message": "Employee not found"}
    return {"success": True, "employee": rows[0] if len(rows) == 1 else rows}


@tool
async def get_leave_balance(employee_id: int):
    """Get employee details with casual, sick and earned leave balance by employee_id."""
    rows = await run_query(
        """
        SELECT e.employee_id, e.name, e.email, e.department, e.joining_date,
               b.casual_leave, b.sick_leave, b.earned_leave
        FROM employees e
        JOIN leave_balances b ON b.employee_id = e.employee_id
        WHERE e.employee_id = :id
        """,
        {"id": employee_id},
    )
    if not rows:
        return {"success": False, "message": "Leave balance not found"}
    return {"success": True, "leave_balance": rows[0]}


@tool
async def check_leave_type_balance(employee_id: int, leave_type: str, requested_days: int = 0):
    """Check one leave type (casual, sick, earned) for an employee and if it covers requested_days."""
    column = LEAVE_COLUMNS.get(leave_type.lower().replace("_leave", ""))
    if not column:
        return {"success": False, "message": "leave_type must be casual, sick or earned"}

    rows = await run_query(
        f"SELECT {column} AS available FROM leave_balances WHERE employee_id = :id",
        {"id": employee_id},
    )
    if not rows:
        return {"success": False, "message": "Leave balance not found"}

    available = rows[0]["available"]
    return {
        "success": True,
        "leave_type": column,
        "available_days": available,
        "is_sufficient": available >= requested_days,
    }


employee_tools = [get_employee_details, get_leave_balance, check_leave_type_balance]
