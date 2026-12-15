"""CallPilot AI Streamlit demo with temporary in-memory state."""

from datetime import date, datetime, time, timedelta

import streamlit as st


st.set_page_config(page_title="CallPilot AI", page_icon="☎️", layout="wide")

CUSTOMERS = [
    {"name": "Olivia Rhye", "email": "olivia.rhye@example.com", "phone": "(212) 555-0148", "consent": "Granted"},
    {"name": "Phoenix Baker", "email": "phoenix.baker@example.com", "phone": "(212) 555-0192", "consent": "Granted"},
    {"name": "Lana Steiner", "email": "lana.steiner@example.com", "phone": "(212) 555-0127", "consent": "Not recorded"},
    {"name": "Demi Wilkinson", "email": "demi.wilkinson@example.com", "phone": "(212) 555-0166", "consent": "Granted"},
    {"name": "Candice Wu", "email": "candice.wu@example.com", "phone": "(212) 555-0183", "consent": "Opted out"},
]


def demo_appointments():
    today = date.today()
    return [
        {"id": "APT-1048", "customer": "Olivia Rhye", "service": "Annual wellness visit", "date": today, "time": time(9, 30), "status": "Confirmed"},
        {"id": "APT-1049", "customer": "Phoenix Baker", "service": "Dental cleaning", "date": today, "time": time(10, 15), "status": "Needs confirmation"},
        {"id": "APT-1050", "customer": "Lana Steiner", "service": "Follow-up consultation", "date": today, "time": time(11), "status": "Confirmed"},
        {"id": "APT-1051", "customer": "Demi Wilkinson", "service": "Initial consultation", "date": today, "time": time(13, 30), "status": "Rescheduled"},
    ]


def init_state():
    if "appointments" not in st.session_state:
        st.session_state.appointments = demo_appointments()
    if "calls" not in st.session_state:
        st.session_state.calls = []
    if "call_started" not in st.session_state:
        st.session_state.call_started = False


def overlaps(candidate_date, candidate_time, appointments, minutes=30):
    start = datetime.combine(candidate_date, candidate_time)
    end = start + timedelta(minutes=minutes)
    for item in appointments:
        existing_start = datetime.combine(item["date"], item["time"])
        existing_end = existing_start + timedelta(minutes=minutes)
        if start < existing_end and existing_start < end:
            return item
    return None


def add_appointment(customer, service, appointment_date, appointment_time):
    if not customer or not service.strip():
        return False, "Customer and service are required."
    if appointment_date < date.today():
        return False, "Choose today or a future date."
    conflict = overlaps(appointment_date, appointment_time, st.session_state.appointments)
    if conflict:
        return False, f"This time conflicts with {conflict['customer']}'s {conflict['service']} appointment."
    existing_ids = {item["id"] for item in st.session_state.appointments}
    next_number = 1052
    while f"APT-{next_number}" in existing_ids:
        next_number += 1
    appointment = {
        "id": f"APT-{next_number}", "customer": customer, "service": service.strip(),
        "date": appointment_date, "time": appointment_time, "status": "Needs confirmation",
    }
    st.session_state.appointments.insert(0, appointment)
    return True, "Demo appointment created successfully."


def customer_consent(name):
    customer = next((item for item in CUSTOMERS if item["name"] == name), None)
    return customer["consent"] if customer else "Not recorded"


init_state()
st.title("☎️ CallPilot AI")
st.caption("Northstar Health · Demo workspace · Python / Streamlit")
page = st.sidebar.radio("Navigate", ["Dashboard", "Customers", "Appointments", "Reminders", "Calling Center", "Call History"], key="page")
st.sidebar.info("Simulation only. No calls or reminders are sent, and no audio is recorded.")


def appointment_table(items):
    rows = [{
        "ID": item["id"], "Customer": item["customer"], "Service": item["service"],
        "Date": item["date"].isoformat(), "Time": item["time"].strftime("%I:%M %p").lstrip("0"), "Status": item["status"],
    } for item in items]
    st.dataframe(rows, use_container_width=True, hide_index=True)


if page == "Dashboard":
    st.header("Dashboard")
    today_items = [item for item in st.session_state.appointments if item["date"] == date.today()]
    c1, c2, c3 = st.columns(3)
    c1.metric("Appointments today", len(today_items))
    c2.metric("Needs confirmation", sum(item["status"] == "Needs confirmation" for item in today_items))
    c3.metric("Simulated calls", len(st.session_state.calls))
    st.subheader("Today's schedule")
    appointment_table(today_items)

