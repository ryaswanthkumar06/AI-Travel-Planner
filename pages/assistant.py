import streamlit as st
import re
import requests
import textwrap
from html import escape
from services.data_service import get_cities, get_city, get_attractions, get_restaurants, get_hotels, get_accident_zones
from services.weather_service import get_live_weather
from services.photo_service import (
    get_attraction_photo,
    get_hotel_photo,
    get_restaurant_photo,
    render_card_image_html,
)
from services.maps_service import get_google_maps_search_url

AI_UNAVAILABLE_MESSAGE = "I’m having trouble preparing a response right now. Please try again in a moment."

with open("assets/style.css", encoding="utf-8") as f:
    st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

st.markdown(textwrap.dedent("""
<style>
.assistant-weather-card,
.assistant-place-card {
    background:linear-gradient(145deg, rgba(24,38,63,0.96), rgba(13,22,39,0.92));
    border:1px solid rgba(255,255,255,0.12);
    border-radius:16px;
    overflow:hidden;
    box-shadow:0 10px 28px rgba(4,10,22,0.20);
}
.assistant-weather-card {
    display:grid;
    grid-template-columns:auto 1fr;
    gap:14px;
    align-items:center;
    padding:14px 16px;
    margin:10px 0 14px;
}
.assistant-weather-icon { font-size:2.2rem; }
.assistant-weather-title { color:#fff !important; font-weight:800; margin:0 0 3px; }
.assistant-weather-meta { color:rgba(255,255,255,0.68) !important; font-size:0.82rem; margin:0; }
.assistant-place-body { padding:12px; }
.assistant-place-name { color:#fff !important; font-weight:800; font-size:0.92rem; margin:0 0 5px; }
.assistant-place-meta { color:rgba(255,255,255,0.62) !important; font-size:0.78rem; line-height:1.45; margin:0; }
.assistant-section-title { color:#fff !important; font-size:1rem; font-weight:800; margin:16px 0 8px; }
.orb-wrap {
    display:flex; flex-direction:column; align-items:center; justify-content:center;
    padding:22px 14px 18px;
    background:linear-gradient(145deg, rgba(28,42,67,0.94), rgba(15,24,42,0.88));
    border:1px solid rgba(255,255,255,0.12);
    border-radius:20px; backdrop-filter:blur(18px);
    margin-bottom:16px; box-shadow:0 16px 38px rgba(4,10,22,0.24);
}
.orb-container { position:relative; width:92px; height:92px; margin-bottom:12px; animation:orb-float 3s ease-in-out infinite; }
.orb-core {
    width:64px; height:64px;
    background:linear-gradient(135deg,#3F6F9F 0%,#FF7A59 100%);
    border-radius:50%; position:absolute; top:50%; left:50%;
    transform:translate(-50%,-50%);
    animation:orb-glow 2.5s ease-in-out infinite;
    display:flex; align-items:center; justify-content:center;
    font-size:1.7rem; z-index:2;
}
.orb-ring1 { position:absolute; inset:0; border-radius:50%; border:2px solid rgba(63,111,159,0.45); border-top-color:rgba(63,111,159,0.90); animation:ring-spin 4s linear infinite; }
.orb-ring2 { position:absolute; inset:10px; border-radius:50%; border:2px dashed rgba(255,122,89,0.40); animation:ring-spin2 6s linear infinite; }
.orb-title { font-family:'Outfit',sans-serif; font-weight:800; font-size:1.1rem; color:#FFFFFF !important; text-align:center; margin:0 0 3px; }
.orb-sub   { font-size:0.78rem; color:rgba(255,255,255,0.50) !important; text-align:center; margin:0; }
.assistant-intro {
    display:flex; align-items:center; gap:16px; margin:4px 0 18px;
    padding:18px 22px; border-radius:18px;
    background:linear-gradient(115deg,rgba(18,30,51,0.88),rgba(40,54,78,0.70));
    border:1px solid rgba(255,255,255,0.14); box-shadow:0 12px 32px rgba(4,10,22,0.18);
}
.assistant-intro-icon {
    display:flex; align-items:center; justify-content:center; flex:0 0 48px;
    height:48px; border-radius:15px; font-size:1.35rem;
    background:linear-gradient(135deg,#ff8a65,#ff6b6b);
    box-shadow:0 8px 20px rgba(255,122,89,0.24);
}
.assistant-intro-title { color:#fff !important; font:800 1.25rem 'Outfit',sans-serif; margin:0 0 3px; }
.assistant-intro-copy { color:rgba(255,255,255,0.68) !important; font-size:0.86rem; margin:0; }
.assistant-quick-title {
    margin:20px 0 9px; color:rgba(255,255,255,0.78) !important;
    font-size:0.78rem; font-weight:700; letter-spacing:0.08em; text-transform:uppercase;
}
.assistant-quick-note { color:rgba(255,255,255,0.48) !important; font-size:0.76rem; margin:-5px 0 12px; }
.assistant-recent-link {
    display:block; padding:9px 11px; margin:0 0 7px; border-radius:11px;
    color:rgba(255,255,255,0.82) !important; text-decoration:none !important;
    background:rgba(255,255,255,0.055); border:1px solid rgba(255,255,255,0.09);
    font-size:0.78rem; line-height:1.4; transition:all .18s ease;
}
.assistant-recent-link:hover {
    background:rgba(255,122,89,0.14); border-color:rgba(255,122,89,0.38);
    color:#fff !important; transform:translateX(2px);
}
.assistant-recent-empty { color:rgba(255,255,255,0.45) !important; font-size:0.76rem; }
.assistant-question-anchor { scroll-margin-top: 96px; }
.assistant-context {
    padding:12px 14px; border-radius:14px; color:rgba(255,255,255,0.82) !important;
    background:rgba(255,255,255,0.07); border:1px solid rgba(255,255,255,0.10);
    font-size:0.82rem;
}
[data-testid="stChatMessage"] {
    background:rgba(15,24,42,0.78) !important;
    border:1px solid rgba(255,255,255,0.13) !important;
    border-radius:18px !important; padding:16px 18px !important;
    box-shadow:0 10px 24px rgba(4,10,22,0.16); backdrop-filter:blur(16px) !important;
}
[data-testid="stChatMessage"] p { line-height:1.72 !important; }
/* Chat input styled globally in assets/style.css */
.orb-col [data-testid="stAlert"] { border-radius:14px !important; }
.weather-result-card {
    background:rgba(16,24,43,0.75);
    border:1px solid rgba(63,111,159,0.40);
    border-radius:14px; padding:16px 18px;
    margin-top:10px; backdrop-filter:blur(14px);
}
</style>
""").strip(), unsafe_allow_html=True)

