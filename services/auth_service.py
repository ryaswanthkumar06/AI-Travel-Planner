import hashlib
import hmac
import os
import re
import secrets
import time
from database.db_manager import (
    consume_otp_record,
    count_recent_otp_requests,
    create_otp_record,
    create_user,
    get_latest_active_otp,
    get_latest_otp_timestamp,
    get_or_create_otp_secret,
    get_user_by_email,
    increment_otp_attempts,
    invalidate_active_otps,
    mark_user_verified,
    update_user_password,
    upsert_pending_user,
)
from services.email_service import is_smtp_configured, send_otp_email

OTP_EXPIRY_SECONDS = 300       # 5 minutes
OTP_MAX_ATTEMPTS = 5           # Max 5 attempts per OTP
OTP_RESEND_COOLDOWN = 60       # 60 seconds resend cooldown
RATE_LIMIT_WINDOW = 900        # 15 minutes
RATE_LIMIT_PER_EMAIL = 5       # Max 5 OTPs per email/purpose per 15 min
RATE_LIMIT_PER_CLIENT = 10     # Max 10 OTPs per client context per 15 min
VALID_OTP_PURPOSES = {"login", "password_reset", "register"}

# In-memory rate-limit tracker for client contexts (prevents enumeration spam for unknown emails)
_CLIENT_REQUEST_TIMESTAMPS: dict[str, list[float]] = {}


def hash_password(password: str) -> str:
    """Generates a secure PBKDF2 hash of the password with a unique salt."""
    salt = os.urandom(16)
    pwd_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        100000,
    )
    return f"{salt.hex()}:{pwd_hash.hex()}"


def verify_password(stored_password_hash: str, provided_password: str) -> bool:
    """Verifies a password against its stored PBKDF2 hash and salt."""
    try:
        salt_hex, hash_hex = stored_password_hash.split(":")
        salt = bytes.fromhex(salt_hex)
        pwd_hash = hashlib.pbkdf2_hmac(
            "sha256",
            provided_password.encode("utf-8"),
            salt,
            100000,
        )
        return hmac.compare_digest(pwd_hash.hex(), hash_hex)
    except Exception:
        return False


def validate_email_format(email: str) -> bool:
    """Validates basic email address syntax."""
    clean = (email or "").strip()
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", clean))


def validate_password_strength(password: str) -> tuple[bool, str]:
    """
    Validates password strength (minimum 8 chars, at least 1 letter and 1 digit).
    Returns (is_valid, feedback_message).
    """
    pwd = password or ""
    if len(pwd) < 8:
        return False, "Password must be at least 8 characters long."
    if not re.search(r"[A-Za-z]", pwd):
        return False, "Password must contain at least one letter."
    if not re.search(r"\d", pwd):
        return False, "Password must contain at least one number."
    return True, "Strong password."


def _sanitize_user(user: dict) -> dict:
    user_dict = dict(user)
    user_dict.pop("password_hash", None)
    return user_dict


def register_user(name: str, email: str, password: str) -> int:
    """
    Registers a verified user directly (retained for internal/legacy compatibility).
    New UI registrations use start_registration_with_otp + complete_registration_with_otp.
    """
    name = name.strip()
    email = email.lower().strip()
    password = password.strip()

    if not name:
        raise ValueError("Name cannot be empty.")
    if not validate_email_format(email):
        raise ValueError("Invalid email address.")
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")

    password_hash = hash_password(password)
    return create_user(name, email, password_hash, is_verified=1)


def authenticate_user(email: str, password: str) -> dict | None:
    """
    Authenticates a verified user using email and password.
    Returns the sanitized user record (dict) on success, or None on failure/unverified.
    """
    email = (email or "").lower().strip()
    user = get_user_by_email(email)
    if not user:
        return None
    if int(user.get("is_verified", 1) or 0) != 1:
        return None

    if verify_password(user["password_hash"], password):
        return _sanitize_user(user)

    return None


def generate_otp_code() -> str:
    """Generates a cryptographically secure 6-digit numeric OTP."""
    return "".join(str(secrets.randbelow(10)) for _ in range(6))


def hash_otp(email: str, purpose: str, otp_code: str) -> str:
    """Computes a keyed HMAC-SHA256 hash of (email, purpose, otp_code)."""
    secret = get_or_create_otp_secret()
    payload = f"{email.lower().strip()}|{purpose}|{otp_code.strip()}".encode("utf-8")
    return hmac.new(secret, payload, hashlib.sha256).hexdigest()


def _check_and_record_client_rate_limit(client_context: str, now: float) -> bool:
    ctx = str(client_context or "default")
    cutoff = now - RATE_LIMIT_WINDOW
    recent = [ts for ts in _CLIENT_REQUEST_TIMESTAMPS.get(ctx, []) if ts >= cutoff]
    db_recent = count_recent_otp_requests(client_context=ctx, since_ts=cutoff)
    if max(len(recent), db_recent) >= RATE_LIMIT_PER_CLIENT:
        _CLIENT_REQUEST_TIMESTAMPS[ctx] = recent
        return False
    recent.append(now)
    _CLIENT_REQUEST_TIMESTAMPS[ctx] = recent
    return True


