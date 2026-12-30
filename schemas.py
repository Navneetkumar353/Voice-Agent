from datetime import date, time
from enum import StrEnum

from pydantic import BaseModel


class VisitStatus(StrEnum):
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    RESCHEDULE_REQUESTED = "reschedule_requested"


class Customer(BaseModel):
    customer_id: str
    name: str
    do_not_call: bool = False


class Technician(BaseModel):
    technician_id: str
    name: str


class Visit(BaseModel):
    visit_id: str
    customer_id: str
    technician_id: str
    visit_date: date
    time_slot: time
    status: VisitStatus = VisitStatus.SCHEDULED