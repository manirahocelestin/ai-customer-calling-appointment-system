from datetime import date, datetime, time, timedelta, timezone
import os
from uuid import uuid4

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from .database import get_db
from .auth import require_user, router as auth_router
from .models import Appointment, AssistantSettings, BusinessSettings, CallHistory, Customer, Reminder
from .schemas import AppointmentIn, AssistantIn, BusinessIn, CallIn, ReminderPatch

app = FastAPI(title="CallPilot AI Local API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://127.0.0.1:5173")], allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "PUT", "OPTIONS"], allow_headers=["Content-Type"])
app.include_router(auth_router)


def cust(c):
    return {"id": c.name, "name": c.name, "phone": c.phone, "email": c.email, "channel": c.channel, "consent": c.consent, "status": c.status}


def appt(a):
    return {"id": a.id, "customerId": a.customer_name, "service": a.service, "date": a.appointment_date.isoformat(), "time": a.appointment_time.strftime("%H:%M"), "duration": a.duration, "status": "Scheduled" if a.status == "Needs confirmation" else a.status, "notes": a.notes}


def reminder(r):
    return {"id": r.id, "appointmentId": r.appointment_id, "scheduledAt": r.scheduled_at.isoformat(), "channel": r.channel, "status": r.status}


def call(c):
    return {"id": c.id, "customerId": c.customer_name, "appointmentId": c.appointment_id, "date": c.occurred_at.isoformat(), "duration": c.duration, "purpose": c.purpose, "outcome": c.outcome, "notes": c.notes, "simulated": True}


def ensure_seed(db: Session):
    if not db.scalar(select(Customer).limit(1)):
        names = ["Olivia Rhye", "Phoenix Baker", "Lana Steiner", "Demi Wilkinson", "Candice Wu"]
        for i, name in enumerate(names):
            db.add(Customer(name=name, email=name.lower().replace(" ", ".") + "@example.com", phone=f"(212) 555-01{48+i:02d}", channel=["Phone call", "SMS", "Email"][i % 3], consent="Granted" if i < 3 else "Pending", status="Active"))
        db.flush()
    if not db.scalar(select(AssistantSettings).limit(1)):
        db.add(AssistantSettings(id=1, name="Emma", language="English (United States)", greeting="Hello, this is {assistant} from {business}. I am contacting you about your upcoming appointment.", escalation="Request human assistance"))
    if not db.scalar(select(BusinessSettings).limit(1)):
        db.add(BusinessSettings(id=1, name="Summit Business Services", email="hello@example.com", phone="(212) 555-0100", address="100 Market Street, New York, NY 10005", time_zone="America/New_York", open_time=time(9), close_time=time(17), default_duration=30))
    if not db.scalar(select(Appointment).limit(1)):
        db.flush()
        customers = list(db.scalars(select(Customer).limit(5)))
        for i, c in enumerate(customers):
            db.add(Appointment(id=f"APT-{uuid4().hex[:10]}", customer_name=c.name, service=["Consultation", "Annual checkup", "Project review"][i % 3], appointment_date=date.today() + timedelta(days=i), appointment_time=time(9 + i, 30), duration=30, status="Confirmed" if i == 0 else "Scheduled", notes=""))
    db.flush()
    appointments = list(db.scalars(select(Appointment).order_by(Appointment.appointment_date).limit(20)))
    if not db.scalar(select(Reminder).limit(1)):
        for i, appointment in enumerate(appointments):
            customer = db.get(Customer, appointment.customer_name)
            consented = customer is not None and customer.status == "Active" and customer.consent == "Granted"
            status = "Cancelled" if appointment.status == "Cancelled" else "Scheduled" if consented else "Blocked"
            db.add(Reminder(id=f"REM-{uuid4().hex[:10]}", appointment_id=appointment.id, scheduled_at=datetime.combine(appointment.appointment_date - timedelta(days=1), appointment.appointment_time, tzinfo=timezone.utc), channel=customer.channel if customer else "Phone call", status=status))
    if not db.scalar(select(CallHistory).limit(1)):
        for i, appointment in enumerate(appointments[:5]):
            customer = db.get(Customer, appointment.customer_name)
            if customer and customer.status == "Active" and customer.consent == "Granted":
                db.add(CallHistory(id=f"CALL-{uuid4().hex[:10]}", customer_name=customer.name, appointment_id=appointment.id, occurred_at=datetime.now(timezone.utc) - timedelta(days=i + 1), duration="0:42", purpose="Appointment confirmation", outcome="Appointment confirmed" if i == 0 else "No answer", notes="", simulated=True))
    db.commit()


