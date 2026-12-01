import requests
import streamlit as st
import pandas as pd


def find_nearby_hospitals(lat, lon, radius=10000):
    """Find hospitals and clinics near the supplied coordinates."""

    api_key = st.secrets["GEOAPIFY_API_KEY"]

    url = "https://api.geoapify.com/v2/places"

    params = {
        "categories": "healthcare.hospital,healthcare.clinic_or_praxis",
        "filter": f"circle:{lon},{lat},{radius}",
        "bias": f"proximity:{lon},{lat}",
        "limit": 50,
        "apiKey": api_key,
    }

    try:
        response = requests.get(url, params=params, timeout=20)
        response.raise_for_status()
        data = response.json()

        hospitals = []

        for feature in data.get("features", []):
            properties = feature.get("properties", {})

            name = properties.get("name")
            coordinates = feature.get("geometry", {}).get("coordinates", [])

            if not name or len(coordinates) < 2:
                continue

            hospitals.append({
                "Hospital / Clinic": name,
                "Address": properties.get("formatted", "Address unavailable"),
                "Distance (km)": round(
                    properties.get("distance", 0) / 1000, 2
                ),
                "Latitude": coordinates[1],
                "Longitude": coordinates[0],
            })

        return pd.DataFrame(hospitals).sort_values(
            "Distance (km)"
        ) if hospitals else pd.DataFrame()

    except requests.RequestException as error:
        st.error(f"Hospital search failed: {error}")
        return pd.DataFrame()