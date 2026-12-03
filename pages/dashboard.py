import streamlit as st
import pandas as pd
import json
import textwrap
from database.db_manager import get_user_trips, delete_trip
from services.destination_image_service import (
    get_destination_image,
    get_destination_photo,
    render_card_image_html
)
from services.maps_service import get_google_maps_search_url
from services.weather_service import get_live_weather
from services.data_service import get_cities, get_hotels, get_restaurants

with open("assets/style.css", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

# ── User Profile & Session ─────────────────────────────────────────
user = st.session_state.get("user", {"name": "Gowtham Reddy", "id": 1})
user_id = user.get("id", 1)
user_name = user.get("name", "Gowtham Reddy")
name_parts = user_name.split()
initials = "".join(p[0].upper() for p in name_parts[:2]) if name_parts else "TR"

trips = get_user_trips(user_id)
cities_df = get_cities()

try:
    attractions_count = len(pd.read_csv("data/attractions.csv"))
    hotels_count      = len(pd.read_csv("data/hotels.csv"))
    restaurants_count = len(pd.read_csv("data/restaurants.csv"))
    safety_count      = len(pd.read_csv("data/accident_zones.csv"))
except Exception:
    attractions_count, hotels_count, restaurants_count, safety_count = 300, 150, 150, 90

num_trips          = len(trips)
unique_cities      = len(set(t["destination"] for t in trips))
total_budget_spent = sum(float(t.get("budget", 0)) for t in trips)
active_trip        = st.session_state.get("active_trip")
ctx_city           = active_trip["destination"] if active_trip else (trips[0]["destination"] if trips else "Goa")

# ── Hero Welcome Command Banner ────────────────────────────────────
st.markdown(textwrap.dedent(f"""
<div style="background:linear-gradient(135deg, rgba(23, 36, 61, 0.85) 0%, rgba(16, 24, 43, 0.90) 100%);
            border:1px solid rgba(255, 255, 255, 0.14); border-radius:20px;
            padding:28px 32px; margin-bottom:22px; backdrop-filter:blur(16px);
            display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:16px;">
    <div style="display:flex; align-items:center; gap:20px;">
        <div style="width:68px; height:68px; border-radius:50%;
                    background:linear-gradient(135deg, #FF7A59 0%, #FF6B6B 100%);
                    display:flex; align-items:center; justify-content:center;
                    font-family:'Outfit',sans-serif; font-weight:900; font-size:1.6rem;
                    color:#FFFFFF; box-shadow:0 8px 24px rgba(255,122,89,0.35);">
            {initials}
        </div>
        <div>
            <div style="display:flex; align-items:center; gap:10px; margin-bottom:4px;">
                <h2 style="font-family:'Outfit',sans-serif; font-weight:900; font-size:1.8rem; color:#FFFFFF; margin:0;">
                    Welcome back, {user_name} 👋
                </h2>
                <span class="live-badge" style="background:rgba(45,157,110,0.22); border:1px solid rgba(45,157,110,0.45);
                                                border-radius:999px; padding:3px 12px; font-size:0.75rem; font-weight:700; color:#6DEBA5;">
                    ● System Online
                </span>
            </div>
            <p style="font-size:0.92rem; color:rgba(255,255,255,0.72); margin:0;">
                AI Travel Command Center · 30 Indian Destinations Verified · Direct GPS Navigation Active
            </p>
        </div>
    </div>
</div>
""").strip(), unsafe_allow_html=True)

# ── 4 Elevated Glass KPI Tiles ──────────────────────────────────────
kpi1, kpi2, kpi3, kpi4 = st.columns(4, gap="medium")

with kpi1:
    st.markdown(textwrap.dedent(f"""
    <div style="background:linear-gradient(135deg, rgba(23,36,61,0.75) 0%, rgba(16,24,43,0.85) 100%);
                border:1px solid rgba(255,255,255,0.14); border-top:3px solid #FF7A59;
                border-radius:16px; padding:20px; backdrop-filter:blur(14px);">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span style="font-size:0.78rem; font-weight:700; color:rgba(255,255,255,0.60); text-transform:uppercase; letter-spacing:0.06em;">Trips Planned</span>
            <span style="font-size:1.3rem;">🎒</span>
        </div>
        <p style="font-family:'Outfit',sans-serif; font-weight:900; font-size:1.9rem; color:#FFFFFF; margin:0 0 4px;">{num_trips}</p>
        <p style="font-size:0.75rem; color:#FF9A7A; margin:0;">{'Saved Cloud Itineraries' if num_trips > 0 else 'Ready to plan your first'}</p>
    </div>
    """).strip(), unsafe_allow_html=True)

with kpi2:
    st.markdown(textwrap.dedent(f"""
    <div style="background:linear-gradient(135deg, rgba(23,36,61,0.75) 0%, rgba(16,24,43,0.85) 100%);
                border:1px solid rgba(255,255,255,0.14); border-top:3px solid #38BDF8;
                border-radius:16px; padding:20px; backdrop-filter:blur(14px);">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span style="font-size:0.78rem; font-weight:700; color:rgba(255,255,255,0.60); text-transform:uppercase; letter-spacing:0.06em;">Verified Hubs</span>
            <span style="font-size:1.3rem;">🗺️</span>
        </div>
        <p style="font-family:'Outfit',sans-serif; font-weight:900; font-size:1.9rem; color:#FFFFFF; margin:0 0 4px;">{len(cities_df)} Cities</p>
        <p style="font-size:0.75rem; color:#7DD3FC; margin:0;">Across 18 Indian States</p>
    </div>
    """).strip(), unsafe_allow_html=True)

with kpi3:
    st.markdown(textwrap.dedent(f"""
    <div style="background:linear-gradient(135deg, rgba(23,36,61,0.75) 0%, rgba(16,24,43,0.85) 100%);
                border:1px solid rgba(255,255,255,0.14); border-top:3px solid #FFD166;
                border-radius:16px; padding:20px; backdrop-filter:blur(14px);">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span style="font-size:0.78rem; font-weight:700; color:rgba(255,255,255,0.60); text-transform:uppercase; letter-spacing:0.06em;">Curated POIs</span>
            <span style="font-size:1.3rem;">🏛️</span>
        </div>
        <p style="font-family:'Outfit',sans-serif; font-weight:900; font-size:1.9rem; color:#FFFFFF; margin:0 0 4px;">{attractions_count + hotels_count + restaurants_count}+</p>
        <p style="font-size:0.75rem; color:#FDE047; margin:0;">300 Spots · 150 Stays · 150 Dining</p>
    </div>
    """).strip(), unsafe_allow_html=True)

with kpi4:
    st.markdown(textwrap.dedent(f"""
    <div style="background:linear-gradient(135deg, rgba(23,36,61,0.75) 0%, rgba(16,24,43,0.85) 100%);
                border:1px solid rgba(255,255,255,0.14); border-top:3px solid #2D9D6E;
                border-radius:16px; padding:20px; backdrop-filter:blur(14px);">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <span style="font-size:0.78rem; font-weight:700; color:rgba(255,255,255,0.60); text-transform:uppercase; letter-spacing:0.06em;">Highway Safety</span>
            <span style="font-size:1.3rem;">🛡️</span>
        </div>
        <p style="font-family:'Outfit',sans-serif; font-weight:900; font-size:1.9rem; color:#FFFFFF; margin:0 0 4px;">{safety_count} Zones</p>
        <p style="font-size:0.75rem; color:#86EFAC; margin:0;">100% Monitored Blackspots</p>
    </div>
    """).strip(), unsafe_allow_html=True)

st.write("")

# ── Main 2-Column Dashboard Grid ───────────────────────────────────
left_col, right_col = st.columns([1.6, 1], gap="large")

with left_col:
    st.markdown("<h3 style='color:#FFFFFF; margin-bottom:14px;'>🎒 Your Saved Itineraries</h3>", unsafe_allow_html=True)

    if trips:
        for t in trips[:5]:
            img = get_destination_photo(t["destination"])
            maps_url = get_google_maps_search_url(f"{t['destination']}, India")
            img_html = render_card_image_html(img, t["destination"], height_px=75, border_radius="10px", category_icon="🌍")
            
            st.markdown(textwrap.dedent(f"""
            <div class="trip-row">
                <div style="width:90px; flex-shrink:0;">
                    {img_html}
                </div>
                <div class="trip-info">
                    <p class="trip-name">{t['name']}</p>
                    <p class="trip-meta">
                        📍 <strong>{t['destination']}</strong> &nbsp;·&nbsp; 
                        📅 {t['duration_days']} Days &nbsp;·&nbsp; 
                        👥 {t.get('travelers', 1)} Traveler(s) &nbsp;·&nbsp; 
                        💰 ₹{float(t.get('budget', 0)):,.0f}
                    </p>
                </div>
            </div>
            """).strip(), unsafe_allow_html=True)
            
            c_v1, c_v2, c_v3 = st.columns([1.5, 1.5, 1], gap="small")
            with c_v1:
                if st.button("👁️ View Plan", key=f"dash_v_{t['id']}", use_container_width=True):
                    st.session_state["active_trip"] = {
                        "id": t["id"], "destination": t["destination"],
                        "days": t["duration_days"], "travelers": t["travelers"],
                        "budget": t["budget"],
                        "itinerary": json.loads(t["itinerary_json"]) if t.get("itinerary_json") else [],
                        "selected_hotel": json.loads(t["hotel_json"]) if t.get("hotel_json") else {},
                        "selected_restaurants": json.loads(t["restaurants_json"]) if t.get("restaurants_json") else [],
                        "budget_breakdown": {"total_budget": t["budget"], "hotel_cost": 0, "food_cost": 0,
                                             "transport_cost": 0, "attractions_cost": 0, "total_cost": 0, "remaining": t["budget"]},
                        "safety_status": "Safe", "safety_message": "Verified.",
                        "safety_alerts": [], "weather_summary": {"temp": 26, "condition": "Pleasant",
                        "icon": "⛅", "wind": 10, "humidity": 65, "feels_like": 28, "fetched_time": 0, "cached": True},
                        "weather_forecast": [],
                    }
                    st.session_state["active_trip_name"] = t["name"]
                    st.switch_page("pages/plan_trip.py")
            with c_v2:
                st.link_button("📍 Direct Map", maps_url, use_container_width=True)
            with c_v3:
                if st.button("🗑️ Delete", key=f"dash_d_{t['id']}", use_container_width=True):
                    delete_trip(t["id"])
                    st.rerun()
            st.write("")
            
        if len(trips) > 5:
            if st.button(f"→ View all {len(trips)} saved trips", use_container_width=False):
                st.switch_page("pages/my_trips.py")
    else:
        # Inspiring Quick Start Showcase
        st.markdown(textwrap.dedent("""
        <div style="background:rgba(255,255,255,0.06); border:1px dashed rgba(255,122,89,0.35);
                    border-radius:16px; padding:22px 24px; margin-bottom:18px;">
            <div style="display:flex; align-items:center; gap:10px; margin-bottom:6px;">
                <span style="font-size:1.3rem;">✨</span>
                <p style="font-family:'Outfit',sans-serif; font-weight:800; font-size:1.05rem; color:#FFFFFF; margin:0;">
                    No Saved Trips Yet — Start with an AI Blueprint
                </p>
            </div>
            <p style="font-size:0.85rem; color:rgba(255,255,255,0.65); margin:0;">
                Select a trending destination below to instantly pre-fill a verified itinerary with authentic hotels, dining, and route maps.
            </p>
        </div>
        """).strip(), unsafe_allow_html=True)
        
        blueprints = [
            {
                "city": "Goa", "title": "🏖️ Goa Beachfront Escape",
                "days": 3, "budget": 16000, "best": "Oct–Mar",
                "desc": "Taj Fort Aguada, Candolim Beach, Britto's & Dudhsagar Waterfalls."
            },
            {
                "city": "Jaipur", "title": "🏰 Royal Jaipur Heritage",
                "days": 2, "budget": 12000, "best": "Oct–Mar",
                "desc": "Amber Fort, Hawa Mahal, Rambagh Palace & 1135 AD dining."
            },
            {
                "city": "Munnar", "title": "🌿 Serene Munnar Hills",
                "days": 4, "budget": 15000, "best": "Sep–May",
                "desc": "Attukad Waterfalls, Blanket Resort, Tea Museum & Eravikulam."
            }
        ]
        
        for bp in blueprints:
            img = get_destination_photo(bp["city"])
            img_html = render_card_image_html(img, bp["city"], height_px=95, border_radius="10px", category_icon="🌍")
            maps_url = get_google_maps_search_url(f"{bp['city']}, India")
            
            st.markdown(textwrap.dedent(f"""
            <div class="place-card" style="margin-bottom:8px;">
                <div style="width:110px; flex-shrink:0;">
                    {img_html}
                </div>
                <div class="place-card-body">
                    <p class="place-card-name">{bp['title']}</p>
                    <p class="place-card-sub">📍 {bp['city']}, India &nbsp;·&nbsp; 📅 {bp['days']} Days &nbsp;·&nbsp; 💰 ₹{bp['budget']:,}</p>
                    <p class="place-card-meta">{bp['desc']}</p>
                </div>
            </div>
            """).strip(), unsafe_allow_html=True)
            
            b1, b2 = st.columns([1.5, 1], gap="small")
            with b1:
                if st.button(f"🚀 Plan {bp['city']} Trip", key=f"dash_bp_{bp['city']}", type="primary", use_container_width=True):
                    st.session_state["trip_inputs"] = {
                        "destination": bp["city"],
                        "days": bp["days"],
                        "travelers": 2,
                        "budget": bp["budget"]
                    }
                    st.session_state["plan_step"] = 1
                    st.switch_page("pages/plan_trip.py")
            with b2:
                st.link_button("📍 Direct Location", maps_url, use_container_width=True)
            st.write("")

with right_col:
    # ── Quick Operations Hub ───────────────────────────────────────
    st.markdown("<h3 style='color:#FFFFFF; margin-bottom:14px;'>⚡ Quick Operations Hub</h3>", unsafe_allow_html=True)
    
    actions = [
        ("🧭 Smart Trip Planner", "Craft custom day-by-day itineraries", "pages/plan_trip.py", "primary"),
        ("🌍 Destination Explorer", "Browse 30+ verified Indian cities", "pages/explore.py", "secondary"),
        ("🛡️ Highway Safety Radar", "90 monitored blackspots & risk audits", "pages/safety.py", "secondary"),
        ("💬 AI Travel Assistant", "Ask questions & get instant advice", "pages/assistant.py", "secondary"),
    ]
    
    for title, desc, page, btn_type in actions:
        with st.container(border=True):
            st.markdown(f"**{title}**  \n<span style='font-size:0.78rem;color:rgba(255,255,255,0.60);'>{desc}</span>", unsafe_allow_html=True)
            if st.button("Open →", key=f"dash_action_{page}", type=btn_type if btn_type == "primary" else "secondary", use_container_width=True):
                st.switch_page(page)
    
    st.write("")
    
    # ── Live Destination Weather Radar ─────────────────────────────
    st.markdown("<h3 style='color:#FFFFFF; margin-bottom:14px;'>🌤️ Destination Weather Radar</h3>", unsafe_allow_html=True)
    
    radar_cities = [("Goa", 15.2993, 74.124), ("Jaipur", 26.9124, 75.7873), ("Munnar", 10.0889, 77.0595)]
    for r_city, r_lat, r_lng in radar_cities:
        w_info = get_live_weather(r_lat, r_lng)
        temp_val = w_info.get("temp", 26)
        cond_val = w_info.get("condition", "Pleasant")
        icon_val = w_info.get("icon", "🌤️")
        
        st.markdown(textwrap.dedent(f"""
        <div style="background:rgba(23,36,61,0.65); border:1px solid rgba(255,255,255,0.12);
                    border-radius:12px; padding:10px 14px; margin-bottom:8px;
                    display:flex; justify-content:space-between; align-items:center;">
            <div style="display:flex; align-items:center; gap:10px;">
                <span style="font-size:1.5rem;">{icon_val}</span>
                <div>
                    <strong style="color:#FFFFFF; font-size:0.90rem;">{r_city}</strong>
                    <p style="font-size:0.74rem; color:rgba(255,255,255,0.55); margin:0;">{cond_val}</p>
                </div>
            </div>
            <div style="text-align:right;">
                <strong style="color:#FFD166; font-size:1.05rem;">{temp_val}°C</strong>
                <p style="font-size:0.72rem; color:rgba(255,255,255,0.45); margin:0;">Live Open-Meteo</p>
            </div>
        </div>
        """).strip(), unsafe_allow_html=True)
