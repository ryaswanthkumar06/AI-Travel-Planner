"""
Comprehensive tests for Email OTP Authentication, Forgot Password,
Registration Email Verification, Email Service, and SQLite Migration.
All email deliveries are mocked using unittest.mock.
"""

import sqlite3
import time
import pytest
from unittest.mock import patch, MagicMock

from database import db_manager
from services import auth_service, email_service


@pytest.fixture
def isolated_db(tmp_path):
    """Creates an isolated temporary SQLite database for each test."""
    temp_db = str(tmp_path / "test_otp_auth.db")
    auth_service._CLIENT_REQUEST_TIMESTAMPS.clear()
    with patch.object(db_manager, "DB_DIR", str(tmp_path)), \
         patch.object(db_manager, "DB_PATH", temp_db):
        db_manager.init_db()
        yield temp_db
    auth_service._CLIENT_REQUEST_TIMESTAMPS.clear()


def _create_verified_user(name="Alice Traveler", email="alice@example.com", password="Password123"):
    uid = db_manager.create_user(name, email, auth_service.hash_password(password), is_verified=1)
    return uid


def test_existing_password_login(isolated_db):
    _create_verified_user()
    user = auth_service.authenticate_user("alice@example.com", "Password123")
    assert user is not None
    assert user["email"] == "alice@example.com"
    assert "password_hash" not in user
    assert auth_service.authenticate_user("alice@example.com", "WrongPass1") is None


def test_successful_otp_login(isolated_db):
    _create_verified_user()
    captured = {}

    def fake_send(recipient, otp_code, purpose, expires_minutes=5):
        captured["otp"] = otp_code
        captured["purpose"] = purpose
        return True, "Sent"

    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", side_effect=fake_send):
        res = auth_service.request_otp("alice@example.com", "login", client_context="ctx1")
        assert res["success"] is True
        assert len(captured["otp"]) == 6
        assert captured["otp"].isdigit()
        assert captured["purpose"] == "login"

    # Stored OTP must be hashed, never plaintext
    rec = db_manager.get_latest_active_otp("alice@example.com", "login")
    assert rec is not None
    assert rec["otp_hash"] != captured["otp"]

    auth_res = auth_service.authenticate_with_otp("alice@example.com", captured["otp"])
    assert auth_res["success"] is True
    assert auth_res["user"]["email"] == "alice@example.com"


def test_incorrect_otp_and_max_attempts(isolated_db):
    _create_verified_user()
    captured = {}
    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", side_effect=lambda r, c, p, **kw: (captured.update({"otp": c}) or (True, "OK"))):
        auth_service.request_otp("alice@example.com", "login", client_context="ctx2")

    wrong_code = "000000" if captured["otp"] != "000000" else "999999"
    for i in range(4):
        res = auth_service.verify_otp("alice@example.com", wrong_code, "login")
        assert res["success"] is False
        assert "remaining" in res["message"].lower()

    # 5th failed attempt locks out the OTP
    res5 = auth_service.verify_otp("alice@example.com", wrong_code, "login")
    assert res5["success"] is False
    assert "maximum" in res5["message"].lower()

    # Even the real code is now rejected
    res_real = auth_service.verify_otp("alice@example.com", captured["otp"], "login")
    assert res_real["success"] is False


def test_expired_otp(isolated_db):
    _create_verified_user()
    captured = {}
    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", side_effect=lambda r, c, p, **kw: (captured.update({"otp": c}) or (True, "OK"))):
        auth_service.request_otp("alice@example.com", "login", client_context="ctx3")

    # Simulate 6 minutes passing (> 300s expiry)
    future = time.time() + 360
    with patch("services.auth_service.time.time", return_value=future):
        res = auth_service.verify_otp("alice@example.com", captured["otp"], "login")
        assert res["success"] is False
        assert "expired" in res["message"].lower()


def test_resend_otp_cooldown_and_invalidation(isolated_db):
    _create_verified_user()
    codes = []
    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", side_effect=lambda r, c, p, **kw: (codes.append(c) or (True, "OK"))):
        r1 = auth_service.request_otp("alice@example.com", "login", client_context="ctx4")
        assert r1["success"] is True

        # Immediate resend blocked by 60s cooldown
        r_blocked = auth_service.request_otp("alice@example.com", "login", client_context="ctx4")
        assert r_blocked["success"] is False
        assert r_blocked.get("cooldown", 0) > 0

    # After 61s, resend succeeds and invalidates first OTP
    t_later = time.time() + 61
    with patch("services.auth_service.time.time", return_value=t_later), \
         patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", side_effect=lambda r, c, p, **kw: (codes.append(c) or (True, "OK"))):
        r2 = auth_service.request_otp("alice@example.com", "login", client_context="ctx4")
        assert r2["success"] is True

    assert len(codes) == 2
    assert auth_service.verify_otp("alice@example.com", codes[0], "login")["success"] is False
    assert auth_service.verify_otp("alice@example.com", codes[1], "login")["success"] is True