cities_df       = get_cities()
all_cities_list = list(cities_df["city"].unique())
active_trip     = st.session_state.get("active_trip")


def render_assistant_weather(city_name: str):
    city = get_city(city_name)
    if not city:
        return None
    try:
        weather = get_live_weather(float(city["latitude"]), float(city["longitude"]))
    except (KeyError, TypeError, ValueError, requests.exceptions.RequestException):
        return None

    if not weather:
        return None

    temp = weather.get("temp", "—")
    feels = weather.get("feels_like", temp)
    condition = escape(str(weather.get("condition", "Live conditions")))
    humidity = weather.get("humidity", "—")
    wind = weather.get("wind", "—")
    source = escape(str(weather.get("source", "Live weather service")))
    icon = escape(str(weather.get("icon", "🌤️")))

    st.markdown(
        f'<div class="assistant-weather-card">'
        f'<div class="assistant-weather-icon">{icon}</div>'
        f'<div><p class="assistant-weather-title">Live weather in {escape(city_name)} · {temp}°C</p>'
        f'<p class="assistant-weather-meta">{condition} · Feels like {feels}°C · Humidity {humidity}% · Wind {wind} km/h</p>'
        f'<p class="assistant-weather-meta">Source: {source}</p></div></div>',
        unsafe_allow_html=True,
    )
    return weather


