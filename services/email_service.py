"""
SmartTravel AI — Branded Email Service (Gmail SMTP over STARTTLS / SSL)
Sends transactional OTP verification emails without ever logging OTPs or credentials.
"""

import os
import smtplib
import socket
import logging
from pathlib import Path
from email.message import EmailMessage
from dotenv import load_dotenv
from utils.config import get_secret

_ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
_LAST_ENV_MTIME: float | None = None


def _refresh_env_if_changed():
    """Reloads .env only if its file mtime changed on disk (safe for unit test env patching)."""
    global _LAST_ENV_MTIME
    if _ENV_PATH.exists():
        mtime = _ENV_PATH.stat().st_mtime
        if _LAST_ENV_MTIME is None or mtime != _LAST_ENV_MTIME:
            load_dotenv(_ENV_PATH, override=(_LAST_ENV_MTIME is not None))
            _LAST_ENV_MTIME = mtime
    elif _LAST_ENV_MTIME is None:
        load_dotenv()
        _LAST_ENV_MTIME = 0.0


_refresh_env_if_changed()

logger = logging.getLogger(__name__)

PURPOSE_LABELS = {
    "login": ("Sign-In Verification Code", "signing in to your SmartTravel AI account"),
    "password_reset": ("Password Reset Verification Code", "resetting your SmartTravel AI password"),
    "register": ("Email Verification Code", "activating your new SmartTravel AI account"),
}


def get_smtp_config() -> dict:
    """Reads SMTP configuration from environment variables or Streamlit secrets, reloading .env if edited."""
    _refresh_env_if_changed()
    host = get_secret("SMTP_HOST", "smtp.gmail.com").strip() or "smtp.gmail.com"
    port_raw = get_secret("SMTP_PORT", "587").strip() or "587"
    try:
        port = int(port_raw)
    except ValueError:
        port = 587
    email = get_secret("SMTP_EMAIL", "").strip()
    app_password = get_secret("SMTP_APP_PASSWORD", "").strip()
    # Gmail App Passwords are often copied with spaces ("xxxx xxxx xxxx xxxx")
    if "gmail" in host.lower() and " " in app_password:
        app_password = app_password.replace(" ", "")
    return {
        "host": host,
        "port": port,
        "email": email,
        "app_password": app_password,
    }


def is_smtp_configured() -> bool:
    """Returns True if non-placeholder SMTP credentials are configured."""
    cfg = get_smtp_config()
    placeholders = {"", "your_email@gmail.com", "your_gmail_app_password_here", "your_app_password_here"}
    return (
        cfg["email"] not in placeholders
        and cfg["app_password"] not in placeholders
        and "@" in cfg["email"]
    )


