"""
SmartTravel AI — Groq LLM Service
Handles AI-powered travel itinerary enrichment and assistant queries using Groq's
OpenAI-compatible chat completions API.
Configurable via GROQ_MODEL (defaults to llama-3.3-70b-versatile).
Uses bearer-token authentication, robust timeouts, and graceful fallback to
preserve verified database itineraries when AI is unavailable.
"""

import os
import json
import re
import copy
import logging
import requests
from utils.config import get_secret

logger = logging.getLogger(__name__)

DEFAULT_GROQ_MODEL = "openai/gpt-oss-20b"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

# Connect timeout = 3.5s, Read timeout = 20.0s
DEFAULT_TIMEOUT = (3.5, 20.0)


def get_groq_api_key() -> str:
    """
    Retrieves the Groq API key securely from the environment or Streamlit secrets.
    Returns an empty string if missing or if set to a placeholder.
    """
    key = get_secret("GROQ_API_KEY", "").strip()
    if not key or key in ("your_groq_api_key_here", "your_key_here"):
        return ""
    return key


def is_groq_configured() -> bool:
    """Returns True if a non-placeholder Groq API key is configured."""
    return bool(get_groq_api_key())


def get_groq_model() -> str:
    """
    Returns the configured Groq model name from GROQ_MODEL,
    falling back to DEFAULT_GROQ_MODEL.
    """
    model = get_secret("GROQ_MODEL", "").strip()
    return model if model else DEFAULT_GROQ_MODEL


def _build_request_headers(api_key: str) -> dict[str, str]:
    """
    Constructs Groq request headers using bearer-token authentication.
    Never exposes credentials in logs.
    """
    return {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }


def call_groq_api(
    prompt: str,
    json_mode: bool = False,
    model: str = None,
    timeout: tuple = DEFAULT_TIMEOUT,
    messages: list[dict] | None = None,
) -> str | None:
    """
    Executes a direct REST call to Groq using secure header authentication.
    Returns the generated response text on success, or None on any failure.
    Logs HTTP status codes and errors safely without exposing the API key.
    """
    api_key = get_groq_api_key()
    if not api_key:
        logger.debug("Groq API call skipped: API key is not configured.")
        return None

    selected_model = model or get_groq_model()
    headers = _build_request_headers(api_key)
    payload = {
        "model": selected_model,
        "messages": messages or [{"role": "user", "content": prompt}],
    }
    if json_mode:
        payload["response_format"] = {"type": "json_object"}

    try:
        response = requests.post(GROQ_API_URL, headers=headers, json=payload, timeout=timeout)
        if response.status_code == 200:
            res_json = response.json()
            choices = res_json.get("choices", [])
            if choices:
                message = choices[0].get("message", {})
                content = message.get("content")
                if isinstance(content, str) and content:
                    return content
            logger.warning("Groq returned HTTP 200 but response contained no message content.")
            return None
        elif response.status_code == 429:
            logger.warning("Groq API rate limit exceeded (HTTP 429). AI response unavailable.")
        elif response.status_code in (401, 403):
            logger.warning("Groq API authentication failed (HTTP %s). Check your API key.", response.status_code)
        elif response.status_code >= 500:
            logger.warning("Groq service unavailable (HTTP %s).", response.status_code)
        else:
            logger.warning("Groq API responded with unexpected HTTP %s.", response.status_code)
        return None

    except requests.exceptions.Timeout:
        logger.warning("Groq API request timed out after %s seconds.", timeout)
        return None
    except requests.exceptions.RequestException as e:
        logger.warning("Groq API network request failed: %s", type(e).__name__)
        return None
    except Exception as e:
        logger.warning("Unexpected error during Groq API request: %s", type(e).__name__)
        return None


