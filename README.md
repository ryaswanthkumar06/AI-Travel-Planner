# 🌍 SmartTravel AI — AI-Powered Travel Planner for India

**SmartTravel AI** is an intelligent, data-driven travel recommendation and itinerary planning system for India. Built on top of verified datasets (30 destinations, 300 attractions, 150 hotels, 150 restaurants, and 90 monitored highway safety corridors), it combines real-time weather forecasts, Google Maps coordinate navigation, Groq LLM itinerary personalization, budget auto-optimization, and route safety audits to create complete day-wise travel itineraries.

---

## 🌟 Key Features

1. **30 Verified Indian Destinations**:
   - Goa, Hyderabad, Munnar, Varanasi, Delhi, Mumbai, Bengaluru, Jaipur, Udaipur, Agra, Mysuru, Ooty, Manali, Shimla, Rishikesh, Kochi, Alleppey, Chennai, Madurai, Pondicherry, Darjeeling, Gangtok, Amritsar, Kolkata, Wayanad, Jodhpur, Kodaikanal, Coorg, Ahmedabad, Srinagar.

2. **Google Places & Google Maps Integration**:
   - `📍 Open in Google Maps` and `🚗 Get Directions` links beside every landmark, hotel, restaurant, and itinerary activity.
   - Point-to-Point routing and multi-stop day route URLs.

3. **9-Step Planning Wizard**:
   - Stepper workflow collecting Destination, Dates, Travelers, Budget, Travel Style, Interests, Food Preferences, Lodging Tier, and Transport Mode.
   - 7 Result Tabs: *Day-Wise Timeline, Interactive Route Map, Budget Calculation & Auto-Optimizer, Weather Forecast, Safety Advisor, Recommended Hotels, and Recommended Dining.*

4. **Real-Time Weather & Forecasts**:
   - Integrates OpenWeather API and Open-Meteo REST API for live temperatures, humidity, wind speeds, and multi-day trip forecasts.

5. **Travel Safety Dashboard**:
   - Monitored highway blackspots, pedestrian hazard junctions, and route proximity warnings based on MoRTH audit data.

6. **Dual-Mode AI Travel Assistant**:
   - Interactive chatbot answering questions on 30+ destinations, packing advice, weather, stays, dining, and active itineraries.

7. **PDF Report Exports**:
   - Generates formatted PDF trip itineraries for offline download.

---

## 🛠️ Project Architecture

```
AI-Travel-Anti/
├── app.py                          # Main entry point & st.navigation router
├── pytest.ini                      # Pytest configuration (testpaths = tests)
├── requirements.txt                # Python dependencies
├── IMAGE_CREDITS.md                # Wikimedia Commons attributions & licenses
├── assets/
│   ├── style.css                   # Sunset Glassmorphism design system
│   └── images/destinations/        # Local verified Wikimedia Commons photos
├── data/
│   ├── db_seeder.py                # 30-city CSV dataset generator
│   ├── cities.csv                  # 30 destinations
│   ├── attractions.csv             # 300 verified landmarks
│   ├── hotels.csv                  # 150 hotel selections
│   ├── restaurants.csv             # 150 dining options
│   └── accident_zones.csv          # 90 highway safety blackspots
├── database/
│   └── db_manager.py               # SQLite CRUD operations (users, prefs, trips)
├── pages/
│   ├── home.py                     # Hero section & destination highlights
│   ├── dashboard.py                # User travel stats & saved trips
│   ├── explore.py                  # Search, filters & destination detail tabs
│   ├── plan_trip.py                # 9-step wizard & 7 result tabs + PDF export
│   ├── my_trips.py                 # Saved itineraries & PDF downloads
│   ├── safety.py                   # Travel Safety Dashboard & blackspots
│   ├── assistant.py                # AI Travel Assistant console
│   ├── profile.py                  # Travel preferences form
│   ├── login.py                    # Split-layout Sign In / Create Account
│   └── logout.py                   # Session clear
├── services/
│   ├── auth_service.py             # PBKDF2-HMAC password hashing & auth
│   ├── budget_service.py           # Budget calculation & validation engine
│   ├── data_service.py             # Cached CSV data loader & city aliases
│   ├── destination_image_service.py# Unified image resolver facade
│   ├── google_places_service.py    # Google Places API (New & Legacy) adapter
│   ├── image_service.py            # Curated local & Unsplash image library
│   ├── itinerary_service.py        # Unified itinerary generator & normalizer
│   ├── llm_service.py              # Groq LLM itinerary planner & assistant
│   ├── maps_service.py             # Google Maps pin, directions & route URLs
│   ├── pdf_service.py              # ReportLab PDF itinerary report generator
│   ├── photo_service.py            # Multi-level photo & rating resolver
│   ├── recommendation_service.py   # Interest/budget scoring engine
│   ├── routing_service.py          # Haversine distance & day clustering
│   ├── safety_service.py           # Route safety proximity auditor
│   └── weather_service.py          # OpenWeather & Open-Meteo forecast engine
└── tests/
    ├── test_core_flows.py          # End-to-end data, PDF, Maps & DB tests
    ├── test_llm_service.py         # Groq LLM unit & integration tests
    └── test_places_and_ratings.py  # Photo resolution & rating fallback tests
```

