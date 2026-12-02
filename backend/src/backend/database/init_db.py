"""Create the tables and insert sample data.

Run from the backend folder:  uv run python -m backend.database.init_db
"""
from datetime import date

from sqlalchemy import text

from backend.database.connectiondb import Base, SessionLocal, engine
from backend.database.modles import Employee, LeaveBalance, LeaveRequest  # noqa: F401

EMAIL = "vimal0162003@gmail.com"
FIRST_EMPLOYEE_ID = 1001  # employee IDs are 1001, 1002, 1003, ...

SAMPLE_EMPLOYEES = [
    ("Arun Kumar", "Engineering", date(2022, 1, 10)),
    ("Priya Sharma", "Human Resources", date(2021, 6, 15)),
    ("Rahul Verma", "Finance", date(2023, 3, 1)),
    ("Sneha Reddy", "Marketing", date(2020, 11, 20)),
    ("Karthik Raj", "Engineering", date(2024, 7, 5)),
]


def init_db() -> None:
    Base.metadata.create_all(bind=engine)

    with SessionLocal() as db:
        if db.query(Employee).count() > 0:
            print("Sample data already present - skipping insert.")
            return

        for i, (name, dept, joined) in enumerate(SAMPLE_EMPLOYEES):
            emp = Employee(
                employee_id=FIRST_EMPLOYEE_ID + i, name=name, email=EMAIL, department=dept, joining_date=joined
            )
            db.add(emp)
            db.flush()
            db.add(LeaveBalance(employee_id=emp.employee_id, casual_leave=6, sick_leave=4, earned_leave=5))

        # Next employee added later gets the following number (e.g. 1006).
        db.execute(text("SELECT setval('employees_employee_id_seq', (SELECT MAX(employee_id) FROM employees))"))
        db.commit()
        print(f"Created tables and inserted {len(SAMPLE_EMPLOYEES)} employees with leave balances.")


if __name__ == "__main__":
    init_db()
