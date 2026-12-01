"""
Automatic trip budget estimator.

Demo-proof by design:
    * Road distance:  Geoapify (if key) -> free OSRM -> straight line x 1.3
    * Fuel price:     APIMitra (if key) -> default Bengaluru prices
Each result records its source so the UI can say LIVE or ESTIMATE.

All prices are approximate, model-based estimates - not live quotations.
"""

import math

import requests
import streamlit as st

from config import HTTP_TIMEOUT, fuel_api_key, geoapify_key
from demo_data import DEFAULT_FUEL_PRICES


GEOAPIFY_ROUTING_URL = "https://api.geoapify.com/v1/routing"
OSRM_URL = "https://router.project-osrm.org/route/v1/driving/"
FUEL_URL = "https://api.apimitra.in/fuel"

TRANSPORT_MODES = ["Bus", "Train", "Car", "Bike", "Flight"]
DEFAULT_MILEAGE = {"Car": 18.0, "Bike": 45.0}

# Hotel price per room per night for each tier (₹)
HOTEL_RATES = {"Budget": 1500, "Standard": 3200, "Premium": 8000}

# Per person, per day (₹)
FOOD_PER_DAY = 450
LOCAL_TRANSPORT_PER_DAY = 200
SIGHTSEEING_PER_DAY = 250


# --------------------------------
# DISTANCE CALCULATIONS
# --------------------------------

def haversine_distance(lat1, lon1, lat2, lon2):
    """Straight-line distance in kilometres."""

    radius = 6371

    lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2

    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


@st.cache_data(ttl=86400, show_spinner=False)
def _geoapify_road_km(start, dest, api_key):

    response = requests.get(
        GEOAPIFY_ROUTING_URL,
        params={
            "waypoints": f"{start[0]},{start[1]}|{dest[0]},{dest[1]}",
            "mode": "drive",
            "format": "json",
            "apiKey": api_key,
        },
        timeout=HTTP_TIMEOUT,
    )
    response.raise_for_status()

    results = response.json().get("results", [])
    if not results or results[0].get("distance") is None:
        raise ValueError("No route returned")

    return results[0]["distance"] / 1000


@st.cache_data(ttl=86400, show_spinner=False)
def _osrm_road_km(start, dest):

    response = requests.get(
        f"{OSRM_URL}{start[1]},{start[0]};{dest[1]},{dest[0]}",
        params={"overview": "false"},
        timeout=HTTP_TIMEOUT,
    )
    response.raise_for_status()

    data = response.json()
    if data.get("code") != "Ok" or not data.get("routes"):
        raise ValueError("No route returned")

    return data["routes"][0]["distance"] / 1000


def get_road_distance(start_coords, destination_coords, use_live=True):
    """
    Return (km, source). source is "live" or "estimate".
    Never raises.
    """

    start = (round(float(start_coords[0]), 5), round(float(start_coords[1]), 5))
    dest = (round(float(destination_coords[0]), 5), round(float(destination_coords[1]), 5))

    if use_live:
        api_key = geoapify_key()

        attempts = []
        if api_key:
            attempts.append(lambda: _geoapify_road_km(start, dest, api_key))
        attempts.append(lambda: _osrm_road_km(start, dest))

        for attempt in attempts:
            try:
                km = attempt()
                if km and km > 0:
                    return km, "live"
            except (requests.RequestException, ValueError, KeyError, TypeError, IndexError):
                continue

    # Roads are rarely straight: ~1.3x the straight line is a good estimate.
    km = haversine_distance(start[0], start[1], dest[0], dest[1]) * 1.3

    return max(km, 1.0), "estimate"


# --------------------------------
# AUTOMATIC FUEL PRICE
# --------------------------------

@st.cache_data(ttl=3600, show_spinner=False)
def _live_fuel_price(fuel_type, api_key):

    response = requests.get(
        FUEL_URL,
        params={"city": "bangalore"},
        headers={"x-api-key": api_key},
        timeout=HTTP_TIMEOUT,
    )
    response.raise_for_status()

    data = response.json()
    price_data = data.get("price") if isinstance(data, dict) else None
    selected = price_data.get(fuel_type) if isinstance(price_data, dict) else None

    if not isinstance(selected, dict) or selected.get("price") is None:
        return None

    return {
        "city": price_data.get("location") or "Bengaluru",
        "price": float(selected["price"]),
        "updated_at": data.get("fetched_at"),
    }


