"""
Finds destinations, tourist places, hotels and restaurants.

Every public function follows the same "demo-proof" pattern:

    1. Try the live Geoapify API (only if a key exists and live mode is on).
    2. If anything goes wrong (no internet, bad key, rate limit, empty
       result) fall back to the curated offline data in demo_data.py.
    3. Return the data AND where it came from ("live" or "demo"), so the
       UI can show an honest LIVE / DEMO badge.
"""

import re

import requests
import streamlit as st

from config import HTTP_TIMEOUT, geoapify_key
from demo_data import CITY_COORDS, DESTINATIONS, resolve_city
from insights import enrich_place


GEOCODING_URL = "https://api.geoapify.com/v1/geocode/search"
PLACES_URL = "https://api.geoapify.com/v2/places"

LIVE = "live"
DEMO = "demo"


# ----------------------------------
# TEXT NORMALIZATION
# ----------------------------------

def normalize_name(name):

    if not name:
        return ""

    name = re.sub(r"[^a-z0-9]+", " ", str(name).lower())

    return " ".join(name.split())


def curated_guide(destination_name):
    """Return the curated guide for a destination, or None."""

    city = resolve_city(destination_name)
    return DESTINATIONS.get(city) if city else None


# ----------------------------------
# LIVE API HELPERS (cached; errors are NOT cached)
# ----------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def _live_geocode(text, api_key):

    response = requests.get(
        GEOCODING_URL,
        params={
            "text": text,
            "filter": "countrycode:in",
            "format": "json",
            "limit": 5,
            "apiKey": api_key,
        },
        timeout=HTTP_TIMEOUT,
    )
    response.raise_for_status()

    results = response.json().get("results", [])

    if not results:
        return None

    # Prefer an exact name match, otherwise the best-ranked result.
    selected = next(
        (
            item for item in results
            if str(item.get("name", "")).strip().lower() == text.lower()
        ),
        results[0],
    )

    return {
        "name": selected.get("name") or selected.get("city") or text,
        "place_id": selected.get("place_id"),
        "lat": float(selected["lat"]),
        "lon": float(selected["lon"]),
    }


@st.cache_data(ttl=86400, show_spinner=False)
def _live_places(categories, lat, lon, radius_m, api_key, limit=100):
    """Raw Geoapify Places search around a point."""

    response = requests.get(
        PLACES_URL,
        params={
            "categories": categories,
            "filter": f"circle:{lon},{lat},{radius_m}",
            "bias": f"proximity:{lon},{lat}",
            "limit": limit,
            "lang": "en",
            "apiKey": api_key,
        },
        timeout=HTTP_TIMEOUT,
    )
    response.raise_for_status()

    places = []
    seen = set()

    for feature in response.json().get("features", []):

        props = feature.get("properties", {})
        name = props.get("name")

        if not name:
            continue

        key = normalize_name(name)
        if key in seen:
            continue
        seen.add(key)

        lat_value = props.get("lat")
        lon_value = props.get("lon")

        if lat_value is None or lon_value is None:
            coords = feature.get("geometry", {}).get("coordinates", [])
            if len(coords) < 2:
                continue
            lon_value, lat_value = coords[0], coords[1]

        categories_list = props.get("categories", [])
        if isinstance(categories_list, str):
            categories_list = [categories_list]

        places.append({
            "name": name,
            "category": ", ".join(categories_list),
            "description": props.get("formatted") or props.get("address_line2") or "",
            "lat": float(lat_value),
            "lon": float(lon_value),
            "place_id": props.get("place_id"),
            "distance_m": props.get("distance"),
            "stars": (props.get("datasource", {}).get("raw", {}) or {}).get("stars"),
        })

    return places


# ----------------------------------
# DESTINATION GEOCODING
# ----------------------------------

def find_destination(destination, use_live=True):
    """
    Return {"name", "lat", "lon", "source"} for a place name, or None.
    Never raises.
    """

    if not destination or not str(destination).strip():
        return None

    text = str(destination).strip()
    api_key = geoapify_key()

    if use_live and api_key:
        try:
            result = _live_geocode(text, api_key)
            if result:
                return {**result, "source": LIVE}
        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass  # fall through to offline data

    city = resolve_city(text)

    if city:
        lat, lon = CITY_COORDS[city]
        return {"name": city, "lat": lat, "lon": lon, "place_id": None, "source": DEMO}

    return None


# ----------------------------------
# TOURIST PLACE DISCOVERY
# ----------------------------------

TOURIST_CATEGORIES = (
    "tourism,heritage,building.historic,entertainment.museum,"
    "religion.place_of_worship,memorial,leisure.park,natural,beach"
)


def find_tourist_places(destination_info, use_live=True):
    """
    Return (list_of_places, source).
    Each place is enriched with pacing/crowd metadata (see insights.py).
    """

    guide = curated_guide(destination_info["name"])
    curated = {normalize_name(p["name"]): p for p in (guide or {}).get("attractions", [])}

    api_key = geoapify_key()

    if use_live and api_key:
        try:
            live = _live_places(
                TOURIST_CATEGORIES,
                destination_info["lat"],
                destination_info["lon"],
                15000,
                api_key,
            )

            if live:
                enriched = []
                for place in live:
                    match = curated.get(normalize_name(place["name"]))
                    enriched.append(enrich_place({**place, **match} if match else place))
                return enriched, LIVE

        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass

    if guide:
        return [enrich_place(dict(p)) for p in guide["attractions"]], DEMO

    return [], DEMO