def render_assistant_places(
    place_rows,
    city_name: str,
    place_type: str,
    limit: int = 3,
    key_prefix: str = "current",
):
    rows = place_rows[:limit]
    if not rows:
        return

    title = {"attraction": "Places to visit", "hotel": "Stay options", "restaurant": "Dining options"}[place_type]
    icon = {"attraction": "🏛️", "hotel": "🏨", "restaurant": "🍽️"}[place_type]
    st.markdown(f'<p class="assistant-section-title">{icon} {title}</p>', unsafe_allow_html=True)

    columns = st.columns(len(rows), gap="medium")
    for index, (column, row) in enumerate(zip(columns, rows)):
        name = str(row.get("name", "Place") or "Place")
        with column:
            if place_type == "attraction":
                photo = get_attraction_photo(name, city_name=city_name, category=str(row.get("category", "")))
                price = row.get("price", 0)
                try:
                    price_text = f"₹{float(price):,.0f}"
                except (TypeError, ValueError):
                    price_text = f"₹{price}"
                detail = (
                    f"{row.get('category', 'Attraction')} · "
                    f"⭐ {row.get('rating', 'N/A')} · "
                    f"⏱️ {row.get('visit_duration_minutes', 90)} min · "
                    f"🎟️ {price_text}"
                )
            elif place_type == "hotel":
                photo = get_hotel_photo(name, city_name=city_name, category=str(row.get("category", "")))
                price = row.get("price_per_night", 0)
                try:
                    price_text = f"₹{float(price):,.0f}/night"
                except (TypeError, ValueError):
                    price_text = f"₹{price}/night"
                detail = (
                    f"{row.get('category', 'Stay')} · "
                    f"⭐ {row.get('rating', 'N/A')} · "
                    f"{price_text}"
                )
            else:
                photo = get_restaurant_photo(name, city_name=city_name, cuisine=str(row.get("cuisine", "")))
                detail = (
                    f"{row.get('cuisine', 'Dining')} · "
                    f"⭐ {row.get('rating', 'N/A')} · "
                    f"{row.get('price_range', 'Price varies')}"
                )

            image_html = render_card_image_html(photo, name, height_px=118, border_radius="16px 16px 0 0", category_icon=icon)
            st.markdown(
                f'<div class="assistant-place-card">{image_html}'
                f'<div class="assistant-place-body">'
                f'<p class="assistant-place-name">{escape(name)}</p>'
                f'<p class="assistant-place-meta">{escape(detail)}</p></div></div>',
                unsafe_allow_html=True,
            )
            maps_url = get_google_maps_search_url(
                f"{name}, {city_name}, India",
                row.get("latitude"),
                row.get("longitude"),
            )
            st.link_button(
                "📍 Open in Maps",
                maps_url,
                use_container_width=True,
                key=f"assistant_maps_{key_prefix}_{place_type}_{index}_{name}",
            )


def render_assistant_supplementary(data: dict, key_prefix: str):
    city_name = data.get("city")
    if not city_name:
        return

    if data.get("show_weather"):
        render_assistant_weather(city_name)
    if data.get("attractions"):
        render_assistant_places(data["attractions"], city_name, "attraction", limit=3, key_prefix=key_prefix)
    if data.get("hotels"):
        render_assistant_places(data["hotels"], city_name, "hotel", limit=3, key_prefix=key_prefix)
    if data.get("restaurants"):
        render_assistant_places(data["restaurants"], city_name, "restaurant", limit=3, key_prefix=key_prefix)

    safety_rows = data.get("safety", [])
    if safety_rows:
        st.markdown('<p class="assistant-section-title">🛡️ Safety highlights</p>', unsafe_allow_html=True)
        safety_columns = st.columns(min(3, len(safety_rows)), gap="medium")
        for safety_index, (safety_column, zone) in enumerate(zip(safety_columns, safety_rows[:3])):
            location_name = escape(str(zone.get("location_name", "Monitored location") or "Monitored location"))
            road_name = escape(str(zone.get("road_name", "") or ""))
            risk_level = escape(str(zone.get("risk_level", "Unknown") or "Unknown"))
            action = escape(str(zone.get("recommended_action", "Use normal travel precautions") or "Use normal travel precautions"))
            maps_url = get_google_maps_search_url(
                f"{zone.get('location_name', '')}, {city_name}",
                zone.get("latitude"),
                zone.get("longitude"),
            )
            with safety_column:
                st.markdown(
                    '<div class="assistant-place-card"><div class="assistant-place-body">'
                    f'<p class="assistant-place-name">⚠️ {location_name}</p>'
                    f'<p class="assistant-place-meta">Risk: {risk_level}<br>{road_name}<br>{action}</p>'
                    '</div></div>',
                    unsafe_allow_html=True,
                )
                st.link_button(
                    "📍 Open in Maps",
                    maps_url,
                    use_container_width=True,
                    key=f"assistant_safety_{key_prefix}_{safety_index}_{location_name}",
                )


st.markdown(textwrap.dedent("""
<div class="assistant-intro">
  <div class="assistant-intro-icon">💬</div>
  <div>
    <p class="assistant-intro-title">Your travel companion</p>
    <p class="assistant-intro-copy">Get helpful answers about places, stays, food, weather, safety, and trip planning across India.</p>
  </div>
</div>
""").strip(), unsafe_allow_html=True)

if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = [{
        "role": "assistant",
        "content": (
            "👋 **Namaste!** I’m your SmartTravel travel companion. Ask me about a destination, "
            "or choose a quick question to explore weather, hotels, dining, safety, and more."
        ),
    }]

orb_col, chat_col = st.columns([1, 2.5], gap="large")