def test_otp_replay_and_cross_purpose_prevention(isolated_db):
    _create_verified_user()
    captured = {}
    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", side_effect=lambda r, c, p, **kw: (captured.update({"otp": c}) or (True, "OK"))):
        auth_service.request_otp("alice@example.com", "login", client_context="ctx5")

    # Cannot use a 'login' OTP for 'password_reset' or 'register'
    assert auth_service.verify_otp("alice@example.com", captured["otp"], "password_reset")["success"] is False
    assert auth_service.verify_otp("alice@example.com", captured["otp"], "register")["success"] is False

    # Single-use: first succeeds, second replay fails
    assert auth_service.verify_otp("alice@example.com", captured["otp"], "login")["success"] is True
    assert auth_service.verify_otp("alice@example.com", captured["otp"], "login")["success"] is False


def test_password_reset_and_session_invalidation(isolated_db):
    uid = _create_verified_user(password="OldPass123")
    old_sv = db_manager.get_user_session_version(uid)
    captured = {}

    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", side_effect=lambda r, c, p, **kw: (captured.update({"otp": c}) or (True, "OK"))):
        req = auth_service.request_otp("alice@example.com", "password_reset", client_context="ctx6")
        assert req["success"] is True

    vres = auth_service.verify_password_reset_otp("alice@example.com", captured["otp"])
    assert vres["success"] is True
    token = vres["reset_token"]

    # Weak password rejected
    weak = auth_service.reset_password_with_token("alice@example.com", token, "short", "short")
    assert weak["success"] is False

    # Valid reset succeeds and increments session_version
    ok = auth_service.reset_password_with_token("alice@example.com", token, "NewStrong99", "NewStrong99")
    assert ok["success"] is True
    assert db_manager.get_user_session_version(uid) == old_sv + 1

    # Old password fails, new password works
    assert auth_service.authenticate_user("alice@example.com", "OldPass123") is None
    assert auth_service.authenticate_user("alice@example.com", "NewStrong99") is not None

    # Reset token cannot be replayed
    replay = auth_service.reset_password_with_token("alice@example.com", token, "AnotherPass1", "AnotherPass1")
    assert replay["success"] is False


def test_invalid_and_unregistered_email_handling(isolated_db):
    mock_send = MagicMock(return_value=(True, "OK"))
    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", mock_send):
        bad = auth_service.request_otp("not-an-email", "login", client_context="ctx7")
        assert bad["success"] is False
        mock_send.assert_not_called()

        # Unregistered email returns generic anti-enumeration message without sending email
        unknown = auth_service.request_otp("nobody@example.com", "login", client_context="ctx7")
        assert unknown["success"] is True
        mock_send.assert_not_called()


def test_email_service_failure_never_bypasses_auth(isolated_db):
    _create_verified_user()
    with patch("services.auth_service.is_smtp_configured", return_value=False):
        r1 = auth_service.request_otp("alice@example.com", "login", client_context="ctx8")
        assert r1["success"] is False

        reg = auth_service.start_registration_with_otp("Bob", "bob@example.com", "StrongPass1", client_context="ctx8")
        assert reg["success"] is False

    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", return_value=(False, "SMTP error")):
        r2 = auth_service.request_otp("alice@example.com", "login", client_context="ctx8")
        assert r2["success"] is False


def test_registration_email_verification_flow(isolated_db):
    captured = {}
    with patch("services.auth_service.is_smtp_configured", return_value=True), \
         patch("services.auth_service.send_otp_email", side_effect=lambda r, c, p, **kw: (captured.update({"otp": c}) or (True, "OK"))):
        start = auth_service.start_registration_with_otp("Bob New", "bob@example.com", "BobPass123", client_context="ctx9")
        assert start["success"] is True

    # Account exists as unverified and CANNOT log in yet
    assert auth_service.authenticate_user("bob@example.com", "BobPass123") is None

    done = auth_service.complete_registration_with_otp("bob@example.com", captured["otp"])
    assert done["success"] is True
    assert done["user"]["email"] == "bob@example.com"
    assert auth_service.authenticate_user("bob@example.com", "BobPass123") is not None


def test_existing_user_compatibility_and_db_migration(tmp_path):
    """Simulates migrating a legacy DB that lacks is_verified/session_version/otp_verifications."""
    legacy_db = str(tmp_path / "legacy.db")
    conn = sqlite3.connect(legacy_db)
    conn.execute("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        ("Legacy User", "legacy@example.com", auth_service.hash_password("Legacy123")),
    )
    conn.commit()
    conn.close()

    with patch.object(db_manager, "DB_DIR", str(tmp_path)), \
         patch.object(db_manager, "DB_PATH", legacy_db):
        db_manager.init_db()
        user = auth_service.authenticate_user("legacy@example.com", "Legacy123")
        assert user is not None
        assert user["name"] == "Legacy User"
        assert int(user["is_verified"]) == 1


def test_smtp_email_delivery_mocked():
    mock_smtp = MagicMock()
    with patch.dict("os.environ", {
        "SMTP_HOST": "smtp.gmail.com",
        "SMTP_PORT": "587",
        "SMTP_EMAIL": "sender@gmail.com",
        "SMTP_APP_PASSWORD": "abcd efgh ijkl mnop",
    }), patch("services.email_service.smtplib.SMTP", return_value=mock_smtp):
        mock_smtp.__enter__.return_value = mock_smtp
        ok, _ = email_service.send_otp_email("user@example.com", "123456", "login", expires_minutes=5)
        assert ok is True
        mock_smtp.starttls.assert_called_once()
        mock_smtp.login.assert_called_once_with("sender@gmail.com", "abcdefghijklmnop")
        mock_smtp.send_message.assert_called_once()