def get_resend_cooldown_remaining(email: str, purpose: str) -> int:
    """Returns remaining seconds in the 60s resend cooldown for (email, purpose)."""
    if not email or purpose not in VALID_OTP_PURPOSES:
        return 0
    last_ts = get_latest_otp_timestamp(email.lower().strip(), purpose)
    if not last_ts:
        return 0
    elapsed = time.time() - last_ts
    remaining = int(OTP_RESEND_COOLDOWN - elapsed)
    return max(0, remaining)


def request_otp(email: str, purpose: str, client_context: str = "default") -> dict:
    """
    Issues and emails a 6-digit OTP for `purpose` ('login', 'password_reset', 'register').
    Enforces 60s resend cooldown, 15-min rate limits, single-use invalidation, and
    anti-enumeration generic responses. Never bypasses auth when SMTP is unavailable.
    """
    if purpose not in VALID_OTP_PURPOSES:
        return {"success": False, "message": "Invalid verification purpose."}

    clean_email = (email or "").lower().strip()
    if not validate_email_format(clean_email):
        return {"success": False, "message": "Please enter a valid email address."}

    if not is_smtp_configured():
        return {
            "success": False,
            "message": "Email verification service is currently unavailable. Please configure SMTP or use password login.",
        }

    now = time.time()
    if not _check_and_record_client_rate_limit(client_context, now):
        return {
            "success": False,
            "message": "Too many verification requests. Please wait a few minutes before trying again.",
        }

    cooldown = get_resend_cooldown_remaining(clean_email, purpose)
    if cooldown > 0:
        return {
            "success": False,
            "cooldown": cooldown,
            "message": f"Please wait {cooldown} seconds before requesting a new code.",
        }

    recent_email_count = count_recent_otp_requests(
        email=clean_email, purpose=purpose, since_ts=now - RATE_LIMIT_WINDOW
    )
    if recent_email_count >= RATE_LIMIT_PER_EMAIL:
        return {
            "success": False,
            "message": "Too many verification attempts for this request. Please try again later.",
        }

    user = get_user_by_email(clean_email)
    generic_msg = "If this email is eligible, a 6-digit verification code has been sent (valid for 5 minutes)."

    if purpose in ("login", "password_reset"):
        if not user or int(user.get("is_verified", 1) or 0) != 1:
            return {"success": True, "message": generic_msg, "cooldown": OTP_RESEND_COOLDOWN}
    elif purpose == "register":
        if not user or int(user.get("is_verified", 1) or 0) == 1:
            return {"success": False, "message": "Unable to initiate verification for this email address."}

    # Invalidate any prior active OTPs for this (email, purpose)
    invalidate_active_otps(clean_email, purpose)

    otp_code = generate_otp_code()
    otp_hash = hash_otp(clean_email, purpose, otp_code)
    expires_at = now + OTP_EXPIRY_SECONDS
    otp_id = create_otp_record(
        user_id=user["id"],
        email=clean_email,
        purpose=purpose,
        otp_hash=otp_hash,
        expires_at=expires_at,
        created_at=now,
        max_attempts=OTP_MAX_ATTEMPTS,
        client_context=client_context,
    )

    sent, send_err = send_otp_email(clean_email, otp_code, purpose, expires_minutes=5)
    if not sent:
        consume_otp_record(otp_id)
        return {
            "success": False,
            "message": send_err or "Unable to send verification email right now. Please try again later.",
        }

    return {
        "success": True,
        "message": generic_msg if purpose != "register" else "A 6-digit verification code has been sent to your email (valid for 5 minutes).",
        "cooldown": OTP_RESEND_COOLDOWN,
    }


def verify_otp(email: str, otp_code: str, purpose: str) -> dict:
    """
    Verifies a 6-digit OTP for a specific purpose.
    Enforces expiration (5 min), max 5 attempts, purpose binding, and single-use consumption.
    """
    if purpose not in VALID_OTP_PURPOSES:
        return {"success": False, "message": "Invalid verification purpose."}

    clean_email = (email or "").lower().strip()
    clean_otp = (otp_code or "").strip()
    if not validate_email_format(clean_email):
        return {"success": False, "message": "Please enter a valid email address."}
    if not (len(clean_otp) == 6 and clean_otp.isdigit()):
        return {"success": False, "message": "Please enter a valid 6-digit numeric code."}

    record = get_latest_active_otp(clean_email, purpose)
    if not record:
        return {"success": False, "message": "Invalid or expired verification code."}

    now = time.time()
    if now > float(record["expires_at"]):
        consume_otp_record(record["id"])
        return {"success": False, "message": "Verification code has expired. Please request a new code."}

    if int(record["attempts"]) >= int(record["max_attempts"]):
        consume_otp_record(record["id"])
        return {"success": False, "message": "Maximum verification attempts exceeded. Please request a new code."}

    expected_hash = hash_otp(clean_email, purpose, clean_otp)
    if not hmac.compare_digest(record["otp_hash"], expected_hash):
        attempts = increment_otp_attempts(record["id"])
        remaining = max(0, int(record["max_attempts"]) - attempts)
        if remaining == 0:
            return {"success": False, "message": "Maximum verification attempts exceeded. Please request a new code."}
        return {"success": False, "message": f"Invalid verification code. {remaining} attempt(s) remaining."}

    if not consume_otp_record(record["id"]):
        return {"success": False, "message": "This verification code has already been used."}

    return {
        "success": True,
        "user_id": record["user_id"],
        "email": clean_email,
        "purpose": purpose,
    }