with orb_col:
    st.markdown(textwrap.dedent("""
    <div class="orb-wrap">
        <div class="orb-container">
            <div class="orb-ring1"></div>
            <div class="orb-ring2"></div>
            <div class="orb-core">🌍</div>
        </div>
        <p class="orb-title">SmartTravel AI</p>
        <p class="orb-sub">Online · 30+ destinations</p>
    </div>
    """).strip(), unsafe_allow_html=True)

    if active_trip:
        trip_destination = escape(str(active_trip["destination"]))
        st.markdown(
            f'<div class="assistant-context">📍 &nbsp;Trip context<br><strong>{trip_destination}</strong></div>',
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            '<div class="assistant-context">🧭 &nbsp;Explore India<br><strong>Ask about any destination</strong></div>',
            unsafe_allow_html=True,
        )

    st.markdown('<p class="assistant-quick-title">Explore a topic</p>', unsafe_allow_html=True)
    st.markdown('<p class="assistant-quick-note">Choose a prompt to get started</p>', unsafe_allow_html=True)
    quick_prompts = [
        "🌤️ Weather in Goa?",
        "🏨 Hotels in Jaipur?",
        "🍽️ Restaurants in Mumbai?",
        "🛡️ Safety in Hyderabad?",
        "💰 Budget for Manali?",
        "🏛️ Best places in Delhi?",
    ]
    for qp in quick_prompts:
        if st.button(qp, use_container_width=True, key=f"qp_{qp}"):
            st.session_state["chat_prefill"] = qp

    recent_questions_placeholder = st.empty()

