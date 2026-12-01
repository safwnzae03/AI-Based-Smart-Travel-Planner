"""
Emergency safety assistance: nearby hospitals + emergency numbers.

find_nearby_hospitals() tries the live Geoapify API first and falls back to
the curated hospital list in demo_data.py, so the SOS feature still shows
something useful with no internet.
"""

import math

import pandas as pd
import requests

from config import HTTP_TIMEOUT, geoapify_key
from demo_data import CITY_COORDS, DESTINATIONS, EMERGENCY_NUMBERS


PLACES_URL = "https://api.geoapify.com/v2/places"

COLUMNS = ["Hospital / Clinic", "Address", "Distance (km)", "Latitude", "Longitude"]


def _distance_km(lat1, lon1, lat2, lon2):

    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
    a = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 6371 * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def _live_hospitals(lat, lon, radius, api_key):

    response = requests.get(
        PLACES_URL,
        params={
            "categories": "healthcare.hospital,healthcare.clinic_or_praxis",
            "filter": f"circle:{lon},{lat},{radius}",
            "bias": f"proximity:{lon},{lat}",
            "limit": 20,
            "apiKey": api_key,
        },
        timeout=HTTP_TIMEOUT,
    )
    response.raise_for_status()

    hospitals = []

    for feature in response.json().get("features", []):
        properties = feature.get("properties", {})
        coordinates = feature.get("geometry", {}).get("coordinates", [])
        name = properties.get("name")

        if not name or len(coordinates) < 2:
            continue

        hospitals.append({
            "Hospital / Clinic": name,
            "Address": properties.get("formatted", "Address unavailable"),
            "Distance (km)": round(properties.get("distance", 0) / 1000, 2),
            "Latitude": coordinates[1],
            "Longitude": coordinates[0],
        })

    return hospitals


def _curated_hospitals(lat, lon, max_km=80):
    """Hospitals from the curated guides that are within max_km of the point."""

    hospitals = []

    for city, guide in DESTINATIONS.items():
        for hospital in guide.get("hospitals", []):
            distance = _distance_km(lat, lon, hospital["lat"], hospital["lon"])
            if distance <= max_km:
                hospitals.append({
                    "Hospital / Clinic": hospital["name"],
                    "Address": f"{city}, Karnataka (approximate location)",
                    "Distance (km)": round(distance, 2),
                    "Latitude": hospital["lat"],
                    "Longitude": hospital["lon"],
                })

    return hospitals


def find_nearby_hospitals(lat, lon, radius=10000, use_live=True):
    """
    Return (DataFrame, source) - source is "live" or "demo".
    Never raises and never draws UI (the app decides how to show errors).
    """

    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return pd.DataFrame(columns=COLUMNS), "demo"

    api_key = geoapify_key()

    if use_live and api_key:
        try:
            hospitals = _live_hospitals(lat, lon, radius, api_key)
            if hospitals:
                return pd.DataFrame(hospitals).sort_values("Distance (km)"), "live"
        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass

    hospitals = _curated_hospitals(lat, lon)

    if hospitals:
        return pd.DataFrame(hospitals).sort_values("Distance (km)"), "demo"

    return pd.DataFrame(columns=COLUMNS), "demo"


def directions_url(lat, lon):
    return f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}"


def nearest_city(lat, lon):
    """Name of the closest known Karnataka city - handy for a GPS sanity check."""

    return min(
        CITY_COORDS,
        key=lambda city: _distance_km(lat, lon, *CITY_COORDS[city]),
    )


def emergency_numbers():
    return EMERGENCY_NUMBERS
