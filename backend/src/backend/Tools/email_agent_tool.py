import asyncio
import smtplib
from email.message import EmailMessage
from html import escape

from langchain_core.tools import tool

from backend.config import settings
from backend.Tools.empoyee_agent_tool import run_query

# Values that change between an approved and a rejected email
STATUS = {
    "approved": {
        "title": "Leave Approved",
        "color": "#2e7d32",
        "note": "Remaining {leave_type} balance: {balance} days.",
    },
    "rejected": {
        "title": "Leave Rejected",
        "color": "#c62828",
        "note": "Not enough {leave_type} balance: {balance} days available, {days} days requested.",
    },
}

SUBJECT_TEMPLATE = "{title} - {leave_type} ({start_date} to {end_date})"

TEXT_TEMPLATE = """Dear {name},

Your leave request has been {status}.

Request ID : {request_id}
Leave Type : {leave_type}
From       : {start_date}
To         : {end_date}
Days       : {days}
Reason     : {reason}

{note}

Regards,
{sender}
"""

HTML_TEMPLATE = """\
<div style="font-family:Arial,sans-serif;max-width:520px;margin:auto;border:1px solid #e0e0e0;border-radius:8px;overflow:hidden">
  <div style="background:{color};color:#fff;padding:16px 20px;font-size:18px">{title}</div>
  <div style="padding:20px;color:#333;font-size:14px">
    <p>Dear {name},</p>
    <p>Your leave request has been <b style="color:{color}">{status}</b>.</p>
    <table style="border-collapse:collapse;width:100%">
      <tr><td style="padding:6px 0;color:#777">Request ID</td><td>{request_id}</td></tr>
      <tr><td style="padding:6px 0;color:#777">Leave Type</td><td>{leave_type}</td></tr>
      <tr><td style="padding:6px 0;color:#777">From</td><td>{start_date}</td></tr>
      <tr><td style="padding:6px 0;color:#777">To</td><td>{end_date}</td></tr>
      <tr><td style="padding:6px 0;color:#777">Days</td><td>{days}</td></tr>
      <tr><td style="padding:6px 0;color:#777">Reason</td><td>{reason}</td></tr>
    </table>
    <p style="margin-top:16px">{note}</p>
    <p style="margin-top:20px">Regards,<br>{sender}</p>
  </div>
</div>
"""


def send_email(to_email: str, subject: str, text_body: str, html_body: str) -> None:
    """Send an email with a plain text and an HTML version using SMTP."""
    msg = EmailMessage()
    msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_USER}>"
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(text_body)
    msg.add_alternative(html_body, subtype="html")

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.send_message(msg)


@tool
async def send_leave_status_email(request_id: int):
    """Send the approved or rejected leave email (from the template) to the employee of a leave request."""
    rows = await run_query(
        """
        SELECT r.request_id, r.leave_type, r.start_date, r.end_date, r.reason, r.status,
               (r.end_date - r.start_date + 1) AS days, e.name, e.email,
               b.casual_leave, b.sick_leave, b.earned_leave
        FROM leave_requests r
        JOIN employees e ON e.employee_id = r.employee_id
        JOIN leave_balances b ON b.employee_id = r.employee_id
        WHERE r.request_id = :id
        """,
        {"id": request_id},
    )
    if not rows:
        return {"success": False, "message": "Leave request not found"}

    data = rows[0]
    if data["status"] not in STATUS:
        return {"success": False, "message": f"Request status is '{data['status']}', nothing to send"}

    data["balance"] = data[data["leave_type"]]  # current balance of this leave type
    data["leave_type"] = data["leave_type"].replace("_", " ").title()  # sick_leave -> Sick Leave
    data["sender"] = settings.SMTP_FROM_NAME
    data.update(STATUS[data["status"]])
    data["note"] = data["note"].format(**data)

    try:
        # smtplib is blocking, so run it in a thread to keep the event loop free
        await asyncio.to_thread(
            send_email,
            data["email"],
            SUBJECT_TEMPLATE.format(**data),
            TEXT_TEMPLATE.format(**data),
            HTML_TEMPLATE.format(**{k: escape(str(v)) for k, v in data.items()}),
        )
    except Exception as e:
        return {"success": False, "message": f"Email not sent: {e}"}

    return {"success": True, "message": f"Leave {data['status']} email sent to {data['email']}"}


email_tools = [send_leave_status_email]
