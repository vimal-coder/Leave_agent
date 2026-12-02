from datetime import date

from pydantic import BaseModel, ConfigDict


class EmployeeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    employee_id: int
    name: str
    email: str
    department: str
    joining_date: date


class LeaveBalanceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    casual_leave: int
    sick_leave: int
    earned_leave: int


class LeaveRequestCreate(BaseModel):
    employee_id: int
    leave_type: str
    start_date: date
    end_date: date
    reason: str


class LeaveRequestOut(LeaveRequestCreate):
    model_config = ConfigDict(from_attributes=True)

    request_id: int
    status: str