def get_fuel_price(fuel_type="petrol", use_live=True):
    """Return {"city", "price", "updated_at", "source"}. Never raises."""

    fuel_type = fuel_type if fuel_type in DEFAULT_FUEL_PRICES else "petrol"
    api_key = fuel_api_key()

    if use_live and api_key:
        try:
            live = _live_fuel_price(fuel_type, api_key)
            if live:
                return {**live, "source": "live"}
        except (requests.RequestException, ValueError, KeyError, TypeError):
            pass

    return {
        "city": "Bengaluru (typical)",
        "price": DEFAULT_FUEL_PRICES[fuel_type],
        "updated_at": None,
        "source": "estimate",
    }


# --------------------------------
# HOTEL TIER
# --------------------------------

def choose_hotel_tier(money_per_room_night):
    if money_per_room_night >= HOTEL_RATES["Premium"]:
        return "Premium"
    if money_per_room_night >= HOTEL_RATES["Standard"]:
        return "Standard"
    return "Budget"


# --------------------------------
# MAIN BUDGET CALCULATOR
# --------------------------------

def estimate_trip_budget(
    total_budget,
    travellers,
    days,
    transport_mode,
    start_coords,
    destination_coords,
    journey_distance_km=None,
    vehicle_mileage=None,
    fuel_type="petrol",
    fuel_info=None,
):
    """
    Estimate trip expenses.

    journey_distance_km: one-way road distance (pass it in to avoid an API call)
    fuel_info:           result of get_fuel_price() (only needed for Car/Bike)
    """

    travellers = int(travellers)
    days = int(days)

    if travellers < 1 or days < 1:
        raise ValueError("Travellers and days must be at least 1.")

    # ---------- distance ----------
    if journey_distance_km and journey_distance_km > 0:
        road_km = float(journey_distance_km)
    else:
        road_km, _ = get_road_distance(start_coords, destination_coords)

    round_trip_km = road_km * 2

    air_km = haversine_distance(
        float(start_coords[0]), float(start_coords[1]),
        float(destination_coords[0]), float(destination_coords[1]),
    )

    # ---------- transport ----------
    mode = transport_mode.lower()
    fuel_required = None
    fuel_cost = None
    vehicles = None

    if mode == "bus":
        transport = max(round_trip_km * 1.8 * travellers, 300 * travellers)

    elif mode == "train":
        transport = max(round_trip_km * 1.1 * travellers, 200 * travellers)

    elif mode == "flight":
        transport = max((air_km * 5 + 1800) * 2 * travellers, 3500 * travellers)

    elif mode in ("car", "bike"):

        if not vehicle_mileage or vehicle_mileage <= 0:
            vehicle_mileage = DEFAULT_MILEAGE[transport_mode.title()]

        if fuel_info is None:
            fuel_info = get_fuel_price(fuel_type)

        # A bike carries 2 people, a car 5 - more people means more vehicles.
        seats = 2 if mode == "bike" else 5
        vehicles = math.ceil(travellers / seats)

        fuel_required = round(round_trip_km / vehicle_mileage * vehicles, 2)
        fuel_cost = round(fuel_required * fuel_info["price"])
        transport = fuel_cost

    else:
        raise ValueError(f"Unsupported transportation method: {transport_mode}")

    transport = round(transport)

    # ---------- daily expenses ----------
    nights = max(days - 1, 1)
    rooms = math.ceil(travellers / 2)

    food = travellers * days * FOOD_PER_DAY
    local_transport = travellers * days * LOCAL_TRANSPORT_PER_DAY
    sightseeing = travellers * days * SIGHTSEEING_PER_DAY

    basic_expenses = transport + food + local_transport + sightseeing

    # ---------- accommodation ----------
    # Keep room for the 8% emergency reserve, so the chosen hotel tier
    # never pushes an otherwise-affordable trip over budget.
    available_for_hotel = max(total_budget / 1.08 - basic_expenses, 0)
    hotel_type = choose_hotel_tier(available_for_hotel / (rooms * nights))
    hotel_rate = HOTEL_RATES[hotel_type]
    accommodation = rooms * nights * hotel_rate

    # ---------- totals ----------
    subtotal = basic_expenses + accommodation
    emergency = round(subtotal * 0.08)
    estimated_total = subtotal + emergency
    remaining = total_budget - estimated_total

    expenses = {
        "Transportation": transport,
        "Accommodation": accommodation,
        "Food": food,
        "Local Transportation": local_transport,
        "Sightseeing": sightseeing,
        "Emergency Reserve": emergency,
    }

    # ---------- suggestions ----------
    suggestions = []

    if remaining >= 0:
        suggestions.append(f"Approximately ₹{remaining:,.0f} remains after estimated expenses.")

        next_tier = {"Budget": "Standard", "Standard": "Premium"}.get(hotel_type)
        if next_tier:
            upgrade_cost = rooms * nights * (HOTEL_RATES[next_tier] - hotel_rate)
            if remaining >= upgrade_cost:
                suggestions.append(
                    f"You can afford a {next_tier} hotel (+₹{upgrade_cost:,.0f})."
                )
    else:
        suggestions.append(f"You need approximately ₹{abs(remaining):,.0f} more than your budget.")
        suggestions.append("Try cheaper transport, shared rooms or fewer paid attractions.")

    return {
        "distance_km": round(road_km, 1),
        "round_trip_km": round(round_trip_km, 1),
        "transport_mode": transport_mode,
        "hotel_type": hotel_type,
        "hotel_rate": hotel_rate,
        "rooms": rooms,
        "nights": nights,
        "details": expenses,
        "total": round(estimated_total),
        "budget": float(total_budget),
        "remaining": round(remaining),
        "per_person": round(estimated_total / travellers),
        "per_day": round(estimated_total / days),
        "suggestions": suggestions,
        "within_budget": remaining >= 0,
        "price_type": "Estimated, not live quotations",
        # Fuel information (None for bus/train/flight)
        "fuel_info": fuel_info if mode in ("car", "bike") else None,
        "fuel_required": fuel_required,
        "fuel_cost": fuel_cost,
        "fuel_type": fuel_type if mode in ("car", "bike") else None,
        "vehicle_mileage": vehicle_mileage if mode in ("car", "bike") else None,
        "vehicles": vehicles,
    }


