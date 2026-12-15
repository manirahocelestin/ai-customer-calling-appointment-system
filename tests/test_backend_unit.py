from datetime import date, datetime, time, timedelta, timezone
import hashlib
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from starlette.requests import Request

from backend.app.auth import _identifier_hash, _password_hash, _user_response, _verify_password, require_user
from backend.app.main import validate_appointment_slot
from backend.app.schemas import AdminSetupIn, AppointmentIn, BusinessIn


class FakeDB:
    def __init__(self, appointments=(), session=None, user=None):
        self.appointments = list(appointments)
        self.session = session
        self.user = user
        self.deleted = []
        self.commits = 0

    def scalars(self, _query):
        return self.appointments

    def scalar(self, _query):
        return self.session

    def get(self, _model, _key):
        return self.user

    def delete(self, value):
        self.deleted.append(value)

    def commit(self):
        self.commits += 1


def appointment_input(**overrides):
    values = {"customerId": "alex@example.test", "service": " Consultation ", "date": date.today() + timedelta(days=5), "time": time(10), "duration": 30}
    values.update(overrides)
    return AppointmentIn(**values)


def test_appointment_slot_allows_adjacent_and_unchanged_edit_slots():
    day = date.today() + timedelta(days=5)
    existing = SimpleNamespace(id="A1", appointment_date=day, appointment_time=time(10), duration=30, status="Scheduled")
    validate_appointment_slot(FakeDB([existing]), appointment_input(date=day, time=time(10, 30)))
    validate_appointment_slot(FakeDB([existing]), appointment_input(date=day, time=time(10)), exclude_id="A1")


def test_appointment_slot_rejects_overlap_and_past_dates():
    day = date.today() + timedelta(days=5)
    existing = SimpleNamespace(id="A1", appointment_date=day, appointment_time=time(10), duration=30, status="Scheduled")
    with pytest.raises(HTTPException) as conflict:
        validate_appointment_slot(FakeDB([existing]), appointment_input(date=day, time=time(10, 29)))
    assert conflict.value.status_code == 409
    with pytest.raises(HTTPException) as past:
        validate_appointment_slot(FakeDB(), appointment_input(date=date.today() - timedelta(days=1)))
    assert past.value.status_code == 422


@pytest.mark.parametrize("duration", [1, 1440])
def test_appointment_duration_accepts_schema_boundaries(duration):
    assert appointment_input(duration=duration).duration == duration


@pytest.mark.parametrize("duration", [0, 1441])
def test_appointment_duration_rejects_out_of_range_values(duration):
    with pytest.raises(ValueError):
        appointment_input(duration=duration)


def test_password_hash_verifies_correct_password_and_rejects_bad_encoding():
    encoded = _password_hash("Unit test password 123!")
    assert encoded.startswith("scrypt$16384$8$1$")
    assert _verify_password("Unit test password 123!", encoded)
    assert not _verify_password("wrong", encoded)
    assert not _verify_password("anything", "invalid")


def test_identifier_hash_normalizes_case_and_whitespace():
    assert _identifier_hash("  Alex@Example.test ") == _identifier_hash("alex@example.test")


def test_auth_guard_rejects_missing_session_cookie():
    request = Request({"type": "http", "method": "GET", "path": "/", "headers": []})
    with pytest.raises(HTTPException) as error:
        require_user(request, FakeDB())
    assert error.value.status_code == 401


def test_auth_guard_rejects_expired_session_and_removes_it():
    request = Request({"type": "http", "method": "GET", "path": "/", "headers": [(b"cookie", b"callpilot_session=expired-token")]})
    session = SimpleNamespace(token_hash="", expires_at=datetime.now(timezone.utc) - timedelta(seconds=1))
    db = FakeDB(session=session)
    with pytest.raises(HTTPException) as error:
        require_user(request, db)
    assert error.value.status_code == 401
    assert db.deleted == [session]
    assert db.commits == 1


def test_auth_guard_accepts_valid_active_user_session():
    raw = "fictional-session-token"
    request = Request({"type": "http", "method": "GET", "path": "/", "headers": [(b"cookie", f"callpilot_session={raw}".encode())]})
    user = SimpleNamespace(is_active=True)
    session = SimpleNamespace(token_hash=hashlib.sha256(raw.encode()).hexdigest(), expires_at=datetime.now(timezone.utc) + timedelta(hours=1), user_id="u1")
    assert require_user(request, FakeDB(session=session, user=user)) is user


def test_auth_guard_removes_inactive_user_session():
    raw = "fictional-session-token"
    request = Request({"type": "http", "method": "GET", "path": "/", "headers": [(b"cookie", f"callpilot_session={raw}".encode())]})
    user = SimpleNamespace(is_active=False)
    session = SimpleNamespace(token_hash=hashlib.sha256(raw.encode()).hexdigest(), expires_at=datetime.now(timezone.utc) + timedelta(hours=1), user_id="u1")
    db = FakeDB(session=session, user=user)
    with pytest.raises(HTTPException) as error:
        require_user(request, db)
    assert error.value.status_code == 401
    assert db.deleted == [session]


def test_user_response_includes_existing_role_without_exposing_password_hash():
    user = SimpleNamespace(id="u1", username="admin", email="admin@example.test", first_name="Alex", last_name="Morgan", role="Company Administrator", company_id="co1", is_active=True, force_password_change=False, last_login_at=None, password_hash="must-not-be-returned")
    result = _user_response(user)
    assert result["role"] == "Company Administrator"
    assert "password_hash" not in result


def test_setup_schema_trims_names_and_rejects_short_passwords():
    data = AdminSetupIn(setupToken="t" * 24, companyName=" Example Co ", firstName=" Alex ", lastName=" Morgan ", username=" admin.user ", email="admin@example.com", password="secure passphrase 123")
    assert (data.companyName, data.firstName, data.username) == ("Example Co", "Alex", "admin.user")
    with pytest.raises(ValueError):
        AdminSetupIn(setupToken="t" * 24, companyName="Example Co", firstName="Alex", lastName="Morgan", username="admin", email="admin@example.com", password="short")


def test_business_schema_rejects_invalid_email_and_zero_duration():
    values = dict(name="Business", email="business@example.com", phone="5550100", address="Address", timeZone="America/Denver", open="09:00", close="17:00", duration=30)
    assert BusinessIn(**values).duration == 30
    with pytest.raises(ValueError):
        BusinessIn(**{**values, "email": "not-an-email"})
    with pytest.raises(ValueError):
        BusinessIn(**{**values, "duration": 0})