def build_otp_email(recipient_email: str, otp_code: str, purpose: str, expires_minutes: int = 5) -> EmailMessage:
    """Builds a branded SmartTravel AI OTP email (plain text + HTML)."""
    cfg = get_smtp_config()
    subject_title, action_desc = PURPOSE_LABELS.get(
        purpose, ("Verification Code", "verifying your SmartTravel AI request")
    )

    msg = EmailMessage()
    msg["Subject"] = f"SmartTravel AI — {subject_title}"
    msg["From"] = f"SmartTravel AI <{cfg['email'] or 'no-reply@smarttravel.ai'}>"
    msg["To"] = recipient_email

    plain_body = (
        f"SmartTravel AI Security Verification\n\n"
        f"Your 6-digit verification code for {action_desc} is:\n\n"
        f"    {otp_code}\n\n"
        f"This code expires in {expires_minutes} minutes and can only be used once.\n\n"
        f"Security Notice: Never share this code with anyone. SmartTravel AI will never "
        f"ask for your verification code over phone or chat. If you did not request this, "
        f"you can safely ignore this email.\n"
    )

    html_body = f"""\
<!DOCTYPE html>
<html>
<body style="margin:0;padding:0;background-color:#0F1623;font-family:Arial,Helvetica,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background-color:#0F1623;padding:32px 16px;">
    <tr>
      <td align="center">
        <table width="100%" style="max-width:520px;background-color:#17243D;border:1px solid rgba(255,255,255,0.14);border-radius:16px;overflow:hidden;">
          <tr>
            <td style="background:linear-gradient(135deg,#17243D 0%,#263B61 100%);padding:24px 28px;border-bottom:1px solid rgba(255,122,89,0.35);">
              <h1 style="margin:0;color:#FFFFFF;font-size:20px;font-weight:800;">SmartTravel AI</h1>
              <p style="margin:4px 0 0;color:#FFB07C;font-size:12px;letter-spacing:0.8px;text-transform:uppercase;">{subject_title}</p>
            </td>
          </tr>
          <tr>
            <td style="padding:28px;color:#E2E8F0;font-size:14px;line-height:1.6;">
              <p style="margin:0 0 14px;">Hello,</p>
              <p style="margin:0 0 20px;">Use the verification code below for <strong>{action_desc}</strong>:</p>
              <div style="text-align:center;margin:22px 0;">
                <span style="display:inline-block;background-color:#10182B;border:1px solid #FF7A59;border-radius:12px;padding:14px 28px;font-size:30px;font-weight:900;letter-spacing:8px;color:#FFFFFF;">
                  {otp_code}
                </span>
              </div>
              <p style="margin:0 0 18px;color:#CBD5E1;font-size:13px;">
                This code expires in <strong>{expires_minutes} minutes</strong> and is valid for a single use only.
              </p>
              <div style="background-color:rgba(255,122,89,0.10);border-left:3px solid #FF7A59;padding:12px 14px;border-radius:6px;font-size:12px;color:#CBD5E1;">
                <strong>Security Notice:</strong> Never share this code with anyone. If you did not initiate this request, please ignore this email or secure your account.
              </div>
            </td>
          </tr>
          <tr>
            <td style="padding:16px 28px;background-color:#10182B;color:#64748B;font-size:11px;text-align:center;">
              SmartTravel AI · Automated Security Notification
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>
"""
    msg.set_content(plain_body)
    msg.add_alternative(html_body, subtype="html")
    return msg


def send_otp_email(recipient_email: str, otp_code: str, purpose: str, expires_minutes: int = 5) -> tuple[bool, str]:
    """
    Sends a 6-digit OTP email via Gmail SMTP (STARTTLS on 587 or SSL on 465).
    Returns (success, safe_status_message). Never logs OTPs or credentials.
    """
    if not is_smtp_configured():
        logger.warning("SMTP delivery skipped: SMTP credentials are not configured.")
        return False, "Email verification service is not configured. Set SMTP_EMAIL and SMTP_APP_PASSWORD in .env."

    cfg = get_smtp_config()
    msg = build_otp_email(recipient_email, otp_code, purpose, expires_minutes=expires_minutes)

    try:
        if cfg["port"] == 465:
            with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=10) as server:
                server.login(cfg["email"], cfg["app_password"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=10) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(cfg["email"], cfg["app_password"])
                server.send_message(msg)
        return True, "Verification email sent."
    except smtplib.SMTPAuthenticationError:
        logger.warning("SMTP authentication failed. Check SMTP_EMAIL and SMTP_APP_PASSWORD.")
        return False, "Gmail SMTP authentication failed. Verify SMTP_EMAIL and your 16-character Gmail App Password in .env."
    except smtplib.SMTPServerDisconnected:
        logger.warning("SMTP server disconnected during authentication or delivery.")
        return False, "Gmail SMTP closed the connection during authentication. Verify SMTP_EMAIL and your 16-character Gmail App Password in .env."
    except (socket.gaierror, TimeoutError) as exc:
        logger.warning("SMTP network/DNS failure: %s", type(exc).__name__)
        return False, f"Unable to reach SMTP server ({cfg['host']}:{cfg['port']}). Check your internet connection or firewall."
    except (smtplib.SMTPException, OSError) as exc:
        logger.warning("SMTP delivery failed: %s", type(exc).__name__)
        return False, "Unable to send verification email right now. Please try again later."