def compare_transport_modes(total_budget, travellers, days, start_coords, destination_coords,
                            road_km, fuel_prices, current_mode, current_mileage=None):
    """
    Estimate the same trip with every transport mode (for the chart).

    Only the transport cost changes - hotel tier, food etc. stay exactly as in
    the current plan - so the comparison is apples-to-apples.
    """

    current = estimate_trip_budget(
        total_budget, travellers, days, current_mode,
        start_coords, destination_coords,
        journey_distance_km=road_km,
        vehicle_mileage=current_mileage,
        fuel_info=fuel_prices,
    )
    current_transport = current["details"]["Transportation"]

    rows = []

    for mode in TRANSPORT_MODES:

        mileage = None
        fuel_info = None

        if mode in ("Car", "Bike"):
            mileage = current_mileage if (mode == current_mode and current_mileage) else DEFAULT_MILEAGE[mode]
            fuel_info = fuel_prices

        plan = estimate_trip_budget(
            total_budget, travellers, days, mode,
            start_coords, destination_coords,
            journey_distance_km=road_km,
            vehicle_mileage=mileage,
            fuel_info=fuel_info,
        )

        transport = plan["details"]["Transportation"]

        rows.append({
            "mode": mode,
            "transport": transport,
            # same trip, only transport swapped (+8% emergency reserve on the difference)
            "total": round(current["total"] + (transport - current_transport) * 1.08),
            "selected": mode == current_mode,
        })

    return rows