---

## 🚀 Setup & Installation Instructions

### 1. Prerequisites
- Python 3.10+
- Git

### 2. Fresh Installation

#### Linux / macOS
```bash
# Clone the repository
git clone <your-github-repo-url>
cd AI-Travel-Anti

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install required dependencies
pip install -r requirements.txt
```

#### Windows PowerShell
```powershell
# Clone the repository
git clone <your-github-repo-url>
cd AI-Travel-Anti

# Create and activate virtual environment
python -m venv .venv
.venv\Scripts\Activate.ps1

# Install required dependencies
pip install -r requirements.txt
```

### 3. Environment Variables (`.env`)
Copy `.env.example` to `.env` and fill in your API keys:
```env
GOOGLE_MAPS_API_KEY="your_google_maps_api_key_here"
OPENWEATHER_API_KEY="your_openweather_api_key_here"
GROQ_MODEL="openai/gpt-oss-20b"
GROQ_API_KEY="your_groq_api_key_here"

# Gmail SMTP Configuration (Email OTP Login, Registration Verification & Password Reset)
SMTP_HOST="smtp.gmail.com"
SMTP_PORT="587"
SMTP_EMAIL="your_email@gmail.com"
SMTP_APP_PASSWORD="your_gmail_app_password_here"
```
*Note: For Gmail SMTP, enable 2-Step Verification on your Google Account and generate a 16-character App Password for `SMTP_APP_PASSWORD`. If AI/weather keys are omitted, the application falls back to verified local datasets and Open-Meteo; Email OTP login, registration verification, and password reset require valid SMTP credentials and never bypass authentication when SMTP is unconfigured.*

### 4. Seed Datasets (Optional — CSVs are pre-generated)
```powershell
python data/db_seeder.py
```

### 5. Run Automated Tests
```powershell
pytest -v
```

### 6. Run Application
```bash
streamlit run app.py
```

---

## ☁️ Deploying on Streamlit Community Cloud

SmartTravel AI is configured for one-click deployment on **Streamlit Community Cloud** with `app.py` as the entry point.

1. Push the repository to GitHub (ensure `.env`, `.streamlit/secrets.toml`, and `*.db` remain excluded by `.gitignore`).
2. Create a new app on [share.streamlit.io](https://share.streamlit.io) pointing to `app.py`.
3. Add your API keys and SMTP credentials under **Advanced settings → Secrets** (see [DEPLOYMENT.md](DEPLOYMENT.md) for the exact TOML template).

> **SQLite Persistence Note:** Streamlit Community Cloud uses an ephemeral filesystem. The SQLite database (`data/travel_planner.db`) is automatically initialized on startup, but user registrations and saved trips will reset whenever the cloud container sleeps, restarts, or redeploys. For production persistence, connect an external database.

---

## 🔑 Getting Started
Use the **Create Account** tab on the login screen to register a new user, or sign in with your registered email and password / Email OTP.