def validate_appointment_slot(db: Session, body: AppointmentIn, exclude_id: str | None = None):
    old = db.get(Appointment, exclude_id) if exclude_id else None
    unchanged_slot = old is not None and old.appointment_date == body.date and old.appointment_time == body.time
    if not unchanged_slot and (body.date < date.today() or (body.date == date.today() and body.time < datetime.now().time().replace(tzinfo=None))):
        raise HTTPException(422, "Appointment date and time cannot be in the past")
    start = datetime.combine(body.date, body.time)
    end = start + timedelta(minutes=body.duration)
    existing = db.scalars(select(Appointment).where(Appointment.appointment_date == body.date, Appointment.status != "Cancelled"))
    for item in existing:
        if item.id == exclude_id: continue
        other_start = datetime.combine(item.appointment_date, item.appointment_time)
        if start < other_start + timedelta(minutes=item.duration) and other_start < end:
            raise HTTPException(409, "Appointment time conflicts with an existing appointment")


@app.on_event("startup")
def startup_seed():
    from .database import SessionLocal
    with SessionLocal() as db:
        ensure_seed(db)


@app.get("/health")
def health(db: Session = Depends(get_db)):
    db.execute(select(1))
    return {"status": "ok", "database": "connected"}


@app.get("/api/customers", dependencies=[Depends(require_user)])
def customers(db: Session = Depends(get_db)):
    return [cust(c) for c in db.scalars(select(Customer).order_by(Customer.name))]


@app.get("/api/customers/{customer_id}", dependencies=[Depends(require_user)])
def customer_detail(customer_id: str, db: Session = Depends(get_db)):
    c = db.get(Customer, customer_id)
    if not c: raise HTTPException(404, "Customer not found")
    return {**cust(c), "appointments": [appt(a) for a in c.appointments]}


@app.get("/api/appointments", dependencies=[Depends(require_user)])
def appointments(db: Session = Depends(get_db)):
    return [appt(a) for a in db.scalars(select(Appointment).order_by(Appointment.appointment_date, Appointment.appointment_time))]


@app.post("/api/appointments", status_code=201, dependencies=[Depends(require_user)])
def create_appointment(body: AppointmentIn, db: Session = Depends(get_db)):
    if not db.get(Customer, body.customerId): raise HTTPException(422, "Customer not found")
    validate_appointment_slot(db, body)
    a = Appointment(id=f"APT-{uuid4().hex[:10]}", customer_name=body.customerId, service=body.service.strip(), appointment_date=body.date, appointment_time=body.time, duration=body.duration, status=body.status, notes=body.notes)
    db.add(a); db.flush()
    c = db.get(Customer, body.customerId)
    db.add(Reminder(id=f"REM-{uuid4().hex[:10]}", appointment_id=a.id, scheduled_at=datetime.combine(body.date - timedelta(days=1), body.time, tzinfo=timezone.utc), channel=c.channel, status="Scheduled" if c.status == "Active" and c.consent == "Granted" else "Blocked"))
    db.commit(); db.refresh(a)
    return appt(a)


@app.patch("/api/appointments/{appointment_id}", dependencies=[Depends(require_user)])
def update_appointment(appointment_id: str, body: AppointmentIn, db: Session = Depends(get_db)):
    a = db.get(Appointment, appointment_id)
    if not a: raise HTTPException(404, "Appointment not found")
    if not db.get(Customer, body.customerId): raise HTTPException(422, "Customer not found")
    validate_appointment_slot(db, body, appointment_id)
    a.customer_name=body.customerId; a.service=body.service.strip(); a.appointment_date=body.date; a.appointment_time=body.time; a.duration=body.duration; a.status=body.status; a.notes=body.notes
    for r in a.reminders:
        if body.status == "Cancelled" and r.status in {"Scheduled", "Blocked"}: r.status="Cancelled"
        elif r.status == "Scheduled": r.scheduled_at=datetime.combine(body.date - timedelta(days=1), body.time, tzinfo=timezone.utc)
    db.commit(); db.refresh(a); return appt(a)