def polish_itinerary_with_llm(itinerary_data: dict) -> dict:
    """
    Enriches candidate itinerary descriptions, personalized 'why_recommended'
    reasons, and day-level travel tips using Groq.

    Strict Safety Rules:
    - If API key is missing or invalid, returns the original itinerary unchanged.
    - If the call times out or fails, returns original itinerary unchanged.
    - Matches events strictly by (type, ID) or (type, name) to prevent cross-matching.
    - Preserves ALL factual data (coordinates, prices, ratings, hours, hotel, weather, safety, budget).
    - Never lets Groq add, remove, or modify places or factual fields.
    """
    if not itinerary_data or not isinstance(itinerary_data, dict):
        return itinerary_data

    # Return immediately if not configured
    if not is_groq_configured():
        itinerary_data["llm_polished"] = False
        itinerary_data["llm_warning"] = "API key not configured. Using verified database descriptions."
        return itinerary_data

    days = itinerary_data.get("itinerary", [])
    if not days:
        itinerary_data["llm_polished"] = False
        return itinerary_data

    # Build sanitized prompt payload: omit coordinates, prices, and internal flags
    # to avoid tampering with factual fields
    selected_hotel = itinerary_data.get("selected_hotel", {}) or {}
    prompt_data = {
        "destination": itinerary_data.get("destination", "India"),
        "days": itinerary_data.get("days", len(days)),
        "travelers": itinerary_data.get("travelers", 2),
        "interests": itinerary_data.get("interests", []),
        "travel_style": itinerary_data.get("travel_style", "Balanced"),
        "hotel": {
            "name": selected_hotel.get("name", "Hotel"),
            "category": selected_hotel.get("category", "Standard"),
        },
        "itinerary": []
    }

    for day in days:
        day_events = []
        for e in day.get("events", []):
            ev_type = e.get("type", "Activity")
            if ev_type in ["Attraction", "Restaurant"]:
                day_events.append({
                    "id": e.get("id"),
                    "type": ev_type,
                    "name": e.get("name", ""),
                    "category": e.get("category", ""),
                    "current_description": e.get("description", "")
                })
        prompt_data["itinerary"].append({
            "day": day.get("day", 1),
            "theme": day.get("theme", ""),
            "events": day_events
        })

    prompt = f"""You are a senior India travel coordinator AI for SmartTravel AI.
Polish the travel itinerary supplied below by enhancing place descriptions and adding personalized insights.

CRITICAL CONSTRAINTS:
1. DO NOT invent or add any new attractions, hotels, restaurants, coordinates, prices, ratings, or hours.
2. Use ONLY the places provided in the input JSON. Keep all 'type', 'id', and 'name' fields exactly identical.
3. Enhance the 'description' field for each Attraction and Restaurant with rich historical context, cultural tips, or visitor secrets (2-3 engaging sentences).
4. Add a new string field 'why_recommended' for each Attraction and Restaurant explaining how it matches user interests: {prompt_data['interests']}.
5. Add a new string field 'travel_tip' under each Day object providing practical advice (attire, crowd avoidance, weather precautions).
6. Return ONLY a valid JSON object matching this schema:
   {{
     "itinerary": [
       {{
         "day": 1,
         "travel_tip": "...",
         "events": [
           {{
             "id": 1,
             "type": "Attraction",
             "name": "...",
             "description": "...",
             "why_recommended": "..."
           }}
         ]
       }}
     ]
   }}

Input Itinerary Data:
{json.dumps(prompt_data, indent=2)}
"""

    raw_response = call_groq_api(prompt, json_mode=True)
    if not raw_response:
        itinerary_data["llm_polished"] = False
        itinerary_data["llm_warning"] = "AI enhancement unavailable. Showing verified database itinerary."
        return itinerary_data

    try:
        # Strip potential markdown fences if present
        cleaned_text = re.sub(r"^```(?:json)?\s*", "", raw_response.strip(), flags=re.IGNORECASE)
        cleaned_text = re.sub(r"\s*```$", "", cleaned_text)

        parsed_llm = json.loads(cleaned_text)
        llm_days = parsed_llm.get("itinerary", [])
        if not isinstance(llm_days, list) or not llm_days:
            itinerary_data["llm_polished"] = False
            itinerary_data["llm_warning"] = "AI response format invalid. Showing verified database itinerary."
            return itinerary_data

        # Merge descriptions, why_recommended, and travel_tip strictly without mutating factual fields
        for idx_day, orig_day in enumerate(itinerary_data["itinerary"]):
            matched_llm_day = None
            orig_day_num = orig_day.get("day")
            for ld in llm_days:
                if ld.get("day") == orig_day_num:
                    matched_llm_day = ld
                    break
            if not matched_llm_day and idx_day < len(llm_days):
                matched_llm_day = llm_days[idx_day]

            if matched_llm_day:
                tip = matched_llm_day.get("travel_tip")
                if tip and isinstance(tip, str):
                    orig_day["travel_tip"] = tip.strip()

                llm_events = matched_llm_day.get("events", [])
                for orig_ev in orig_day.get("events", []):
                    orig_type = orig_ev.get("type")
                    orig_id = orig_ev.get("id")
                    orig_name = str(orig_ev.get("name", "")).strip().lower()

                    if orig_type in ["Attraction", "Restaurant"]:
                        # Stable matching: must match type AND (id or name)
                        matched_llm_ev = None
                        for lev in llm_events:
                            lev_type = lev.get("type")
                            if lev_type != orig_type:
                                # Never match attraction with restaurant even if id is the same
                                continue

                            # Match by ID first if present
                            if orig_id is not None and lev.get("id") is not None:
                                if str(lev.get("id")) == str(orig_id):
                                    matched_llm_ev = lev
                                    break

                            # Match by name as fallback
                            lev_name = str(lev.get("name", "")).strip().lower()
                            if lev_name and lev_name == orig_name:
                                matched_llm_ev = lev
                                break

                        if matched_llm_ev:
                            new_desc = matched_llm_ev.get("description")
                            if new_desc and isinstance(new_desc, str) and len(new_desc.strip()) > 10:
                                orig_ev["description"] = new_desc.strip()

                            why_rec = matched_llm_ev.get("why_recommended")
                            if why_rec and isinstance(why_rec, str):
                                orig_ev["why_recommended"] = why_rec.strip()

        itinerary_data["llm_polished"] = True
        itinerary_data.pop("llm_warning", None)
        return itinerary_data

    except json.JSONDecodeError:
        logger.warning("Failed to decode JSON from Groq response.")
    except Exception as e:
        logger.warning("Error during Groq itinerary enrichment: %s", type(e).__name__)

    itinerary_data["llm_polished"] = False
    itinerary_data["llm_warning"] = "AI response parsing failed. Showing verified database itinerary."
    return itinerary_data


