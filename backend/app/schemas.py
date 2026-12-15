from datetime import date, datetime, time
from typing import Literal
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class ReadModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class CustomerOut(ReadModel):
    id: str
    name: str
    phone: str
    email: str
    channel: str
    consent: str
    status: str


class AppointmentIn(BaseModel):
    customerId: str
    service: str = Field(min_length=1, max_length=300)
    date: date
    time: time
    duration: int = Field(gt=0, le=1440)
    status: Literal["Scheduled", "Confirmed", "Completed", "Cancelled", "No-show"] = "Scheduled"
    notes: str = ""


class AppointmentOut(AppointmentIn):
    id: str


class ReminderOut(ReadModel):
    id: str
    appointmentId: str
    scheduledAt: datetime
    channel: str
    status: str


class ReminderPatch(BaseModel):
    status: Literal["Simulation completed", "Simulation failed", "Blocked", "Cancelled"]


class CallIn(BaseModel):
    customerId: str
    appointmentId: str
    date: datetime
    duration: str
    purpose: str
    outcome: Literal["Appointment confirmed", "Rescheduling requested", "Appointment cancelled", "No answer", "Customer unavailable"]
    notes: str = ""
    simulated: Literal[True] = True


class CallOut(CallIn):
    id: str


class AssistantIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    language: str
    greeting: str
    escalation: str


class BusinessIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    email: EmailStr
    phone: str
    address: str
    timeZone: str
    open: time
    close: time
    duration: int = Field(gt=0, le=1440)


class LoginIn(BaseModel):
    identifier: str = Field(min_length=1, max_length=320)
    password: str = Field(min_length=1, max_length=1024)
    rememberMe: bool = True


class AdminSetupIn(BaseModel):
    setupToken: str = Field(min_length=24, max_length=512)
    companyName: str = Field(min_length=1, max_length=200)
    firstName: str = Field(min_length=1, max_length=100)
    lastName: str = Field(min_length=1, max_length=100)
    username: str = Field(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9_.-]+$")
    email: EmailStr
    password: str = Field(min_length=12, max_length=1024)

    @field_validator("companyName", "firstName", "lastName", "username", mode="before")
    @classmethod
    def trim_required_text(cls, value):
        return value.strip() if isinstance(value, str) else value
