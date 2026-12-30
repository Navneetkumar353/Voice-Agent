from datetime import date, time
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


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


class CustomerIntent(StrEnum):
    CONTINUE = "continue"
    CANCEL = "cancel"
    RESCHEDULE = "reschedule"
    UNAVAILABLE = "unavailable"
    OPT_OUT = "opt_out"


class CustomerDetails(BaseModel):
    appliance: str | None = Field(
        default=None,
        description="Type of appliance requiring repair.",
    )

    problem: str | None = Field(
        default=None,
        description="Problem reported by the customer.",
    )

    landmark: str | None = Field(
        default=None,
        description="Landmark near the customer's address.",
    )

    preferred_time: time | None = Field(
        default=None,
        description="Explicit preferred appointment time in 24-hour format.",
    )

    urgent: bool = Field(
        default=False,
        description="Whether the reported problem requires urgent human review.",
    )

    intent: CustomerIntent = Field(
        default=CustomerIntent.CONTINUE,
        description="Current appointment-related intent of the customer.",
    )

    customer_question: str | None = Field(
        default=None,
        description="Question the customer asks about repair services or pricing.",
    )

    @field_validator("preferred_time")
    @classmethod
    def normalize_preferred_time(
        cls,
        value: time | None,
    ) -> time | None:
        if value is None:
            return None

        return value.replace(tzinfo=None)