def query_groq_assistant(prompt: str, history: list[dict] | None = None, context: dict | None = None) -> str | None:
    """
    Sends a conversational query and recent chat context to Groq.
    Returns response text on success, or None when the AI service is unavailable.
    """
    messages = [{
        "role": "system",
        "content": (
            "You are SmartTravel AI, a helpful conversational travel assistant. "
            "Understand the user's intent and respond naturally to the exact question, "
            "including greetings and follow-up questions. Use supplied verified travel "
            "data for specific facts; do not invent prices, ratings, weather, safety "
            "conditions, or places. If required information is missing, say so and ask "
            "a concise follow-up question. Do not force every reply into a travel list."
        ),
    }]
    for message in (history or [])[-10:]:
        role = message.get("role")
        content = message.get("content")
        if role in {"user", "assistant"} and isinstance(content, str) and content.strip():
            messages.append({"role": role, "content": content[-4000:]})
    user_content = (
        f"{prompt}\n\nTravel context:\n"
        f"{json.dumps(context or {}, ensure_ascii=False, default=str)}"
    )
    messages.append({"role": "user", "content": user_content})
    return call_groq_api(prompt, json_mode=False, messages=messages)


def plan_attractions_with_llm(
    attractions: list[dict],
    days: int,
    attractions_per_day: int,
    interests: list[str],
    travel_style: str,
    budget: float,
) -> list[dict] | None:
    """Ask Groq to create a day-by-day plan using only verified attraction IDs."""
    if not is_groq_configured() or not attractions or days < 1:
        return None

    candidate_briefs = [
        {
            "id": attraction.get("id"),
            "name": attraction.get("name"),
            "category": attraction.get("category"),
            "description": attraction.get("description"),
            "price": attraction.get("price", 0),
            "rating": attraction.get("rating"),
            "duration_minutes": attraction.get("visit_duration_minutes", 90),
            "latitude": attraction.get("latitude"),
            "longitude": attraction.get("longitude"),
        }
        for attraction in attractions[:50]
    ]
    required_count = min(days * attractions_per_day, len(candidate_briefs))
    prompt = f"""Create a personalized {days}-day travel itinerary for {travel_style} travelers.
Interests: {interests}
Total trip budget: INR {budget}
Choose exactly {required_count} different attractions from the verified options below.
Put at least one attraction on every day when there are enough options. Use no more than
{attractions_per_day} attractions per day. Group nearby places on the same day when practical.
Do not invent places or change their facts. Respond only as JSON with this shape:
{{"days":[{{"day":1,"theme":"Short day theme","travel_tip":"Practical tip","attractions":[{{"id":1,"why_recommended":"Short personalized reason"}}]}}]}}

Verified attraction options:
{json.dumps(candidate_briefs, ensure_ascii=False)}
"""
    raw_response = call_groq_api(prompt, json_mode=True)
    if not raw_response:
        return None

    try:
        cleaned_text = re.sub(r"^```(?:json)?\s*", "", raw_response.strip(), flags=re.IGNORECASE)
        cleaned_text = re.sub(r"\s*```$", "", cleaned_text)
        parsed = json.loads(cleaned_text)
    except json.JSONDecodeError:
        logger.warning("Failed to decode JSON from Groq itinerary plan.")
        return None

    plan_days = parsed.get("days")
    if not isinstance(plan_days, list) or len(plan_days) != days:
        logger.warning("Groq itinerary plan did not contain the requested number of days.")
        return None

    attractions_by_id = {
        str(attraction["id"]): attraction
        for attraction in candidate_briefs
        if attraction.get("id") is not None
    }
    normalized_days = []
    selected_ids = set()

    for day_number, plan_day in enumerate(plan_days, start=1):
        if not isinstance(plan_day, dict) or plan_day.get("day") != day_number:
            logger.warning("Groq itinerary plan contained an invalid day number.")
            return None

        plan_attractions = plan_day.get("attractions")
        if not isinstance(plan_attractions, list) or len(plan_attractions) > attractions_per_day:
            logger.warning("Groq itinerary plan contained an invalid attraction count.")
            return None

        day_attractions = []
        for planned_attraction in plan_attractions:
            if not isinstance(planned_attraction, dict):
                return None
            attraction_id = str(planned_attraction.get("id"))
            if attraction_id not in attractions_by_id or attraction_id in selected_ids:
                logger.warning("Groq itinerary plan referenced an unknown or duplicate attraction.")
                return None
            selected_ids.add(attraction_id)
            day_attractions.append({
                "id": attraction_id,
                "why_recommended": str(planned_attraction.get("why_recommended", "")).strip(),
            })

        if len(day_attractions) == 0 and required_count >= days:
            logger.warning("Groq itinerary plan left a day without attractions.")
            return None

        normalized_days.append({
            "day": day_number,
            "theme": str(plan_day.get("theme", "")).strip(),
            "travel_tip": str(plan_day.get("travel_tip", "")).strip(),
            "attractions": day_attractions,
        })

    if len(selected_ids) != required_count:
        logger.warning("Groq itinerary plan did not select the required number of attractions.")
        return None

    return normalized_days
