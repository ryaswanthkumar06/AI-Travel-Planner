"""
Unit tests for Places Photos Resolution and Google Places Live Ratings.
Verifies:
1. Accurate, distinct photo resolution without mismatched fallbacks.
2. Google Places API live rating & review count extraction (mocked).
3. Graceful fallback to verified dataset ratings (no dummy fixed 4.5 for all places).
4. Prevention of repeated identical photos across attractions in an itinerary.
"""

import pytest
from unittest.mock import patch, MagicMock

from services.image_service import (
    get_attraction_image,
    get_hotel_image,
    get_restaurant_image,
    get_destination_image,
    ATTRACTION_SPECIFIC_IMAGES
)
from services.photo_service import (
    resolve_place_photo,
    get_destination_photo,
    get_attraction_photo,
    get_hotel_photo,
    get_restaurant_photo,
    get_live_place_rating,
    clear_cache
)
from services.google_places_service import (
    get_place_rating,
    search_place_details
)
from services.itinerary_service import normalize_event


@pytest.fixture(autouse=True)
def reset_photo_cache():
    """Ensure a clean cache for each test."""
    clear_cache()
    yield
    clear_cache()


# ── Test Suite 1: Photo Matching & Distinctness ─────────────────────────────

def test_specific_landmarks_resolve_to_distinct_photos():
    """Verifies that different famous landmarks do NOT get mapped to the same photo."""
    charminar_img = get_attraction_image("Historical", "Charminar", "Hyderabad")
    golconda_img = get_attraction_image("Historical", "Golconda Fort", "Hyderabad")
    taj_img = get_attraction_image("Historical", "Taj Mahal", "Agra")
    bom_jesus_img = get_attraction_image("Religious Places", "Basilica of Bom Jesus", "Goa")
    gateway_img = get_attraction_image("Historical", "Gateway of India", "Mumbai")

    # None of these distinct landmarks should share the exact same photo
    assert charminar_img != golconda_img
    assert charminar_img != taj_img
    assert golconda_img != taj_img
    assert bom_jesus_img != taj_img
    assert gateway_img != charminar_img


def test_distinct_attractions_in_same_category_get_unique_photos():
    """Verifies that multiple attractions in the same category (e.g. Historical) receive different photos."""
    img1 = get_attraction_image("Historical", "Heritage Fort One", "Jaipur")
    img2 = get_attraction_image("Historical", "Royal Palace Two", "Jaipur")
    assert img1 != img2


def test_distinct_hotels_get_different_photos():
    """Verifies that hotels in different cities or categories receive distinct photos."""
    goa_luxury = get_hotel_image("Luxury", "The Goa Palace & Luxury Suites", "Goa")
    hyd_luxury = get_hotel_image("Luxury", "The Hyderabad Palace & Luxury Suites", "Hyderabad")
    goa_budget = get_hotel_image("Budget", "The Goa Comfort Inn & Suites", "Goa")

    assert goa_luxury != hyd_luxury
    assert goa_luxury != goa_budget


def test_distinct_restaurants_get_different_photos():
    """Verifies that restaurants of different or same cuisines get distinct photos."""
    south_dosa = get_restaurant_image("South Indian", "Goa South Bhavan", "Goa")
    north_darbar = get_restaurant_image("North Indian", "Goa North Darbar", "Goa")
    hyd_dosa = get_restaurant_image("South Indian", "Hyderabad South Bhavan", "Hyderabad")

    assert south_dosa != north_darbar
    assert south_dosa != hyd_dosa


# ── Test Suite 2: Rating Resolution & Fallback ──────────────────────────────

def test_verified_dataset_rating_used_in_fallback():
    """Verifies that known places get their true dataset rating, not a generic 4.5."""
    # Dr. Salim Ali Bird Sanctuary is in data/attractions.csv with rating 4.5
    # Chapora Fort is in data/attractions.csv with rating 4.2
    # Fort Aguada is in data/attractions.csv with rating 4.6
    res_aguada = resolve_place_photo("Fort Aguada", city_name="Goa")
    res_chapora = resolve_place_photo("Chapora Fort", city_name="Goa")

    assert res_aguada["rating"] == 4.6
    assert res_chapora["rating"] == 4.2
    assert res_aguada["rating"] != res_chapora["rating"]