@app.get("/api/reminders", dependencies=[Depends(require_user)])
def reminders(db: Session = Depends(get_db)):
    return [reminder(r) for r in db.scalars(select(Reminder).order_by(Reminder.scheduled_at.desc()))]


@app.patch("/api/reminders/{reminder_id}", dependencies=[Depends(require_user)])
def update_reminder(reminder_id: str, body: ReminderPatch, db: Session = Depends(get_db)):
    if body.status not in {"Simulation completed", "Simulation failed", "Blocked", "Cancelled"}: raise HTTPException(422, "Invalid simulated reminder status")
    r = db.get(Reminder, reminder_id)
    if not r: raise HTTPException(404, "Reminder not found")
    a = r.appointment; c = a.customer
    if c.status != "Active" or c.consent != "Granted": r.status="Blocked"
    else: r.status=body.status
    db.commit(); db.refresh(r); return reminder(r)


@app.get("/api/call-history", dependencies=[Depends(require_user)])
def call_history(db: Session = Depends(get_db)):
    return [call(c) for c in db.scalars(select(CallHistory).order_by(CallHistory.occurred_at.desc()))]


@app.post("/api/call-history", status_code=201, dependencies=[Depends(require_user)])
def add_call(body: CallIn, db: Session = Depends(get_db)):
    a = db.get(Appointment, body.appointmentId); c = db.get(Customer, body.customerId)
    if not a or not c or a.customer_name != c.name: raise HTTPException(422, "Customer and related appointment must match")
    if c.status != "Active" or c.consent != "Granted": raise HTTPException(403, "Call simulation requires active customer and granted consent")
    row = CallHistory(id=f"CALL-{uuid4().hex[:10]}", customer_name=c.name, appointment_id=a.id, occurred_at=body.date, duration=body.duration, purpose=body.purpose, outcome=body.outcome, notes=body.notes, simulated=True)
    db.add(row)
    if body.outcome == "Appointment confirmed": a.status="Confirmed"
    db.commit(); db.refresh(row); return call(row)


@app.get("/api/assistant-settings", dependencies=[Depends(require_user)])
def assistant_settings(db: Session = Depends(get_db)):
    s=db.get(AssistantSettings,1)
    return {"name":s.name,"language":s.language,"greeting":s.greeting,"escalation":s.escalation}


@app.put("/api/assistant-settings", dependencies=[Depends(require_user)])
def put_assistant(body: AssistantIn, db: Session = Depends(get_db)):
    s=db.get(AssistantSettings,1)
    if not s: s=AssistantSettings(id=1,**body.model_dump());db.add(s)
    else:
        for k,v in body.model_dump().items(): setattr(s,k,v)
    db.commit(); return {"name":s.name,"language":s.language,"greeting":s.greeting,"escalation":s.escalation}


@app.get("/api/business-settings", dependencies=[Depends(require_user)])
def business_settings(db: Session = Depends(get_db)):
    s=db.get(BusinessSettings,1)
    return {"name":s.name,"email":s.email,"phone":s.phone,"address":s.address,"timeZone":s.time_zone,"open":s.open_time.strftime("%H:%M"),"close":s.close_time.strftime("%H:%M"),"duration":s.default_duration}


@app.put("/api/business-settings", dependencies=[Depends(require_user)])
def put_business(body: BusinessIn, db: Session = Depends(get_db)):
    s=db.get(BusinessSettings,1); values={"name":body.name,"email":str(body.email),"phone":body.phone,"address":body.address,"time_zone":body.timeZone,"open_time":body.open,"close_time":body.close,"default_duration":body.duration}
    if not s: s=BusinessSettings(id=1,**values);db.add(s)
    else:
        for k,v in values.items(): setattr(s,k,v)
    db.commit(); return business_settings(db)
