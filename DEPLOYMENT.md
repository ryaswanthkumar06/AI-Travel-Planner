# Deploying SmartTravel AI to Streamlit Community Cloud

This guide covers deploying **SmartTravel AI** on **Streamlit Community Cloud** (Linux container environment) using `app.py` as the entry point.

---

## 1. Pre-Deployment Checklist

- **Entry point:** `app.py`
- **Dependencies:** `requirements.txt` (`streamlit`, `pandas`, `numpy`, `plotly`, `requests`, `python-dotenv`, `reportlab`, `pytest`)
- **Static & local assets committed:**
  - `assets/style.css`
  - `assets/images/destinations/*.jpg` and `assets/images/attractions/*.jpg`
  - `data/*.csv` (`cities.csv`, `attractions.csv`, `hotels.csv`, `restaurants.csv`, `accident_zones.csv`)
- **Excluded from Git (`.gitignore`):** `.env`, `.streamlit/secrets.toml`, `secrets.toml`, `*.db`, `*.sqlite`, `.venv/`, `__pycache__/`, `.pytest_cache/`

---

## 2. Step-by-Step Deployment on Streamlit Community Cloud

1. Push your repository to GitHub (verify `.env`, `.streamlit/secrets.toml`, and `data/travel_planner.db` are **not** committed).
2. Sign in to [share.streamlit.io](https://share.streamlit.io) and click **New app**.
3. Select your GitHub repository, branch, and set:
   - **Main file path:** `app.py`
   - **Python version:** `3.11` or `3.12` (recommended)
4. Click **Advanced settings...** → **Secrets** and paste the TOML configuration below with your own values.
5. Click **Deploy**.

---

## 3. Streamlit Cloud Secrets Configuration (`Secrets` / `.streamlit/secrets.toml`)

SmartTravel AI automatically reads both local `.env` variables and Streamlit Cloud `st.secrets`. Paste the following into the Streamlit Cloud **Secrets** box (replace placeholders with your actual keys):

```toml
# AI Itinerary Enrichment & Travel Assistant (Groq)
GROQ_API_KEY = "your_groq_api_key_here"
GROQ_MODEL = "openai/gpt-oss-20b"

# Google Maps / Places API (Optional - falls back to curated local registry & Google Maps search URLs)
GOOGLE_MAPS_API_KEY = "your_google_maps_api_key_here"

# OpenWeather API (Optional - falls back to Open-Meteo live forecasts)
OPENWEATHER_API_KEY = "your_openweather_api_key_here"

# Gmail SMTP for Email OTP Login, Registration Verification & Password Reset
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = "587"
SMTP_EMAIL = "your_email@gmail.com"
SMTP_APP_PASSWORD = "your_gmail_app_password_here"

# Recommended on Cloud: Fixed HMAC signing key for OTP verification
# Generate one locally with: python -c "import secrets; print(secrets.token_hex(32))"
OTP_HMAC_SECRET = "your_random_64_char_hex_secret_here"
```

### Environment Variable Reference

| Variable | Required | Purpose | Fallback When Unset |
|---|---|---|---|
| `GROQ_API_KEY` | Recommended | AI Assistant & LLM itinerary polishing | Deterministic local itinerary & assistant fallback |
| `GROQ_MODEL` | Optional | Groq model identifier (default: `openai/gpt-oss-20b`) | `openai/gpt-oss-20b` |
| `GOOGLE_MAPS_API_KEY` | Optional | Live Google Places photos & ratings | Curated local images & verified dataset ratings |
| `OPENWEATHER_API_KEY` | Optional | OpenWeather current & 5-day forecast | Live Open-Meteo REST API |
| `SMTP_HOST` | For Email OTP | SMTP server hostname (default: `smtp.gmail.com`) | `smtp.gmail.com` |
| `SMTP_PORT` | For Email OTP | SMTP port (`587` STARTTLS or `465` SSL) | `587` |
| `SMTP_EMAIL` | For Email OTP | Sender Gmail address | OTP login/reset/registration disabled |
| `SMTP_APP_PASSWORD` | For Email OTP | 16-character Gmail App Password | OTP login/reset/registration disabled |
| `OTP_HMAC_SECRET` | Recommended | Keyed HMAC secret for OTP hashing | Auto-generated in SQLite `app_meta` |

---

## 4. Database & Dataset Initialization

- **SQLite Schema:** On startup, `app.py` calls `init_db()`, automatically creating `data/travel_planner.db` and all required tables (`users`, `app_meta`, `otp_verifications`, `user_preferences`, `trips`) if they do not exist.
- **CSV Datasets:** `app.py` calls `ensure_datasets_seeded()` idempotently. If all 5 CSV files in `data/` already exist, they are left untouched; if any CSV is missing or empty, `data/db_seeder.py` regenerates it automatically.

---

## 5. Important: SQLite Persistence Limitations on Streamlit Community Cloud

> **Warning:** Streamlit Community Cloud runs apps in **ephemeral containers**. Local files written at runtime—including `data/travel_planner.db`—persist only while the current container instance is active. When the app **sleeps due to inactivity, restarts, reboots, or redeploys**, the local SQLite database resets to a fresh empty state.

Implications for deployed usage:
- **User accounts, saved trips, and preferences** created on Streamlit Community Cloud are temporary across container restarts.
- Always set `OTP_HMAC_SECRET` in Streamlit Cloud **Secrets** so OTP verification does not rely on an auto-generated key stored only in ephemeral SQLite.
- For permanent multi-user persistence beyond a capstone/demo deployment, migrate `database/db_manager.py` to an external managed database (such as PostgreSQL, Supabase, or Turso/libSQL).

---

## 6. Gmail SMTP Notes for Cloud Deployment

- Enable **2-Step Verification** on the sender Google Account and create a **Gmail App Password** (do not use your regular account password).
- Port `587` (STARTTLS) and port `465` (SSL) are both supported by `services/email_service.py`.
- If SMTP credentials are omitted or invalid, password login remains functional, while Email OTP login, registration verification, and password reset return safe error messages without bypassing verification.

---

## 7. Image Assets & Licensing

- Local destination and attraction photos are stored in `assets/images/destinations/` and `assets/images/attractions/` using portable relative paths (Linux-compatible).
- Attributions and open-license details (Wikimedia Commons `CC BY-SA 4.0` / `CC BY 4.0`) are documented in [IMAGE_CREDITS.md](IMAGE_CREDITS.md).
