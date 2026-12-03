"""
Core integration tests for SmartTravel AI:
- Destination & attraction image resolution (local Wikimedia + Unsplash)
- Itinerary generation for Jaipur (3 days, 2 travelers, ₹25,000, heritage/culture)
- Google Maps URL generation
- PDF export with XML special character safety
- Auth & SQLite DB operations (isolated temp DB)
"""

import os
import json
import pytest
from unittest.mock import patch

from services.data_service import get_cities, get_attractions, get_hotels, get_restaurants
from services.destination_image_service import get_destination_image, to_browser_image_src
from services.itinerary_service import generate_itinerary
from services.maps_service import (
    get_google_maps_search_url,
    get_google_maps_directions_url,
    get_google_maps_route_url,
)
from services.pdf_service import generate_trip_pdf_bytes
from services.auth_service import hash_password, verify_password
from database import db_manager


def test_all_30_destinations_have_valid_images():
    cities_df = get_cities()
    assert len(cities_df) >= 30
    for city in cities_df["city"]:
        img = get_destination_image(city)
        assert img, f"Empty image for {city}"
        if img.startswith("http"):
            assert img.startswith("https://")
        else:
            assert os.path.exists(img), f"Missing local image file for {city}: {img}"
            src = to_browser_image_src(img)
            assert src.startswith("data:image/jpeg;base64,"), f"Failed data URI conversion for {city}"


def test_eight_priority_destinations_use_local_images():
    for city in ["Hyderabad", "Mysuru", "Rishikesh", "Kochi", "Chennai", "Madurai", "Pondicherry", "Ahmedabad"]:
        img = get_destination_image(city)
        assert not img.startswith("http"), f"Expected local Wikimedia image for {city}, got {img}"
        assert os.path.exists(img), f"Local image missing on disk: {img}"


def test_jaipur_3_day_trip_generation_and_pdf():
    trip = generate_itinerary(
        destination="Jaipur",
        days=3,
        travelers=2,
        budget=25000.0,
        travel_style="Cultural",
        interests=["Historical Places", "Culture", "Museums"],
        accommodation="Mid-range Hotels",
        transportation="Public Transit",
    )
    assert trip["success"] is True
    assert trip["destination"] == "Jaipur"
    assert trip["days"] == 3
    assert trip["travelers"] == 2
    assert len(trip["itinerary"]) == 3
    assert trip["selected_hotel"].get("name")
    assert trip["budget_breakdown"]["total_budget"] == 25000.0
    assert trip["budget_breakdown"]["total_cost"] > 0

    for day in trip["itinerary"]:
        assert day["day_route_url"].startswith("https://www.google.com/maps")
        assert len(day["events"]) >= 2
        for ev in day["events"]:
            assert ev["maps_url"].startswith("https://www.google.com/maps")

    pdf_bytes = generate_trip_pdf_bytes(trip)
    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 2000


def test_pdf_handles_xml_special_chars():
    sample_trip = {
        "destination": "Goa & Konkan",
        "days": 1,
        "travelers": 2,
        "budget": 15000.0,
        "interests": ["Beaches & Sun", "Culture <Local>"],
        "selected_hotel": {
            "name": "Taj Fort Aguada Resort & Spa",
            "rating": 4.8,
            "category": "Luxury",
            "price_per_night": 8000.0,
            "amenities": "Free WiFi; Pool & Spa",
        },
        "itinerary": [{
            "day": 1,
            "theme": "Beach & Heritage",
            "weather": "Pleasant & Clear",
            "distance_km": 5.2,
            "events": [{
                "time": "10:00 AM",
                "type": "Attraction",
                "name": "Fort Aguada & Lighthouse",
                "description": "17th-century fort <historic> & scenic view.",
                "category": "Historical & Scenic",
                "cost": 25.0,
                "opening_hours": "09:00 - 18:00",
            }],
        }],
        "budget_breakdown": {
            "hotel_cost": 8000, "food_cost": 1400, "attractions_cost": 50,
            "transport_cost": 1000, "total_cost": 10450, "remaining": 4550,
        },
        "safety_status": "Safe",
        "safety_message": "Verified & monitored.",
    }
    pdf_bytes = generate_trip_pdf_bytes(sample_trip)
    assert pdf_bytes.startswith(b"%PDF")


def test_google_maps_urls():
    pin = get_google_maps_search_url("Hawa Mahal, Jaipur", 26.9239, 75.8267)
    assert pin == "https://www.google.com/maps/search/?api=1&query=26.923900,75.826700"

    dir_url = get_google_maps_directions_url(
        "Hotel", "Hawa Mahal", travel_mode="Public Transit",
        origin_coords=(26.91, 75.79), dest_coords=(26.9239, 75.8267),
    )
    assert "travelmode=transit" in dir_url

    route_url = get_google_maps_route_url([
        {"name": "A", "latitude": 26.91, "longitude": 75.79},
        {"name": "B", "latitude": 26.92, "longitude": 75.82},
        {"name": "C", "latitude": 26.98, "longitude": 75.85},
    ])
    assert "waypoints=" in route_url


def test_auth_and_sqlite_isolated(tmp_path):
    temp_db = str(tmp_path / "test_travel.db")
    with patch.object(db_manager, "DB_DIR", str(tmp_path)), \
         patch.object(db_manager, "DB_PATH", temp_db):
        db_manager.init_db()
        pwd_hash = hash_password("secret123")
        assert verify_password(pwd_hash, "secret123") is True
        assert verify_password(pwd_hash, "wrong") is False

        uid = db_manager.create_user("Test User", "test@example.com", pwd_hash)
        assert uid >= 1

        with pytest.raises(ValueError):
            db_manager.create_user("Dup User", "test@example.com", pwd_hash)

        tid = db_manager.save_trip(
            user_id=uid,
            name="Jaipur 3-Day",
            destination="Jaipur",
            start_date="2026-12-10",
            end_date="2026-12-12",
            duration_days=3,
            travelers=2,
            budget=25000.0,
            interests=["Historical Places"],
            itinerary_json=json.dumps([]),
        )
        trips = db_manager.get_user_trips(uid)
        assert len(trips) == 1
        assert trips[0]["id"] == tid
        db_manager.delete_trip(tid)
        assert db_manager.get_user_trips(uid) == []