def authenticate_with_otp(email: str, otp_code: str) -> dict:
    """Verifies a login OTP and returns the sanitized user record for session authentication."""
    res = verify_otp(email, otp_code, "login")
    if not res.get("success"):
        return res

    user = get_user_by_email(res["email"])
    if not user or int(user.get("is_verified", 1) or 0) != 1:
        return {"success": False, "message": "Invalid or expired verification code."}

    return {"success": True, "user": _sanitize_user(user)}


def start_registration_with_otp(name: str, email: str, password: str, client_context: str = "default") -> dict:
    """
    Creates/updates a pending unverified user account and sends an email verification OTP.
    Account remains inactive (is_verified=0) until complete_registration_with_otp succeeds.
    """
    clean_name = (name or "").strip()
    clean_email = (email or "").lower().strip()
    clean_pwd = (password or "").strip()

    if not clean_name:
        return {"success": False, "message": "Full name cannot be empty."}
    if not validate_email_format(clean_email):
        return {"success": False, "message": "Please enter a valid email address."}
    strong, msg = validate_password_strength(clean_pwd)
    if not strong:
        return {"success": False, "message": msg}
    if not is_smtp_configured():
        return {
            "success": False,
            "message": "Email verification service is currently unavailable. Registration cannot be completed without email verification.",
        }

    try:
        upsert_pending_user(clean_name, clean_email, hash_password(clean_pwd))
    except ValueError as ve:
        return {"success": False, "message": str(ve)}

    otp_res = request_otp(clean_email, "register", client_context=client_context)
    if not otp_res.get("success"):
        return otp_res

    return {
        "success": True,
        "message": otp_res["message"],
        "cooldown": otp_res.get("cooldown", OTP_RESEND_COOLDOWN),
    }


def complete_registration_with_otp(email: str, otp_code: str) -> dict:
    """Verifies registration OTP, activates the account, and returns the authenticated user."""
    res = verify_otp(email, otp_code, "register")
    if not res.get("success"):
        return res

    mark_user_verified(res["user_id"])
    user = get_user_by_email(res["email"])
    if not user:
        return {"success": False, "message": "Account activation failed. Please try again."}
    return {"success": True, "user": _sanitize_user(user)}


def verify_password_reset_otp(email: str, otp_code: str) -> dict:
    """
    Verifies a password-reset OTP and issues a single-use, 5-minute reset token
    stored as a keyed hash in otp_verifications (purpose='password_reset_token').
    """
    res = verify_otp(email, otp_code, "password_reset")
    if not res.get("success"):
        return res

    clean_email = res["email"]
    invalidate_active_otps(clean_email, "password_reset_token")
    reset_token = secrets.token_urlsafe(32)
    now = time.time()
    token_hash = hash_otp(clean_email, "password_reset_token", reset_token)
    create_otp_record(
        user_id=res["user_id"],
        email=clean_email,
        purpose="password_reset_token",
        otp_hash=token_hash,
        expires_at=now + OTP_EXPIRY_SECONDS,
        created_at=now,
        max_attempts=1,
        client_context="reset_token",
    )
    return {"success": True, "reset_token": reset_token, "email": clean_email}


def reset_password_with_token(email: str, reset_token: str, new_password: str, confirm_password: str) -> dict:
    """
    Resets a user's password after verifying the single-use reset token.
    Validates password strength, hashes with PBKDF2, invalidates all outstanding
    tokens/OTPs, and increments session_version to invalidate existing sessions.
    """
    clean_email = (email or "").lower().strip()
    if new_password != confirm_password:
        return {"success": False, "message": "Passwords do not match."}
    strong, msg = validate_password_strength(new_password)
    if not strong:
        return {"success": False, "message": msg}

    record = get_latest_active_otp(clean_email, "password_reset_token")
    if not record or time.time() > float(record["expires_at"]):
        if record:
            consume_otp_record(record["id"])
        return {"success": False, "message": "Password reset session expired. Please verify a new OTP."}

    expected = hash_otp(clean_email, "password_reset_token", reset_token or "")
    if not hmac.compare_digest(record["otp_hash"], expected) or not consume_otp_record(record["id"]):
        return {"success": False, "message": "Invalid or already used password reset session."}

    user = get_user_by_email(clean_email)
    if not user:
        return {"success": False, "message": "Unable to reset password."}

    update_user_password(user["id"], hash_password(new_password.strip()))
    invalidate_active_otps(clean_email, "password_reset")
    invalidate_active_otps(clean_email, "password_reset_token")
    invalidate_active_otps(clean_email, "login")
    return {"success": True, "message": "Password reset successful. Please sign in with your new password."}