elif page == "Customers":
    st.header("Customers")
    query = st.text_input("Search by name or email").strip().lower()
    matches = [person for person in CUSTOMERS if query in (person["name"] + person["email"]).lower()]
    st.dataframe(matches, use_container_width=True, hide_index=True)

elif page == "Appointments":
    st.header("Appointments")
    with st.expander("Create appointment", expanded=True):
        with st.form("appointment_form"):
            customer = st.selectbox("Customer", [person["name"] for person in CUSTOMERS])
            service = st.text_input("Service or reason")
            appt_date = st.date_input("Date", value=date.today(), min_value=date.today())
            appt_time = st.time_input("Start time", value=time(14, 30))
            submitted = st.form_submit_button("Create appointment", type="primary")
        if submitted:
            ok, message = add_appointment(customer, service, appt_date, appt_time)
            (st.success if ok else st.error)(message)
    st.subheader("Schedule")
    appointment_table(sorted(st.session_state.appointments, key=lambda item: (item["date"], item["time"])))
    pending = [item for item in st.session_state.appointments if item["status"] == "Needs confirmation"]
    if pending:
        selected = st.selectbox("Appointment to confirm", pending, format_func=lambda item: f"{item['id']} · {item['customer']} · {item['service']}")
        if st.button("Confirm selected appointment"):
            selected["status"] = "Confirmed"
            st.success(f"{selected['id']} is confirmed.")
            st.rerun()

elif page == "Reminders":
    st.header("Reminder queue")
    st.caption("Preview only. This demo never sends reminders.")
    for item in sorted(st.session_state.appointments, key=lambda row: (row["date"], row["time"])):
        consent = customer_consent(item["customer"])
        eligible = consent == "Granted" and item["status"] != "Rescheduled"
        label = "Ready to preview" if eligible else f"Blocked · consent: {consent}"
        with st.container(border=True):
            left, right = st.columns([4, 1])
            left.markdown(f"**{item['customer']}** · {item['service']}  \n{item['date'].isoformat()} at {item['time'].strftime('%I:%M %p').lstrip('0')} · {label}")
            if eligible and right.button("Simulate", key=f"reminder-{item['id']}"):
                st.session_state.call_appointment = item["id"]
                st.session_state.call_started = False
                st.info("Appointment selected. Open Calling Center from the navigation to simulate it.")

elif page == "Calling Center":
    st.header("Calling Center · Simulation")
    st.warning("No phone call will be placed. This simulation uses sample data and records no audio.")
    eligible = [item for item in st.session_state.appointments if customer_consent(item["customer"]) == "Granted" and item["status"] != "Rescheduled"]
    if not eligible:
        st.info("There are no appointments eligible for this demo simulation.")
    else:
        preferred_id = st.session_state.get("call_appointment")
        preferred_index = next((i for i, item in enumerate(eligible) if item["id"] == preferred_id), 0)
        selected = st.selectbox("Eligible appointment", eligible, index=preferred_index, key="call_select", format_func=lambda item: f"{item['customer']} · {item['service']} · {item['date'].isoformat()} {item['time'].strftime('%I:%M %p')}")
        st.write(f"Consent status: **{customer_consent(selected['customer'])}**")
        if not st.session_state.call_started:
            if st.button("Start simulation", type="primary"):
                st.session_state.call_started = True
                st.rerun()
        else:
            st.info("AI disclosure and greeting shown. Choose a fictional customer response:")
            outcomes = ["Appointment confirmed", "Reschedule requested", "Cancellation requested", "Question raised", "Human assistance requested", "Unclear response"]
            cols = st.columns(3)
            for index, outcome in enumerate(outcomes):
                if cols[index % 3].button(outcome, key=f"outcome-{index}"):
                    result = "Successful" if outcome == "Appointment confirmed" else "Follow-up needed"
                    st.session_state.calls.insert(0, {
                        "Customer": selected["customer"], "Appointment": selected["id"],
                        "Date/time": datetime.now().strftime("%Y-%m-%d %I:%M %p"),
                        "Outcome": outcome, "Result": result,
                    })
                    if outcome == "Appointment confirmed":
                        selected["status"] = "Confirmed"
                    st.session_state.call_started = False
                    st.success(f"Simulation outcome recorded: {outcome}.")
                    st.rerun()

elif page == "Call History":
    st.header("Call history")
    st.caption("Synthetic summaries only. No audio or transcript is stored.")
    if st.session_state.calls:
        st.dataframe(st.session_state.calls, use_container_width=True, hide_index=True)
    else:
        st.info("No calls simulated in this session yet.")