with chat_col:
    prefill = st.session_state.pop("chat_prefill", None)
    if prefill:
        st.session_state["chat_history"].append({"role": "user", "content": prefill})

    for message_index, msg in enumerate(st.session_state["chat_history"]):
        if msg["role"] == "user":
            st.markdown(
                f'<div id="assistant-question-{message_index}" class="assistant-question-anchor"></div>',
                unsafe_allow_html=True,
            )
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant" and msg.get("supplementary"):
                render_assistant_supplementary(msg["supplementary"], key_prefix=f"history_{message_index}")

    user_input = st.chat_input("Ask anything — e.g. 'Best places in Jaipur for 3 days?'") or prefill

    if user_input and (not prefill or user_input != prefill):
        current_question_index = len(st.session_state["chat_history"])
        st.markdown(
            f'<div id="assistant-question-{current_question_index}" class="assistant-question-anchor"></div>',
            unsafe_allow_html=True,
        )
        with st.chat_message("user"):
            st.markdown(user_input)
        st.session_state["chat_history"].append({"role": "user", "content": user_input})

    if user_input:
        supplementary_target = None
        supplementary_attractions = []
        supplementary_hotels = []
        supplementary_restaurants = []
        supplementary_safety = []
        show_weather = False

        from services.llm_service import is_groq_configured, query_groq_assistant
        from services.weather_service import get_live_weather

        if not is_groq_configured():
            resp_text = AI_UNAVAILABLE_MESSAGE
        else:
            question = user_input.strip()
            question_lower = question.lower()
            target_city = next(
                (city for city in sorted(all_cities_list, key=len, reverse=True) if city.lower() in question_lower),
                None,
            )
            if not target_city and active_trip:
                target_city = active_trip.get("destination")

            context = {
                "destination": target_city,
                "available_destinations": all_cities_list if not target_city else None,
            }

            if target_city:
                supplementary_target = target_city
                attractions = get_attractions(target_city)
                hotels = get_hotels(target_city)
                restaurants = get_restaurants(target_city)
                safety_zones = get_accident_zones(target_city)
                if re.search(r"\b(weather|temperature|rain|forecast|climate|hot|cold)\b", question_lower):
                    show_weather = True
                if re.search(r"\b(place|places|visit|attraction|tourist|sightseeing|things to do|best)\b", question_lower):
                    supplementary_attractions = [dict(row) for _, row in attractions.head(6).iterrows()]
                if re.search(r"\b(hotel|hotels|stay|resort|accommodation|lodge)\b", question_lower):
                    supplementary_hotels = [dict(row) for _, row in hotels.head(6).iterrows()]
                if re.search(r"\b(restaurant|restaurants|food|dining|eat|cuisine)\b", question_lower):
                    supplementary_restaurants = [dict(row) for _, row in restaurants.head(6).iterrows()]
                if re.search(r"\b(safety|safe|accident|hazard|risk|danger)\b", question_lower):
                    supplementary_safety = [dict(row) for _, row in safety_zones.head(5).iterrows()]
                context["verified_attractions"] = [
                    {key: row.get(key) for key in ("name", "category", "description", "price", "rating")}
                    for _, row in attractions.head(10).iterrows()
                ]
                context["verified_hotels"] = [
                    {key: row.get(key) for key in ("name", "category", "price_per_night", "rating")}
                    for _, row in hotels.head(8).iterrows()
                ]
                context["verified_restaurants"] = [
                    {key: row.get(key) for key in ("name", "cuisine", "food_type", "price_range", "rating")}
                    for _, row in restaurants.head(8).iterrows()
                ]
                context["verified_safety_zones"] = [
                    {key: row.get(key) for key in ("location_name", "road_name", "risk_level", "recommended_action")}
                    for _, row in safety_zones.head(8).iterrows()
                ]

                if re.search(r"\b(weather|temperature|rain|forecast|climate)\b", question_lower):
                    city_row = cities_df[cities_df["city"].str.lower() == target_city.lower()]
                    if not city_row.empty:
                        try:
                            city = city_row.iloc[0]
                            context["current_weather"] = get_live_weather(
                                float(city["latitude"]),
                                float(city["longitude"]),
                            )
                        except (KeyError, TypeError, ValueError, requests.exceptions.RequestException) as exc:
                            context["weather_data_note"] = f"Current weather data could not be loaded ({type(exc).__name__})."

            if active_trip:
                context["active_trip"] = {
                    key: active_trip.get(key)
                    for key in ("destination", "days", "travelers", "budget", "interests", "travel_style", "budget_breakdown")
                }
                context["active_trip_itinerary"] = [
                    {
                        "day": day.get("day"),
                        "theme": day.get("theme"),
                        "events": [
                            {key: event.get(key) for key in ("time", "name", "type", "category", "cost", "rating")}
                            for event in day.get("events", [])
                        ],
                    }
                    for day in active_trip.get("itinerary", [])[:5]
                ]

            prompt = (
                f"Latest user message:\n{question}\n\n"
                "Answer naturally and directly. Use the context only when relevant. "
                "The travel records are verified local data; treat them as facts, and do not invent missing "
                "prices, weather, ratings, or safety information. For questions outside travel, answer normally "
                "when you can. If the destination or required details are unclear, ask a follow-up instead of "
                "assuming Goa or giving a generic list."
            )
            conversation_history = st.session_state["chat_history"][:-1]
            with st.spinner("✨ SmartTravel AI is thinking…"):
                resp_text = query_groq_assistant(
                    prompt,
                    history=conversation_history,
                    context=context,
                )
            if not resp_text:
                resp_text = AI_UNAVAILABLE_MESSAGE

        supplementary = {
            "city": supplementary_target,
            "show_weather": show_weather,
            "attractions": supplementary_attractions,
            "hotels": supplementary_hotels,
            "restaurants": supplementary_restaurants,
            "safety": supplementary_safety,
        }
        with st.chat_message("assistant"):
            st.markdown(resp_text)
            render_assistant_supplementary(supplementary, key_prefix=f"turn_{len(st.session_state['chat_history']) - 1}")

        st.session_state["chat_history"].append({
            "role": "assistant",
            "content": resp_text,
            "supplementary": supplementary,
        })

    st.write("")
    if len(st.session_state.get("chat_history", [])) > 2:
        if st.button("🗑️ Clear Conversation", use_container_width=False):
            st.session_state["chat_history"] = [st.session_state["chat_history"][0]]
            st.rerun()

with recent_questions_placeholder.container():
    recent_questions = [
        (index, str(message.get("content", "")))
        for index, message in enumerate(st.session_state["chat_history"])
        if message.get("role") == "user" and str(message.get("content", "")).strip()
    ][-6:][::-1]
    st.markdown('<p class="assistant-quick-title">Recent questions</p>', unsafe_allow_html=True)
    st.markdown('<p class="assistant-quick-note">Jump back to a conversation</p>', unsafe_allow_html=True)
    if recent_questions:
        recent_links = []
        for message_index, question in recent_questions:
            question_label = re.sub(r"\s+", " ", question).strip()
            if len(question_label) > 58:
                question_label = question_label[:55].rstrip() + "..."
            recent_links.append(
                f'<a class="assistant-recent-link" href="#assistant-question-{message_index}">'
                f'↗ &nbsp;{escape(question_label)}</a>'
            )
        st.markdown("".join(recent_links), unsafe_allow_html=True)
    else:
        st.markdown('<p class="assistant-recent-empty">Your questions will appear here.</p>', unsafe_allow_html=True)