# ----------------------------------
# HOTELS
# ----------------------------------

PREMIUM_WORDS = ("resort", "palace", "taj", "radisson", "hyatt", "marriott", "itc",
                 "oberoi", "leela", "evolve", "spa", "club mahindra")
BUDGET_WORDS = ("lodge", "guest", "hostel", "homestay", "home stay", "dorm",
                "zostel", "mess", "boarding", "rooms")

TIER_PRICE = {"Budget": 1500, "Standard": 3200, "Premium": 8000}


def _stable_jitter(name, spread=0.25):
    """Same name -> same small price variation, so numbers don't jump on rerun."""

    seed = sum(ord(ch) for ch in name) % 100
    return 1 + spread * (seed / 100 - 0.5)


def _guess_hotel_tier(name, stars):

    try:
        if stars is not None:
            stars = float(stars)
            if stars >= 4:
                return "Premium"
            if stars >= 3:
                return "Standard"
    except (TypeError, ValueError):
        pass

    lowered = name.lower()

    if any(word in lowered for word in PREMIUM_WORDS):
        return "Premium"
    if any(word in lowered for word in BUDGET_WORDS):
        return "Budget"

    return "Standard"


def _generic_hotels(destination_info):
    """Last-resort suggestions when there's no live data and no curated guide."""

    city = destination_info["name"]
    lat, lon = destination_info["lat"], destination_info["lon"]

    return [
        {"name": f"KSTDC Hotel Mayura / budget lodge near {city} bus stand", "tier": "Budget",
         "area": "Bus stand", "price": TIER_PRICE["Budget"], "rating": None,
         "lat": lat, "lon": lon, "highlight": "Government-run stays are clean and good value"},
        {"name": f"Business hotel in central {city}", "tier": "Standard",
         "area": "City centre", "price": TIER_PRICE["Standard"], "rating": None,
         "lat": lat, "lon": lon, "highlight": "Look for 4.0+ rated, free cancellation"},
        {"name": f"Resort on the outskirts of {city}", "tier": "Premium",
         "area": "Outskirts", "price": TIER_PRICE["Premium"], "rating": None,
         "lat": lat, "lon": lon, "highlight": "Worth it for longer stays"},
    ]


def find_hotels(destination_info, use_live=True):
    """Return (list_of_hotels, source)."""

    api_key = geoapify_key()

    if use_live and api_key:
        try:
            live = _live_places(
                "accommodation.hotel,accommodation.guest_house,accommodation.hostel",
                destination_info["lat"],
                destination_info["lon"],
                8000,
                api_key,
                limit=40,
            )

            hotels = []
            for place in live:
                tier = _guess_hotel_tier(place["name"], place.get("stars"))
                hotels.append({
                    "name": place["name"],
                    "tier": tier,
                    "area": (place["description"] or "").split(",")[0],
                    "price": round(TIER_PRICE[tier] * _stable_jitter(place["name"]), -2),
                    "rating": None,
                    "lat": place["lat"],
                    "lon": place["lon"],
                    "highlight": (
                        f"{place['distance_m'] / 1000:.1f} km from centre"
                        if place.get("distance_m") is not None else "Near the centre"
                    ),
                })

            if hotels:
                return hotels, LIVE

        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass

    guide = curated_guide(destination_info["name"])

    if guide:
        return [dict(h) for h in guide["hotels"]], DEMO

    return _generic_hotels(destination_info), DEMO


# ----------------------------------
# RESTAURANTS
# ----------------------------------

def find_restaurants(destination_info, use_live=True):
    """Return (list_of_restaurants, source)."""

    api_key = geoapify_key()

    if use_live and api_key:
        try:
            live = _live_places(
                "catering.restaurant,catering.cafe",
                destination_info["lat"],
                destination_info["lon"],
                6000,
                api_key,
                limit=40,
            )

            restaurants = []
            for place in live:
                category = place["category"].lower()
                cuisine = "Cafe" if "cafe" in category else "Restaurant"

                # Geoapify categories look like "catering.restaurant.indian"
                for part in category.split(","):
                    bits = part.strip().split(".")
                    if len(bits) >= 3 and bits[1] == "restaurant":
                        cuisine = bits[2].replace("_", " ").title()
                        break

                restaurants.append({
                    "name": place["name"],
                    "cuisine": cuisine,
                    "must_try": "Ask for the house special",
                    "price_for_two": round(400 * _stable_jitter(place["name"], 0.8), -1),
                    "veg": "vegetarian" in category or "vegan" in category,
                    "lat": place["lat"],
                    "lon": place["lon"],
                    "tag": (
                        f"{place['distance_m'] / 1000:.1f} km away"
                        if place.get("distance_m") is not None else "Nearby"
                    ),
                })

            if restaurants:
                return restaurants, LIVE

        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass

    guide = curated_guide(destination_info["name"])

    if guide:
        return [dict(r) for r in guide["restaurants"]], DEMO

    return [], DEMO