def test_live_rating_from_google_places_api_new():
    """Verifies that when Google Places API returns live rating data, it is properly surfaced."""
    mock_place = {
        "id": "places/ChIJxyz123",
        "displayName": {"text": "Charminar"},
        "formattedAddress": "Charminar Rd, Hyderabad, Telangana",
        "rating": 4.7,
        "userRatingCount": 184500,
        "location": {"latitude": 17.3616, "longitude": 78.4747},
        "googleMapsUri": "https://maps.google.com/?cid=12345",
        "photos": []
    }

    with patch("services.photo_service.is_api_configured", return_value=True), \
         patch("services.photo_service._fetch_places_new", return_value=[mock_place]):
        
        res = resolve_place_photo("Charminar", city_name="Hyderabad")
        assert res["success"] is True
        assert res["rating"] == 4.7
        assert res["reviews_count"] == 184500
        assert res["is_live_rating"] is True
        assert res["rating_source"] == "Google Maps"


def test_live_rating_from_google_places_legacy():
    """Verifies that legacy Google Places textsearch correctly parses rating and review totals."""
    mock_legacy = {
        "place_id": "ChIJ_legacy_456",
        "name": "Baga Beach",
        "formatted_address": "Baga Beach, Goa, India",
        "rating": 4.4,
        "user_ratings_total": 45210,
        "geometry": {"location": {"lat": 15.5553, "lng": 73.7517}},
        "photos": []
    }

    with patch("services.photo_service.is_api_configured", return_value=True), \
         patch("services.photo_service._fetch_places_new", return_value=[]), \
         patch("services.photo_service._fetch_places_legacy", return_value=[mock_legacy]):

        res = resolve_place_photo("Baga Beach", city_name="Goa")
        assert res["success"] is True
        assert res["rating"] == 4.4
        assert res["reviews_count"] == 45210
        assert res["is_live_rating"] is True
        assert res["rating_source"] == "Google Maps"


def test_graceful_fallback_when_places_api_fails():
    """Verifies that if Google Places API throws 401 or network error, fallback rating is returned cleanly."""
    with patch("services.photo_service.is_api_configured", return_value=True), \
         patch("services.photo_service._fetch_places_new", side_effect=Exception("401 Unauthorized")), \
         patch("services.photo_service._fetch_places_legacy", side_effect=Exception("Connection timed out")):

        res = resolve_place_photo("Golconda Fort", city_name="Hyderabad")
        assert res["success"] is True
        assert res["rating"] == 4.7  # Verified rating in attractions.csv
        assert res["is_live_rating"] is False
        assert res["rating_source"] == "Verified Registry"


def test_get_live_place_rating_helper():
    """Tests the specialized helper function get_live_place_rating."""
    mock_place = {
        "id": "places/ChIJtest",
        "displayName": {"text": "Mysore Palace"},
        "rating": 4.8,
        "userRatingCount": 92000,
        "location": {"latitude": 12.2958, "longitude": 76.6394},
        "photos": []
    }

    with patch("services.photo_service.is_api_configured", return_value=True), \
         patch("services.photo_service._fetch_places_new", return_value=[mock_place]):

        live_data = get_live_place_rating("Mysore Palace", city_name="Mysuru")
        assert live_data["rating"] == 4.8
        assert live_data["reviews_count"] == 92000
        assert live_data["is_live_rating"] is True
        assert live_data["source"] == "Google Maps"


# ── Test Suite 3: Itinerary Event Normalization ─────────────────────────────

def test_normalize_event_heals_mismatched_photo_and_enriches_rating():
    """Verifies normalize_event replaces mismatched Agra Fort photos and preserves ratings."""
    raw_event = {
        "id": 1,
        "time": "10:00 AM",
        "name": "Fort Aguada",
        "type": "Attraction",
        "category": "Historical",
        "image_url": "https://images.unsplash.com/photo-1564507592333-c60657eea523?w=600",  # old Agra Fort duplicate
        "price": 25.0
    }

    normalized = normalize_event(raw_event, destination_city="Goa")

    # Mismatched photo of Agra Fort for Fort Aguada in Goa must be healed
    assert "photo-1564507592333" not in normalized["photo_url"]
    assert "photo-1506929562872" in normalized["photo_url"]  # Fort Aguada authentic lighthouse photo
    # Verified rating from dataset should be populated
    assert normalized["rating"] == 4.6
