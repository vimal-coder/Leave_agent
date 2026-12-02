import asyncio
import sys
from datetime import date, timedelta

from sqlalchemy import text

import backend.Tools.email_agent_tool as email_tool
from backend.agents.approval_agent import run_approval_agent
from backend.agents.database_agent import run_database_agent
from backend.database.connectiondb import AsyncSessionLocal
from backend.Tools.empoyee_agent_tool import run_query

sys.stdout.reconfigure(encoding="utf-8")  # so the Windows console can print any character


# ---------------------------------------------------------------------------
# Full workflow test: database agent -> approval agent -> DB check -> email
# ---------------------------------------------------------------------------
async def get_balance(employee_id: int, column: str) -> int:
    rows = await run_query(f"SELECT {column} FROM leave_balances WHERE employee_id = :id", {"id": employee_id})
    return rows[0][column]


def check(label: str, passed: bool) -> bool:
    print(f"  {'PASS' if passed else 'FAIL'}  {label}")
    return passed


async def full_workflow_test(employee_id: int = 1004, leave_type: str = "casual", days: int = 2) -> None:
    column = f"{leave_type}_leave"
    start = date.today() + timedelta(days=7)
    end = start + timedelta(days=days - 1)
    results = []

    # Record emails while still really sending them
    sent_emails = []
    real_send = email_tool.send_email

    def recording_send(to_email, subject, text_body, html_body):
        real_send(to_email, subject, text_body, html_body)
        sent_emails.append({"to": to_email, "subject": subject})

    email_tool.send_email = recording_send

    try:
        print("\n[1] Database Agent - fetch employee details and balance")
        reply = await run_database_agent(f"Give the details and leave balance of employee {employee_id}")
        print(f"  Agent: {reply}")
        employee = (await run_query("SELECT * FROM employees WHERE employee_id = :id", {"id": employee_id}))[0]
        results.append(check("reply mentions the employee name", employee["name"].split()[0] in reply))
        balance_before = await get_balance(employee_id, column)
        print(f"  {column} before: {balance_before}")

        print("\n[2] Approval Agent - apply leave (details given in two messages)")
        thread = f"workflow-test-{date.today()}"
        msg1 = f"I want to apply {leave_type} leave. My employee id is {employee_id}."
        print(f"  You: {msg1}")
        print(f"  Agent: {await run_approval_agent(msg1, thread)}")
        msg2 = f"From {start} to {end}, reason: workflow test"
        print(f"  You: {msg2}")
        print(f"  Agent: {await run_approval_agent(msg2, thread)}")

        print("\n[3] Database - leave_requests and leave_balances updated")
        requests = await run_query(
            "SELECT * FROM leave_requests WHERE employee_id = :id AND start_date = :start",
            {"id": employee_id, "start": start},
        )
        results.append(check("leave request saved in leave_requests", len(requests) == 1))
        if requests:
            print(f"  Saved: {requests[0]}")
        balance_after = await get_balance(employee_id, column)
        print(f"  {column}: {balance_before} -> {balance_after}")
        results.append(check(f"balance reduced by {days} days", balance_after == balance_before - days))

        print("\n[4] Email Agent - approval email sent")
        for e in sent_emails:
            print(f"  To: {e['to']} | Subject: {e['subject']}")
        results.append(check("approval email sent to the employee", any(e["to"] == employee["email"] for e in sent_emails)))

    finally:
        email_tool.send_email = real_send

        print("\n[5] Cleanup - remove test leave and restore balance")
        async with AsyncSessionLocal() as db, db.begin():
            removed = (await db.execute(
                text("DELETE FROM leave_requests WHERE employee_id = :id AND start_date = :start"),
                {"id": employee_id, "start": start},
            )).rowcount
            await db.execute(
                text(f"UPDATE leave_balances SET {column} = {column} + :days WHERE employee_id = :id"),
                {"id": employee_id, "days": days * removed},
            )
        print(f"  Removed {removed} request(s), {column} now {await get_balance(employee_id, column)}")

    print(f"\nRESULT: {sum(results)}/{len(results)} checks passed")


# ---------------------------------------------------------------------------
# Interactive chat with one agent
# ---------------------------------------------------------------------------
async def chat(name: str, run_agent) -> None:
    print(f"\n{name} ready. Type 'exit' to quit.\n")
    while True:
        try:
            query = (await asyncio.to_thread(input, "You: ")).strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not query:
            continue
        if query.lower() in {"exit", "quit", "q"}:
            print("Bye!")
            break

        try:
            print(f"Agent: {await run_agent(query)}\n")
        except Exception as e:
            print(f"Error: {e}\n")


async def main() -> None:
    choice = input(
        "1: Database Agent chat\n2: Approval Agent chat (apply leave)\n"
        "3: Full workflow test\n4: Supervisor chat (all agents + memory)\nChoose: "
    ).strip()
    if choice == "4":
        from backend.agent_superviser.supervisor import run_supervisor
        await chat("Supervisor", run_supervisor)
    elif choice == "3":
        await full_workflow_test()
    elif choice == "2":
        await chat("Approval Agent", run_approval_agent)
    else:
        await chat("Database Agent", run_database_agent)


if __name__ == "__main__":
    asyncio.run(main())
