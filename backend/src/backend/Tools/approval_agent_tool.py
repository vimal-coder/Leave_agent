from datetime import date

from langchain_core.tools import tool
from sqlalchemy import text

from backend.database.connectiondb import AsyncSessionLocal
from backend.Tools.empoyee_agent_tool import LEAVE_COLUMNS, run_query


@tool
async def apply_leave(employee_id: int, leave_type: str, start_date: str, end_date: str, reason: str):
    """
    Apply leave for an employee. Dates must be YYYY-MM-DD.
    leave_type must be casual, sick or earned.
    Checks the balance: if enough days, the leave is approved and the balance is reduced;
    otherwise it is rejected. The request is saved in leave_requests either way.
    """
    column = LEAVE_COLUMNS.get(leave_type.lower().replace("_leave", ""))
    if not column:
        return {"success": False, "message": "leave_type must be casual, sick or earned"}

    try:
        start, end = date.fromisoformat(start_date), date.fromisoformat(end_date)
    except ValueError:
        return {"success": False, "message": "Dates must be in YYYY-MM-DD format"}

    days = (end - start).days + 1
    if days < 1:
        return {"success": False, "message": "end_date must be on or after start_date"}

    async with AsyncSessionLocal() as db, db.begin():
        # 1. Check the balance (row is locked until this transaction ends)
        balance = (await db.execute(
            text(f"SELECT {column} FROM leave_balances WHERE employee_id = :id FOR UPDATE"),
            {"id": employee_id},
        )).scalar()
        if balance is None:
            return {"success": False, "message": "Employee not found"}

        # 2. Approve and reduce the balance, or reject if not enough days
        status = "approved" if balance >= days else "rejected"
        if status == "approved":
            balance -= days
            await db.execute(
                text(f"UPDATE leave_balances SET {column} = :balance WHERE employee_id = :id"),
                {"id": employee_id, "balance": balance},
            )

        # 3. Save the request with its status
        request_id = (await db.execute(
            text("""
                INSERT INTO leave_requests (employee_id, leave_type, start_date, end_date, reason, status)
                VALUES (:id, :type, :start, :end, :reason, :status)
                RETURNING request_id
            """),
            {"id": employee_id, "type": column, "start": start, "end": end, "reason": reason, "status": status},
        )).scalar()

    return {
        "success": True,
        "request_id": request_id,
        "status": status,
        "leave_type": column,
        "days": days,
        "remaining_balance": balance,
    }


@tool
async def get_leave_requests(employee_id: int):
    """Get all leave requests of an employee by employee_id."""
    rows = await run_query(
        "SELECT * FROM leave_requests WHERE employee_id = :id ORDER BY start_date DESC",
        {"id": employee_id},
    )
    return {"success": True, "leave_requests": rows}


approval_tools = [apply_leave, get_leave_requests]
