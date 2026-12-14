"""
AI-Based Smart Travel Planner (Karnataka)
Run with:   streamlit run app.py

How the app is organised
------------------------
1. SIDEBAR   - Demo/Live mode switch, API status, one-click preset trips.
2. TRIP FORM - inputs live inside st.form, so typing doesn't rerun the app.
3. BUILD     - build_trip() fetches everything ONCE (places, hotels,
               restaurants, distance, fuel, hospitals) and stores it in
               st.session_state["trip"]. Every API has an offline fallback.
4. WHAT-IF   - sliders/toggles only RE-CALCULATE from the stored data
               (no network calls), so they update instantly and can't fail.
5. TABS      - Itinerary + Fatigue Index, Map, Crowd Radar, Stays & Eats,
               Budget, Micro-Briefings & SOS.
"""

import re
import traceback
from urllib.parse import quote_plus

import altair as alt
import folium
import pandas as pd
import requests
import streamlit as st

# st.set_page_config must be the first Streamlit command.
st.set_page_config(
    page_title="AI Smart Travel Planner",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="auto",  # open on laptops, closed on phones
)

import ui  # noqa: E402  (imported after set_page_config on purpose)
from budget_planner import (  # noqa: E402
    FOOD_PER_DAY,
    compare_transport_modes,
    estimate_trip_budget,
    get_fuel_price,
    get_road_distance,
)
from config import HTTP_TIMEOUT, USER_AGENT, fuel_api_key, geoapify_key  # noqa: E402
from demo_data import DEMO_PRESETS, DESTINATIONS, GENERIC_TIPS  # noqa: E402
from gps_test import gps_request_html, read_coords  # noqa: E402
from network_check import connection_check_html  # noqa: E402
from insights import (  # noqa: E402
    budget_leaks,
    crowd_radar,
    network_forecast,
    network_signal,
    offline_checklist,
    trap_score,
    trip_fatigue,
    what_if_notes,
)
from itinerary import generate_itinerary  # noqa: E402
from places_finder import (  # noqa: E402
    curated_guide,
    find_destination,
    find_hotels,
    find_restaurants,
    find_tourist_places,
)
from recommender import (  # noqa: E402
    nearest_restaurant,
    recommend_dynamic_places,
    recommend_hotels,
    recommend_restaurants,
)
from safety_assistance import (  # noqa: E402
    directions_url,
    emergency_numbers,
    find_nearby_hospitals,
    nearest_city,
)


# ----------------------------------
# CONSTANTS
# ----------------------------------

INTERESTS = ["Nature", "Adventure", "Historical Places", "Beaches", "Shopping", "Mixed"]
TRANSPORT = ["Bus", "Train", "Car", "Bike", "Flight"]
PACES = ["Relaxed", "Balanced", "Packed"]

KARNATAKA_BOUNDS = {"min_lat": 11.5, "max_lat": 18.5, "min_lon": 74.0, "max_lon": 78.6}

# Categorical colours for days (fixed order, validated for colour-blind separation on white)
DAY_COLORS = ["#0D9488", "#D97706", "#2563EB", "#DB2777", "#65A30D", "#7C3AED", "#0891B2", "#B91C1C"]

FORM_DEFAULTS = {
    "f_start": "Bengaluru",
    "f_dest": "Mysuru",
    "f_budget": 15000,
    "f_people": 2,
    "f_days": 2,
    "f_interest": "Mixed",
    "f_transport": "Car",
    "f_mileage": 18.0,
    "f_fuel": "petrol",
}

WHAT_IF_DEFAULTS = {
    "wi_budget": 0,
    "wi_rain": False,
    "wi_pace": "Balanced",
    "wi_crowds": False,
    "wi_rebalance": False,
    "wi_veg": False,
}


# ----------------------------------
# SESSION STATE SET-UP
# ----------------------------------

for key, value in {**FORM_DEFAULTS, **WHAT_IF_DEFAULTS}.items():
    st.session_state.setdefault(key, value)

st.session_state.setdefault("trip", None)
st.session_state.setdefault("auto_run", False)
st.session_state.setdefault("force_demo", geoapify_key() is None)
st.session_state.setdefault("show_photos", True)
st.session_state.setdefault("editing", False)      # is the trip form open while a plan is shown?


def restore_from_url():
    """
    Rebuild the last plan from the URL (?from=..&to=..). This makes plans
    shareable AND survives the page reload that browser GPS needs.
    """

    params = st.query_params

    # Only on the very first run of a browser session (a shared link or the
    # GPS reload). Later runs must not resurrect an old plan from the URL -
    # e.g. after a form error has cleared the current trip.
    if st.session_state.get("restore_checked"):
        return

    st.session_state.restore_checked = True

    if st.session_state.trip is not None or "to" not in params:
        return

    try:
        st.session_state.f_start = params.get("from", FORM_DEFAULTS["f_start"])
        st.session_state.f_dest = params["to"]
        st.session_state.f_budget = max(1000, int(float(params.get("budget", 15000))))
        st.session_state.f_people = max(1, min(20, int(params.get("people", 2))))
        st.session_state.f_days = max(1, min(10, int(params.get("days", 2))))

        interest = params.get("interest", "Mixed")
        st.session_state.f_interest = interest if interest in INTERESTS else "Mixed"

        mode = params.get("mode", "Car")
        st.session_state.f_transport = mode if mode in TRANSPORT else "Car"

        st.session_state.f_mileage = float(params.get("mileage", 18.0))
        st.session_state.f_fuel = "diesel" if params.get("fuel") == "diesel" else "petrol"
        st.session_state.force_demo = params.get("demo", "0") == "1" or geoapify_key() is None

        st.session_state.auto_run = True

    except (TypeError, ValueError):
        pass  # bad URL -> just show the empty form


restore_from_url()


# ----------------------------------
# CALLBACKS (run before the script re-executes)
# ----------------------------------

def load_preset(name):
    preset = DEMO_PRESETS[name]

    st.session_state.f_start = preset["starting_point"]
    st.session_state.f_dest = preset["destination"]
    st.session_state.f_budget = preset["budget"]
    st.session_state.f_people = preset["people"]
    st.session_state.f_days = preset["days"]
    st.session_state.f_interest = preset["interests"]
    st.session_state.f_transport = preset["transport_mode"]
    st.session_state.f_mileage = preset["vehicle_mileage"] or 18.0
    st.session_state.f_fuel = preset["fuel_type"]
    st.session_state.auto_run = True
    st.session_state.editing = False


def toggle_editor():
    """Open/close the trip form. Opening it refills the form with the current trip."""

    st.session_state.editing = not st.session_state.editing
    trip = st.session_state.trip

    if st.session_state.editing and trip:
        inputs = trip["inputs"]
        st.session_state.f_start = inputs["starting_point"]
        st.session_state.f_dest = inputs["destination"]
        st.session_state.f_budget = inputs["budget"]
        st.session_state.f_people = inputs["people"]
        st.session_state.f_days = inputs["days"]
        st.session_state.f_interest = inputs["interests"]
        st.session_state.f_transport = inputs["transport_mode"]
        st.session_state.f_mileage = inputs["vehicle_mileage"]
        st.session_state.f_fuel = inputs["fuel_type"]


def reset_what_if():
    for key, value in WHAT_IF_DEFAULTS.items():
        st.session_state[key] = value


def set_pace(pace):
    st.session_state.wi_pace = pace


def enable_rebalance():
    st.session_state.wi_rebalance = True


def add_day():
    trip = st.session_state.trip
    if trip and trip["inputs"]["days"] < 10:
        trip["inputs"]["days"] += 1
        st.session_state.f_days = trip["inputs"]["days"]


def clear_gps():
    for key in ("sos_lat", "sos_lon"):
        if key in st.query_params:
            del st.query_params[key]


# ----------------------------------
# CACHED NETWORK HELPERS
# ----------------------------------

@st.cache_data(ttl=86400, show_spinner=False)
def get_place_image(place_name, destination):
    """Photo from Wikimedia Commons, or None. Short timeout = demo-safe."""

    try:
        response = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "format": "json",
                "generator": "search",
                "gsrnamespace": 6,
                "gsrlimit": 5,
                "gsrsearch": f"{place_name} {destination}",
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": 640,
            },
            headers={"User-Agent": USER_AGENT},
            timeout=5,
        )
        response.raise_for_status()

        pages = response.json().get("query", {}).get("pages", {})

        for page in sorted(pages.values(), key=lambda p: p.get("index", 99)):
            for info in page.get("imageinfo", []):
                url = info.get("thumburl") or info.get("url")
                if url and not url.lower().endswith((".pdf", ".svg", ".tif", ".tiff")):
                    return {
                        "url": url,
                        "license": info.get("extmetadata", {})
                        .get("LicenseShortName", {})
                        .get("value", "See source"),
                        "source": info.get("descriptionurl", ""),
                    }

    except (requests.RequestException, ValueError, AttributeError):
        return None

    return None


@st.cache_data(ttl=86400, show_spinner=False)
def get_route_geometry(points):
    """Road-following line through points [(lat, lon), ...] via OSRM, or None."""

    if len(points) < 2:
        return None

    try:
        coords = ";".join(f"{lon},{lat}" for lat, lon in points)
        response = requests.get(
            f"https://router.project-osrm.org/route/v1/driving/{coords}",
            params={"overview": "full", "geometries": "geojson"},
            timeout=HTTP_TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()

        if data.get("code") != "Ok":
            return None

        return [[lat, lon] for lon, lat in data["routes"][0]["geometry"]["coordinates"]]

    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def cached_hospitals(lat, lon, use_live):
    return find_nearby_hospitals(lat, lon, use_live=use_live)


# ----------------------------------
# BUILD A TRIP (the only place that talks to the internet)
# ----------------------------------

def in_karnataka(info):
    return (
        KARNATAKA_BOUNDS["min_lat"] <= info["lat"] <= KARNATAKA_BOUNDS["max_lat"]
        and KARNATAKA_BOUNDS["min_lon"] <= info["lon"] <= KARNATAKA_BOUNDS["max_lon"]
    )


def build_trip(inputs, use_live):
    """Return (trip_dict, None) on success or (None, error_message)."""

    start, dest = inputs["starting_point"].strip(), inputs["destination"].strip()

    if not start or not dest:
        return None, "Please enter both a starting location and a destination."

    if start.lower() == dest.lower():
        return None, "Starting location and destination cannot be the same."

    known = ", ".join(sorted(DESTINATIONS))

    start_info = find_destination(start, use_live)
    dest_info = find_destination(dest, use_live)

    if not start_info:
        return None, f"Couldn't find '{start}'. Try a Karnataka city like Bengaluru, Mysuru or Mangaluru."
    if not dest_info:
        return None, f"Couldn't find '{dest}'. Offline guides are available for: {known}."
    if start_info["name"].strip().lower() == dest_info["name"].strip().lower():
        return None, f"'{start}' and '{dest}' are the same place - pick a different destination."
    if not in_karnataka(start_info):
        return None, f"'{start}' is outside Karnataka. This planner covers Karnataka trips only."
    if not in_karnataka(dest_info):
        return None, f"'{dest}' is outside Karnataka. This planner covers Karnataka trips only."

    notes = []

    places, places_source = find_tourist_places(dest_info, use_live)

    if not places:
        return None, (
            f"No attractions found for {dest_info['name']}"
            + ("" if use_live and geoapify_key() else f" offline. Offline guides exist for: {known}.")
        )

    recommendations = recommend_dynamic_places(places, inputs["interests"], dest_info["name"])

    # Too few matches for this interest? Top up with the best all-round places
    # so no day is left empty.
    needed = inputs["days"] * 2
    if len(recommendations) < needed and inputs["interests"] != "Mixed":
        notes.append(
            f"Only {len(recommendations)} strong '{inputs['interests']}' match(es) in "
            f"{dest_info['name']} - topped up with the best all-round places."
        )
        mixed = recommend_dynamic_places(places, "Mixed", dest_info["name"])
        if not mixed.empty:
            if not recommendations.empty:
                mixed = mixed[~mixed["name"].isin(recommendations["name"])]
            recommendations = pd.concat([recommendations, mixed], ignore_index=True)

    if recommendations.empty:
        recommendations = pd.DataFrame(places).assign(score=50.0, matched_interests="")

    road_km, distance_source = get_road_distance(
        (start_info["lat"], start_info["lon"]),
        (dest_info["lat"], dest_info["lon"]),
        use_live,
    )

    fuel_info = get_fuel_price(inputs["fuel_type"], use_live)
    hotels, hotels_source = find_hotels(dest_info, use_live)
    restaurants, restaurants_source = find_restaurants(dest_info, use_live)
    hospitals, hospitals_source = find_nearby_hospitals(dest_info["lat"], dest_info["lon"], use_live=use_live)

    sources = {
        "Places": places_source,
        "Hotels": hotels_source,
        "Restaurants": restaurants_source,
        "Distance": distance_source,
        "Fuel price": fuel_info["source"],
        "Hospitals": hospitals_source,
    }

    return {
        "inputs": dict(inputs),
        "start": start_info,
        "dest": dest_info,
        "places": places,
        "recommendations": recommendations,
        "road_km": road_km,
        "fuel_info": fuel_info,
        "hotels": hotels,
        "restaurants": restaurants,
        "hospitals": hospitals,
        "guide": curated_guide(dest_info["name"]),
        "sources": sources,
        "notes": notes,
        "use_live": use_live,
    }, None


def overall_mode(sources):
    values = set(sources.values())
    if values == {"live"}:
        return "live"
    if "live" in values:
        return "hybrid"
    return "demo"


# ----------------------------------
# CHART HELPERS (Altair, light editorial theme)
# ----------------------------------

AXIS_TEXT = ui.MUTED
GRID = ui.LINE

# Display names for fatigue levels (the logic in insights.py is unchanged)
PACE_LABEL = {"Easy": "Light", "Moderate": "Moderate", "Overpacked": "High"}


def style_chart(chart, height=alt.Step(40)):
    """height=alt.Step(n) gives every bar row n pixels, so bars never overlap."""
    return (
        chart.properties(height=height, background="transparent")
        .configure_view(strokeWidth=0)
        .configure(font="-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Inter, sans-serif")
        .configure_axis(labelColor=AXIS_TEXT, titleColor=ui.FAINT, gridColor=GRID, domainColor=GRID,
                        tickColor=GRID, labelFontSize=12, labelLimit=200, titleFontSize=11, titleFontWeight=500)
        .configure_legend(labelColor=AXIS_TEXT, titleColor=ui.FAINT, orient="top", symbolType="circle")
    )


def fatigue_chart(fatigue):
    data = pd.DataFrame([
        {
            "Day": f"Day {d['day']}",
            "Score": d["score"],
            "Pace": PACE_LABEL[d["level"]],
            "Label": f"{d['score']}  {PACE_LABEL[d['level']]}",
            "Walk (km)": d["walk_km"],
            "Stops": d["stops"],
        }
        for d in fatigue["days"]
    ])

    color = alt.Color(
        "Pace:N",
        scale=alt.Scale(domain=["Light", "Moderate", "High"], range=[ui.TEAL, ui.AMBER, ui.RED]),
        legend=None,  # each bar is already labelled "48 Moderate", so no legend is needed
    )

    bars = alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=20).encode(
        y=alt.Y("Day:N", title=None, sort=None),
        x=alt.X("Score:Q", scale=alt.Scale(domain=[0, 100]), title="Fatigue index, 0-100",
                axis=alt.Axis(values=[0, 25, 50, 70, 100], grid=True)),
        color=color,
        tooltip=["Day", "Score", "Pace", "Walk (km)", "Stops"],
    )

    labels = bars.mark_text(align="left", dx=8, fontWeight=600, fontSize=12).encode(
        text="Label:N", color=alt.value(ui.INK)
    )

    threshold = alt.Chart(pd.DataFrame({"x": [70]})).mark_rule(
        strokeDash=[3, 4], color=ui.FAINT
    ).encode(x="x:Q")

    return style_chart(bars + labels + threshold, height=alt.Step(36))


def expense_chart(details):
    data = (
        pd.DataFrame({"Category": list(details), "Amount": list(details.values())})
        .sort_values("Amount", ascending=False)
    )
    data["Label"] = data["Amount"].map(lambda v: f"₹{v:,.0f}")

    bars = alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=18, color=ui.TEAL).encode(
        y=alt.Y("Category:N", sort="-x", title=None),
        x=alt.X("Amount:Q", title="Rupees"),
        tooltip=["Category", alt.Tooltip("Amount:Q", format=",.0f")],
    )
    labels = bars.mark_text(align="left", dx=6, fontSize=12).encode(
        text="Label:N", color=alt.value(ui.INK)
    )

    return style_chart(bars + labels, height=alt.Step(32))


def mode_chart(rows, budget):
    data = pd.DataFrame(rows)
    data["Choice"] = data["selected"].map({True: "Your choice", False: "Alternative"})
    data["Label"] = data["total"].map(lambda v: f"₹{v:,.0f}")

    bars = alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=18).encode(
        y=alt.Y("mode:N", sort=alt.EncodingSortField(field="total", order="ascending"), title=None),
        x=alt.X("total:Q", title="Total trip cost, rupees"),
        color=alt.Color(
            "Choice:N",
            scale=alt.Scale(domain=["Your choice", "Alternative"], range=[ui.TEAL, "#CBD5E1"]),
            legend=alt.Legend(title=None),
        ),
        tooltip=[
            alt.Tooltip("mode:N", title="Mode"),
            alt.Tooltip("transport:Q", title="Transport ₹", format=",.0f"),
            alt.Tooltip("total:Q", title="Trip total ₹", format=",.0f"),
        ],
    )
    labels = bars.mark_text(align="left", dx=6, fontSize=12).encode(
        text="Label:N", color=alt.value(ui.INK)
    )
    rule = alt.Chart(pd.DataFrame({"x": [budget]})).mark_rule(
        strokeDash=[3, 4], color=ui.AMBER, strokeWidth=1.5
    ).encode(x="x:Q", tooltip=[alt.Tooltip("x:Q", title="Your budget ₹", format=",.0f")])

    return style_chart(bars + labels + rule, height=alt.Step(32))


# ----------------------------------
# MAP
# ----------------------------------

CHART_BUILDERS = {"fatigue": fatigue_chart, "expense": expense_chart, "modes": mode_chart}


@st.cache_data(show_spinner=False, max_entries=64)
def chart_spec(name, *args):
    """
    Build a chart once per unique input and remember its finished spec.
    Altair spends ~0.1 s validating every chart, so caching keeps clicks snappy.
    """
    return CHART_BUILDERS[name](*args).to_dict()


def show_chart(name, *args):
    st.vega_lite_chart(chart_spec(name, *args), width="stretch")


def build_map(itinerary, hotels, restaurants, dest, use_live):

    # OpenStreetMap tiles need no API key; a light desaturation keeps the
    # route colours readable on top of the base map.
    tourist_map = folium.Map(location=[dest["lat"], dest["lon"]], zoom_start=12, tiles="OpenStreetMap")
    tourist_map.get_root().header.add_child(folium.Element(
        "<style>.leaflet-tile-pane{filter:saturate(.55) brightness(1.04);}"
        ".leaflet-container{font-family:Inter,system-ui,sans-serif;}</style>"
    ))

    all_points = []

    for day in itinerary:
        color = DAY_COLORS[(day["day"] - 1) % len(DAY_COLORS)]
        points = []

        for number, activity in enumerate(day["activities"], start=1):
            try:
                lat, lon = float(activity["lat"]), float(activity["lon"])
            except (TypeError, ValueError):
                continue

            points.append((lat, lon))

            folium.Marker(
                [lat, lon],
                tooltip=ui.esc(f"Day {day['day']} · {number}. {activity['place']}"),
                popup=folium.Popup(
                    f"<b>{ui.esc(activity['place'])}</b><br>{ui.esc(activity['time'])} · "
                    f"{ui.esc(activity['duration'])}<br>Signal: {network_signal(activity)['label']}",
                    max_width=240,
                ),
                icon=folium.DivIcon(
                    html=(
                        f'<div style="background:{color};color:#fff;width:26px;height:26px;'
                        f'border-radius:50%;display:flex;align-items:center;justify-content:center;'
                        f'font:700 12px Inter,system-ui,sans-serif;border:2px solid #fff;'
                        f'box-shadow:0 1px 4px rgba(15,23,42,.35);">{number}</div>'
                    ),
                    icon_size=(26, 26),
                    icon_anchor=(13, 13),
                ),
            ).add_to(tourist_map)

        if len(points) >= 2:
            geometry = get_route_geometry(tuple(points)) if use_live else None
            folium.PolyLine(
                geometry or points,
                color=color,
                weight=4,
                opacity=0.85,
                dash_array=None if geometry else "6 8",
                tooltip=f"Day {day['day']} route" + ("" if geometry else " (straight-line)"),
            ).add_to(tourist_map)

        all_points.extend(points)

    for hotel in hotels:
        folium.Marker(
            [hotel["lat"], hotel["lon"]],
            tooltip=ui.esc(f"Stay: {hotel['name']} ({hotel['tier']})"),
            icon=folium.Icon(color="darkgreen", icon="home"),
        ).add_to(tourist_map)

    for restaurant in restaurants:
        folium.CircleMarker(
            [restaurant["lat"], restaurant["lon"]],
            radius=6,
            color="#ffffff",
            weight=2,
            fill=True,
            fill_color=ui.AMBER,
            fill_opacity=1,
            tooltip=ui.esc(f"Eat: {restaurant['name']} - {restaurant['must_try']}"),
        ).add_to(tourist_map)

    if len(all_points) >= 2:
        tourist_map.fit_bounds(all_points, padding=(30, 30))

    return tourist_map


# ----------------------------------
# SMALL RENDER HELPERS
# ----------------------------------

def safe_section(render, *args):
    """Run one tab's code; if it crashes, show a friendly message, not a red stack trace."""

    try:
        render(*args)
    except Exception:  # noqa: BLE001 - last line of defence for the live demo
        st.warning(
            "This section hit an unexpected problem. Switch on **Demo mode** in the "
            "sidebar for guaranteed offline data."
        )
        with st.expander("Technical details"):
            st.code(traceback.format_exc())


def maps_search_url(*parts):
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(", ".join(map(str, parts)))


def source_summary(sources):
    """Short, human status line: which data is offline/estimated."""

    offline = [name.lower() for name, source in sources.items() if source == "demo"]
    estimated = [name.lower() for name, source in sources.items() if source == "estimate"]

    parts = []
    if offline:
        parts.append("curated guide for " + ", ".join(offline))
    if estimated:
        parts.append("estimated " + " and ".join(estimated))
    if not parts:
        return "all sources responding"
    return "; ".join(parts)


def money(value):
    return f"₹{value:,.0f}"


# ----------------------------------
# SIDEBAR
# ----------------------------------

with st.sidebar:
    st.markdown('<div class="brand">Smart <span>Travel</span> Planner</div>', unsafe_allow_html=True)
    st.caption("Karnataka edition")

    ui.sidebar_title("Demo trips")

    for preset_name, preset in DEMO_PRESETS.items():
        st.button(
            preset_name,
            key=f"preset_{preset_name}",
            on_click=load_preset,
            args=(preset_name,),
            width="stretch",
            help=preset["pitch"],
        )
        st.markdown(
            f'<div class="preset-pitch">{ui.esc(preset["starting_point"])} to '
            f'{ui.esc(preset["destination"])} · {preset["days"]} days · {ui.esc(preset["interests"])}</div>',
            unsafe_allow_html=True,
        )

    if st.session_state.trip is not None:
        st.caption("Your plan is saved in the page URL - copy it to share.")

    ui.sidebar_title("Trip controls")

    st.toggle(
        "Demo mode (offline-safe)",
        key="force_demo",
        help="Uses curated offline data only. Turn on before presenting if Wi-Fi is unreliable.",
    )
    st.toggle(
        "Load place photos",
        key="show_photos",
        help="Fetches photos from Wikimedia Commons (needs internet; skipped in Demo mode).",
    )

    st.write("")

    with st.expander("Data & API status"):
        st.markdown(
            f"**Geoapify** - places, hotels, routes: {'connected' if geoapify_key() else 'no key'}  \n"
            f"**APIMitra** - live fuel price: {'connected' if fuel_api_key() else 'no key'}  \n"
            "**OSRM / Wikimedia** - routing and photos: no key needed"
        )
        if not geoapify_key():
            st.caption("Without a Geoapify key the app runs on curated offline data. "
                       "To go live, add this line to `.streamlit/secrets.toml` (on your computer) "
                       "or to **Settings → Secrets** (on Streamlit Cloud), then reboot the app:")
            st.code('GEOAPIFY_API_KEY = "your-key-here"', language="toml")

        if st.session_state.trip:
            st.markdown("**Current trip sources**")
            st.markdown("  \n".join(
                f"{name}: {'live' if source == 'live' else source if source == 'estimate' else 'offline guide'}"
                for name, source in st.session_state.trip["sources"].items()
            ))

        st.caption("Offline guides: " + ", ".join(sorted(DESTINATIONS)))


# ----------------------------------
# HEADER
# ----------------------------------

ui.inject_css()

ui.masthead(
    "Karnataka travel planner",
    "Plan trips that actually work.",
    "Itineraries built around pacing, crowds, budget and safety - not just a list of places to see.",
    compact=st.session_state.trip is not None,
    highlight="actually work.",
)

# Once a plan exists, the trip itself becomes the header, and the form
# folds away behind an "Edit trip" button so the results come first.
current_trip = st.session_state.trip

if current_trip is not None:
    current_inputs = current_trip["inputs"]
    shown_budget = round(current_inputs["budget"] * (1 + st.session_state.wi_budget / 100))

    hero_image = None
    if st.session_state.show_photos and current_trip["use_live"]:
        hero_image = get_place_image(current_trip["dest"]["name"], current_trip["dest"]["name"])

    ui.hero(
        current_trip["start"]["name"],
        current_trip["dest"]["name"],
        [
            f"{current_inputs['days']} day{'s' if current_inputs['days'] != 1 else ''}",
            f"{current_inputs['people']} traveller{'s' if current_inputs['people'] != 1 else ''}",
            current_inputs["interests"],
            current_inputs["transport_mode"],
            f"Budget {money(shown_budget)}",
        ],
        (current_trip["guide"] or {}).get("tagline", ""),
        image=hero_image,
    )

    status_col, button_col = st.columns([5, 1], vertical_alignment="center")
    with status_col:
        ui.status_bar(
            overall_mode(current_trip["sources"]),
            source_summary(current_trip["sources"]),
        )
    with button_col:
        st.button(
            "Close editor" if st.session_state.editing else "Edit trip",
            on_click=toggle_editor,
            width="stretch",
            key="edit_trip_button",
        )


# ----------------------------------
# TRIP FORM
# ----------------------------------

submitted = False
show_form = current_trip is None or st.session_state.editing

if show_form:
    with st.form("trip_form", border=True):

        ui.section(
            "Edit your trip" if current_trip else "Plan a trip",
            "Change any detail and generate again." if current_trip
            else "Choose a demo trip in the sidebar, or enter your own details.",
        )

        col1, col2, col3 = st.columns(3, gap="medium")

        with col1:
            st.text_input("Starting location", key="f_start", placeholder="e.g. Bengaluru")
            st.text_input("Destination", key="f_dest", placeholder="e.g. Mysuru, Hampi, Coorg, Gokarna")
            st.number_input("Total budget (₹)", min_value=1000, max_value=1_000_000, step=500, key="f_budget")

        with col2:
            st.number_input("Travellers", min_value=1, max_value=20, step=1, key="f_people")
            st.number_input("Days", min_value=1, max_value=10, step=1, key="f_days")
            st.selectbox("Travel interest", INTERESTS, key="f_interest")

        with col3:
            st.selectbox("Transport", TRANSPORT, key="f_transport")
            st.number_input(
                "Vehicle mileage (km/l)",
                min_value=1.0, max_value=100.0, step=1.0, key="f_mileage",
                help="Used for Car and Bike trips only.",
            )
            st.selectbox("Fuel type", ["petrol", "diesel"], key="f_fuel",
                         help="Used for Car and Bike trips only.")

        submitted = st.form_submit_button("Generate Travel Plan", type="primary", width="stretch")


if submitted or st.session_state.auto_run:

    st.session_state.auto_run = False

    inputs = {
        "starting_point": st.session_state.f_start,
        "destination": st.session_state.f_dest,
        "budget": int(st.session_state.f_budget),
        "people": int(st.session_state.f_people),
        "days": int(st.session_state.f_days),
        "interests": st.session_state.f_interest,
        "transport_mode": st.session_state.f_transport,
        "vehicle_mileage": float(st.session_state.f_mileage),
        "fuel_type": st.session_state.f_fuel,
    }

    use_live = not st.session_state.force_demo

    with st.spinner("Finding places, stays, food and routes..."):
        try:
            trip, error = build_trip(inputs, use_live)
        except Exception:  # noqa: BLE001
            trip, error = None, "Unexpected error while planning. Switch on Demo mode and try again."

        # Live mode failed completely? Retry once with offline data.
        if trip is None and use_live and error and "outside Karnataka" not in error:
            fallback_trip, _ = build_trip(inputs, use_live=False)
            if fallback_trip:
                trip, error = fallback_trip, None
                st.session_state.pending_toast = "Live services unavailable - switched to offline data."

    if error:
        # Keep the previous plan (if any) so a typo doesn't wipe it out.
        st.error(error)
    else:
        st.session_state.trip = trip
        st.session_state.editing = False
        reset_what_if()

        # Save the plan in the URL: shareable, and survives the GPS reload.
        for key, value in {
            "from": inputs["starting_point"], "to": inputs["destination"],
            "budget": inputs["budget"], "people": inputs["people"], "days": inputs["days"],
            "interest": inputs["interests"], "mode": inputs["transport_mode"],
            "mileage": inputs["vehicle_mileage"], "fuel": inputs["fuel_type"],
            "demo": int(not trip["use_live"]),
        }.items():
            st.query_params[key] = str(value)

        # Draw the page again so the header shows the new trip and the form folds away.
        st.rerun()

if "pending_toast" in st.session_state:
    st.toast(st.session_state.pop("pending_toast"))

trip = st.session_state.trip

if trip is None:
    ui.callout("Pick a <b>demo trip</b> in the sidebar for an instant walkthrough, "
               "or fill in the form and select <b>Generate Travel Plan</b>.", "info")
    st.stop()


# ----------------------------------
# DERIVED PLAN (pure calculations - instant and offline-safe)
# What-If values are already in st.session_state, so the plan can be computed
# before the What-If widgets are drawn further down the page.
# ----------------------------------

inputs = trip["inputs"]
dest_name = trip["dest"]["name"]

effective_budget = round(inputs["budget"] * (1 + st.session_state.wi_budget / 100))
people, days = inputs["people"], inputs["days"]
center = (trip["dest"]["lat"], trip["dest"]["lon"])
start_coords = (trip["start"]["lat"], trip["start"]["lon"])

itinerary = generate_itinerary(
    trip["recommendations"],
    days,
    pace=st.session_state.wi_pace,
    rainy=st.session_state.wi_rain,
    avoid_crowds=st.session_state.wi_crowds,
    rebalance=st.session_state.wi_rebalance,
)

dropped = []
if st.session_state.wi_rain:
    dry = generate_itinerary(trip["recommendations"], days, pace=st.session_state.wi_pace)
    wet_names = {a["place"] for d in itinerary for a in d["activities"]}
    dropped = [a["place"] for d in dry for a in d["activities"] if a["place"] not in wet_names]

budget_plan = estimate_trip_budget(
    total_budget=effective_budget,
    travellers=people,
    days=days,
    transport_mode=inputs["transport_mode"],
    start_coords=start_coords,
    destination_coords=center,
    journey_distance_km=trip["road_km"],
    vehicle_mileage=inputs["vehicle_mileage"],
    fuel_type=inputs["fuel_type"],
    fuel_info=trip["fuel_info"],
)

modes = compare_transport_modes(
    effective_budget, people, days, start_coords, center,
    trip["road_km"], trip["fuel_info"], inputs["transport_mode"], inputs["vehicle_mileage"],
)

fatigue = trip_fatigue(itinerary)
radar = crowd_radar(itinerary, trip["places"])
trap = trap_score(radar)
clashes = sum(1 for row in radar if row["Status"] == "Peak clash")
network = network_forecast(itinerary)

scheduled_places = [a for d in itinerary for a in d["activities"]]
hotel_picks = recommend_hotels(trip["hotels"], budget_plan["hotel_type"], center)
food_budget_for_two = FOOD_PER_DAY * (1 + st.session_state.wi_budget / 100)
restaurant_picks = recommend_restaurants(
    trip["restaurants"], food_budget_for_two, st.session_state.wi_veg, center, limit=6
)
leaks = budget_leaks(
    budget_plan, modes,
    [{"name": a["place"], **a} for a in scheduled_places],
    people,
)
notes = what_if_notes(
    st.session_state.wi_budget, st.session_state.wi_rain, st.session_state.wi_pace,
    st.session_state.wi_crowds, dropped,
)
if st.session_state.wi_rebalance:
    notes.append("Auto-rebalance on: hard stops moved off your most tiring day.")

guide = trip["guide"] or {}
peak_day = fatigue["peak_day"]
fatigue_status = peak_day["status"] if peak_day else "good"
trap_status = "good" if trap < 40 else ("warning" if trap < 65 else "critical")
money_status = "good" if budget_plan["within_budget"] else "critical"


# ----------------------------------
# KPI WIDGETS (the hero banner and status line are drawn at the top, next to Edit trip)
# ----------------------------------

for note in trip["notes"]:
    ui.callout(ui.esc(note), "info")

ui.kpi_strip([
    (
        "Budget",
        f"{money(budget_plan['remaining'])} left" if budget_plan["within_budget"]
        else f"{money(abs(budget_plan['remaining']))} over",
        f"{money(budget_plan['total'])} of {money(effective_budget)}",
        money_status,
        "wallet",
    ),
    (
        "Pace",
        f"Day {peak_day['day']}: {PACE_LABEL[peak_day['level']]}" if peak_day else "-",
        f"Average fatigue {fatigue['average']}/100",
        fatigue_status,
        "pulse",
    ),
    ("Crowds", f"{trap}/100", f"{clashes} peak-hour clash{'es' if clashes != 1 else ''}", trap_status, "people"),
    (
        "Distance",
        f"{budget_plan['distance_km']:,.0f} km",
        "One-way, " + ("live route" if trip["sources"]["Distance"] == "live" else "estimated"),
        None,
        "route",
    ),
    ("Stay", budget_plan["hotel_type"], f"{money(budget_plan['hotel_rate'])} per room-night", None, "bed"),
    (
        "Signal",
        f"{network['weak_total']} dead zone{'s' if network['weak_total'] != 1 else ''}"
        if network["weak_total"] else ("Patchy" if network["patchy_total"] else "Good"),
        f"Worst on Day {network['worst_day']['day']}" if network["worst_day"]
        else f"{network['patchy_total']} patchy stop{'s' if network['patchy_total'] != 1 else ''}",
        "critical" if network["weak_total"] else ("warning" if network["patchy_total"] else "good"),
        "signal",
    ),
])

st.write("")


# ----------------------------------
# WHAT-IF PIVOT CONTROLS
# ----------------------------------

with st.container(border=True, key="whatif_card"):
    ui.section("What if…", "Change the scenario. Every tab below recalculates instantly.")

    w1, w2, w3, w4 = st.columns([1.25, 1.55, 1.05, 1.15], gap="medium")
    with w1:
        st.slider("Budget adjustment (%)", -50, 50, step=10, key="wi_budget",
                  help="Squeeze or boost the budget to see hotels and costs change.")
    with w2:
        st.radio("Pace", PACES, horizontal=True, key="wi_pace",
                 help="Relaxed = 2 stops a day, Balanced = 3, Packed = 4.")
    with w3:
        st.toggle("Rain forecast", key="wi_rain")
        st.toggle("Avoid crowds", key="wi_crowds")
    with w4:
        st.toggle("Auto-rebalance days", key="wi_rebalance")
        st.toggle("Vegetarian only", key="wi_veg")

    if notes:
        st.markdown(
            '<div class="scenario"><b>Scenario:</b> ' + " &nbsp;·&nbsp; ".join(ui.esc(n) for n in notes) + "</div>",
            unsafe_allow_html=True,
        )

st.write("")


# ----------------------------------
# TABS
# ----------------------------------

tabs = st.tabs([
    "Itinerary",
    "Map",
    "Crowd Radar",
    "Stays & Eats",
    "Budget",
    "Briefings & SOS",
])


def render_itinerary():
    ui.section("Pacing", "How demanding each day is: time on your feet, walking, midday heat and transit.")

    if fatigue["days"]:
        show_chart("fatigue", fatigue)
        st.caption("Dotted line at 70 marks an overpacked day.")

    if fatigue["overpacked"]:
        worst = fatigue["overpacked"][0]
        reasons = "; ".join(worst["reasons"]) or "too many demanding stops"
        ui.callout(
            f"<b>Day {worst['day']} is overpacked ({worst['score']}/100).</b> {ui.esc(reasons)}. "
            "Try one of these fixes:",
            "warning",
        )

        b1, b2, b3 = st.columns(3)
        b1.button("Auto-rebalance days", on_click=enable_rebalance, width="stretch",
                  disabled=st.session_state.wi_rebalance)
        b2.button("Switch to relaxed pace", on_click=set_pace, args=("Relaxed",), width="stretch",
                  disabled=st.session_state.wi_pace == "Relaxed")
        b3.button("Add a day", on_click=add_day, width="stretch", disabled=days >= 10)
    elif fatigue["days"]:
        ui.callout("<b>Pacing looks healthy.</b> No overpacked days.", "good")

    if network["worst_day"]:
        worst = network["worst_day"]
        ui.callout(
            f"<b>Low network on Day {worst['day']}:</b> {ui.esc(', '.join(worst['weak']))} "
            f"{'has' if len(worst['weak']) == 1 else 'have'} little or no mobile signal. "
            "Download offline maps and tickets before you set out. "
            "See Briefings for the full connectivity plan.",
            "warning",
        )

    for day in itinerary:
        day_score = next(d for d in fatigue["days"] if d["day"] == day["day"])
        day_net = next(d for d in network["days"] if d["day"] == day["day"])
        color = DAY_COLORS[(day["day"] - 1) % len(DAY_COLORS)]
        activities = day["activities"]

        low_count = len(day_net["weak"]) + len(day_net["patchy"])
        subtitle = (
            f"{activities[0]['time']} - {activities[-1]['end_time']} · "
            f"{len(activities)} stop{'s' if len(activities) != 1 else ''}"
            if activities else "Free day"
        )
        ui.day_card(day["day"], color, subtitle, [
            ("Pace", f"{PACE_LABEL[day_score['level']]} · {day_score['score']}", day_score["status"]),
            ("Walking", f"{day_score['walk_km']} km", None),
            ("Transit", f"{day_score['travel_minutes']} min", None),
            ("Signal", f"{low_count} low" if low_count else "Good", day_net["status"]),
        ])

        if not activities:
            ui.callout("Free day. Explore at your own pace, or choose a busier pace to add places.", "info")
            continue

        items = []  # timeline pieces for this day, drawn in one block
        for activity in activities:

            if activity["after_lunch"]:
                lunch = nearest_restaurant(
                    trip["restaurants"], activity["lat"], activity["lon"], st.session_state.wi_veg
                )
                lunch_text = (
                    f"<b>{ui.esc(lunch['name'])}</b> nearby, try the {ui.esc(lunch['must_try'].lower())}"
                    if lunch else "grab a local meals plate nearby"
                )
                items.append(f'<div class="tl-gap">12:30 PM &nbsp;Lunch break &nbsp;·&nbsp; {lunch_text}</div>')
            elif activity["travel_minutes"]:
                items.append(f'<div class="tl-gap">{activity["travel_minutes"]} min to the next stop</div>')

            facts = [
                "Indoor" if activity["indoor"] else "Outdoor",
                f"Effort {int(round(float(activity['effort'])))}/5",
                f"Crowds {int(activity['crowd'])}/5",
                activity["duration"],
            ]
            if activity.get("entry_fee"):
                facts.append(f"₹{int(activity['entry_fee'])} entry")
            signal = network_signal(activity)
            facts.append(f"Signal {signal['label'].lower()}")
            signal_html = (
                f'<div class="tip net-{signal["status"]}">{ui.dot(signal["status"])}'
                f'<b>Network: {signal["label"]}</b> &nbsp;{ui.esc(signal["note"])}</div>'
                if signal["signal"] < 3 else ""
            )

            image = None
            if st.session_state.show_photos and trip["use_live"]:
                image = get_place_image(activity["place"], dest_name)
            photo_html = (
                f'<div class="photo"><img src="{ui.esc(image["url"])}" alt="{ui.esc(activity["place"])}" '
                f'loading="lazy"><small>Photo: {ui.esc(image["license"])}</small></div>'
                if image else ""
            )

            items.append(
                f'<div class="tl-item"><div class="card">'
                f'<div class="stop{" has-photo" if image else ""}"><div class="time">{ui.esc(activity["time"])}'
                f'<small>until {ui.esc(activity["end_time"])}</small></div><div>'
                f'<div class="title" style="font-size:1.05rem;font-weight:700">{ui.esc(activity["place"])}</div>'
                f'<div class="tag">{ui.tag_line(*facts)}</div>'
                f'<div class="note">{ui.esc(activity["description"])}</div>'
                f'<div class="tip"><b>Local tip</b> &nbsp;{ui.esc(activity["smart_tip"])}</div>'
                f'{signal_html}'
                f'</div>{photo_html}</div></div></div>'
            )

        ui.timeline(color, items)


def stable_map_html(folium_map):
    """
    Folium gives every map element a new random id each time, so the browser
    thinks the map changed and reloads it on every click. Swapping the random
    ids for numbered ones means an unchanged map gives exactly the same HTML,
    and Streamlit leaves the loaded map alone.
    """

    ids = {}
    html_text = folium_map.get_root().render()
    return re.sub(r"[0-9a-f]{32}", lambda m: ids.setdefault(m.group(0), f"{len(ids):032x}"), html_text)


def render_map():
    ui.section("Map", "Numbered stops for each day, with recommended stays and places to eat.")

    ui.legend(
        [(DAY_COLORS[(d["day"] - 1) % len(DAY_COLORS)], f"Day {d['day']}") for d in itinerary]
        + [("#2E7D32", "Stays"), (ui.AMBER, "Food")]
    )

    tourist_map = build_map(itinerary, hotel_picks["best"], restaurant_picks, trip["dest"], trip["use_live"])
    st.iframe(stable_map_html(tourist_map), height=540)

    st.caption("Map tiles load from the internet. Dashed lines are straight-line links; "
               "road routes appear in live mode.")

    with st.expander("Stop coordinates (works offline)"):
        st.dataframe(
            pd.DataFrame([
                {"Day": d["day"], "Time": a["time"], "Place": a["place"], "Lat": a["lat"], "Lon": a["lon"]}
                for d in itinerary for a in d["activities"]
            ]),
            hide_index=True,
            width="stretch",
        )


STATUS_TEXT_COLOR = {"Peak clash": ui.RED, "Busy": ui.AMBER, "Good timing": ui.TEAL}


def render_radar():
    ui.section(
        "Crowd Radar",
        "Your arrival time at each stop compared with its peak-crowd window, with better times to go.",
    )

    ui.kpi_strip([
        ("Tourist-trap score", f"{trap}/100", "Lower is better", trap_status, "target"),
        ("Peak clashes", clashes, "Arrivals during rush hour", "critical" if clashes else "good", "clock"),
        ("Quiet stops", sum(1 for r in radar if r["crowd_level"] <= 2), "Low-crowd places in the plan", None, "leaf"),
    ])

    if clashes and not st.session_state.wi_crowds:
        ui.callout("You'll arrive at some stops during rush hour. Turn on <b>Avoid crowds</b> "
                   "above to reschedule them automatically.", "warning")
    elif clashes:
        ui.callout("A few clashes remain even with crowd-aware ordering. See the better angles below.", "info")

    if radar:
        table = pd.DataFrame(radar).drop(columns=["crowd_level"])
        styled = table.style.map(
            lambda value: f"color: {STATUS_TEXT_COLOR.get(value, ui.INK)}; font-weight: 600",
            subset=["Status"],
        )
        st.dataframe(
            styled,
            hide_index=True,
            width="stretch",
            column_config={
                "Smarter angle": st.column_config.TextColumn(width="large"),
                "Crowd": st.column_config.TextColumn(help="●●●●● = tourist-trap level"),
            },
        )

    hot = [r for r in radar if r["crowd_level"] >= 4]
    if hot:
        ui.subhead("Better angles for the busiest stops")
        cards = []
        for row in hot:
            status_color = STATUS_TEXT_COLOR.get(row["Status"], ui.MUTED)
            body = f'<div class="tip"><b>Local tip</b> &nbsp;{ui.esc(row["Smarter angle"])}</div>'
            if row["Quiet alternative"]:
                body += (f'<div class="fine">Quieter alternative: '
                         f'<b style="color:{ui.INK}">{ui.esc(row["Quiet alternative"])}</b></div>')
            cards.append(ui.card_html(
                row["Place"],
                figure=f'<span style="color:{status_color}">{ui.esc(row["Status"])}</span>',
                tag=ui.tag_line(f"Day {row['Day']}", f"Arrive {row['Arrive']}", f"Peak {row['Peak window']}"),
                note=f"Better time: {row['Go instead at']}",
                body=body,
            ))
        ui.card_grid(cards, columns=2)


def hotel_card(hotel, label, fine_extra=""):
    """Card HTML for one hotel (shown with ui.card_grid)."""

    rating = f"{hotel['rating']} ★" if hotel.get("rating") else "Unrated"
    rooms, nights = budget_plan["rooms"], budget_plan["nights"]
    stay_cost = hotel["price"] * rooms * nights
    return ui.card_html(
        hotel["name"],
        figure=f'{money(hotel["price"])} <small>/ night</small>',
        tag=ui.tag_line(label, hotel["tier"], rating, highlight_first=True),
        note=hotel["highlight"],
        fine=f"{hotel['area']} · {rooms} room{'s' if rooms != 1 else ''} × {nights} "
             f"night{'s' if nights != 1 else ''} ≈ {money(stay_cost)}{fine_extra}",
        link=("View on map", maps_search_url(hotel["name"], dest_name)),
    )


def render_stays():
    ui.section(
        "Where to stay",
        f"The budget planner chose the {budget_plan['hotel_type']} tier for {money(effective_budget)}. "
        "Move the budget slider to see the picks change.",
    )

    best = hotel_picks["best"]
    if not best:
        ui.callout("No hotel data available for this destination.", "info")
    else:
        ui.card_grid(
            [hotel_card(hotel, "Top pick" if index == 0 else "Good option") for index, hotel in enumerate(best)],
            columns=3 if len(best) >= 3 else 2,
        )

        rooms_nights = budget_plan["rooms"] * budget_plan["nights"]
        swaps = []
        if hotel_picks["saver"]:
            saver = hotel_picks["saver"]
            saving = (budget_plan["hotel_rate"] - saver["price"]) * rooms_nights
            swaps.append(hotel_card(saver, "Saver swap", f" · saves about {money(saving)}" if saving > 0 else ""))
        if hotel_picks["splurge"]:
            splurge = hotel_picks["splurge"]
            extra = (splurge["price"] - budget_plan["hotel_rate"]) * rooms_nights
            affordable = budget_plan["remaining"] >= extra
            swaps.append(hotel_card(splurge, "Splurge",
                                    f" · +{money(extra)} " + ("(within budget)" if affordable else "(over budget)")))
        ui.card_grid(swaps, columns=2)

    ui.section("Where to eat", "Ranked by local reputation, price fit and distance - not by ad spend.")

    if not restaurant_picks:
        ui.callout("No restaurant matches. Try turning off <b>Vegetarian only</b>.", "info")
    else:
        ui.card_grid([
            ui.card_html(
                restaurant["name"],
                figure=f'{money(restaurant["price_for_two"])} <small>for two</small>',
                tag=ui.tag_line(restaurant["tag"], "Veg" if restaurant.get("veg") else "Non-veg",
                                restaurant["cuisine"], highlight_first=True),
                note=f"Must try: {restaurant['must_try']}",
                link=("View on map", maps_search_url(restaurant["name"], dest_name)),
            )
            for restaurant in restaurant_picks
        ], columns=3)


def render_budget():
    ui.section("Budget", budget_plan["price_type"] + ". Adjust with the budget slider above.")

    ui.kpi_strip([
        ("Total", money(budget_plan["total"]), f"Budget {money(effective_budget)}", money_status),
        ("Per person", money(budget_plan["per_person"]), f"{people} traveller{'s' if people != 1 else ''}", None),
        ("Per day", money(budget_plan["per_day"]), f"{days} day{'s' if days != 1 else ''}", None),
        ("Round trip", f"{budget_plan['round_trip_km']:,.0f} km", inputs["transport_mode"], None),
    ])
    st.write("")

    if budget_plan["within_budget"]:
        ui.callout(f"<b>Within budget</b> with {money(budget_plan['remaining'])} to spare.", "good")
    else:
        ui.callout(f"<b>Over budget by {money(abs(budget_plan['remaining']))}.</b> "
                   "Try the saver hotel or a cheaper transport mode.", "critical")

    left, right = st.columns(2, gap="large")
    with left:
        ui.subhead("Where the money goes")
        show_chart("expense", budget_plan["details"])
    with right:
        ui.subhead("The same trip by every transport mode")
        show_chart("modes", modes, effective_budget)
        st.caption("Dashed amber line marks your budget.")

    ui.subhead("Budget leaks")
    st.markdown(
        '<div class="card">' + ui.bullet_list(leaks + budget_plan["suggestions"]) + "</div>",
        unsafe_allow_html=True,
    )

    fuel_info = budget_plan["fuel_info"]
    if fuel_info:
        ui.subhead("Fuel")
        f1, f2, f3, f4 = st.columns(4)
        f1.metric(f"{budget_plan['fuel_type'].title()} price", f"₹{fuel_info['price']:.2f}/L")
        f2.metric("Mileage", f"{budget_plan['vehicle_mileage']:.0f} km/L")
        f3.metric("Fuel needed", f"{budget_plan['fuel_required']} L")
        f4.metric("Fuel cost", money(budget_plan["fuel_cost"]))
        st.caption(
            f"{budget_plan['vehicles']} vehicle(s) · price source: "
            + (f"live ({fuel_info['city']}, {fuel_info['updated_at'] or 'date n/a'})"
               if fuel_info["source"] == "live" else "typical Bengaluru price (offline estimate)")
        )


SOS_OPTIONS = ["Near my destination", "Device GPS", "Enter coordinates"]


def render_briefings():
    ui.section("Briefings", "The practical things you'd normally learn the hard way, on one screen.")

    tips = guide.get("tips") or GENERIC_TIPS
    hospitals = trip["hospitals"]
    nearest_hospital = (
        f"{hospitals.iloc[0]['Hospital / Clinic']} ({hospitals.iloc[0]['Distance (km)']} km from centre)"
        if not hospitals.empty else "Dial 108 for the nearest ambulance"
    )

    ground_tips = []
    if peak_day:
        ground_tips.append(f"Day {peak_day['day']} is your hardest ({peak_day['score']}/100) - "
                           "book an auto for the last stop.")
    if clashes:
        ground_tips.append(f"Start by 08:30 to avoid {clashes} rush-hour clash{'es' if clashes != 1 else ''}.")
    if st.session_state.wi_rain:
        ground_tips.append("Rain plan on: pack a poncho, quick-dry footwear and a dry bag for your phone.")
    ground_tips.append(f"Best season: {guide.get('best_season', 'October - February')}.")
    ground_tips.append("Keep ₹500-1,000 in cash for autos, temples and parking.")

    numbers = [f"{number} - {label}" for number, label in emergency_numbers()]

    ui.card_grid([
        ui.card_html("Local practicalities", kicker="Know before you go", body=ui.bullet_list(tips)),
        ui.card_html(
            "Safety & GPS readiness",
            kicker="Safety",
            body=ui.bullet_list(numbers + [
                f"Nearest hospital: {nearest_hospital}",
                "GPS works on https or localhost; the destination-based fallback is always available.",
            ]),
        ),
    ])
    ui.card_grid([
        ui.card_html("Budget leaks", kicker="Money", body=ui.bullet_list(leaks)),
        ui.card_html("On the ground", kicker="Quick tips", body=ui.bullet_list(ground_tips)),
    ])

    # ---------------- CONNECTIVITY ----------------
    st.divider()
    ui.section(
        "Connectivity",
        "Where your phone is likely to lose signal, and how to prepare. "
        "Ratings are estimates; coverage varies by operator and weather.",
    )

    st.html(connection_check_html(), unsafe_allow_javascript=True)

    ui.legend([(ui.STATUS_COLORS[s], label) for s, label in
               (("good", "Good 4G"), ("warning", "Patchy"), ("critical", "Weak / no signal"))])

    day_lines = []
    for day_net in network["days"]:
        if day_net["weak"]:
            text = f"Day {day_net['day']}: no signal at {', '.join(day_net['weak'])}"
            if day_net["patchy"]:
                text += f"; patchy at {', '.join(day_net['patchy'])}"
        elif day_net["patchy"]:
            text = f"Day {day_net['day']}: patchy at {', '.join(day_net['patchy'])}"
        else:
            text = f"Day {day_net['day']}: good coverage all day"
        day_lines.append(text)

    ui.card_grid([
        ui.card_html("Signal by day", kicker="Coverage forecast", body=ui.bullet_list(day_lines)),
        ui.card_html("Before you lose signal", kicker="Offline prep",
                     body=ui.bullet_list(offline_checklist(network, dest_name))),
    ])

    if network["rows"]:
        st.dataframe(
            pd.DataFrame(network["rows"]).drop(columns=["status"]),
            hide_index=True,
            width="stretch",
            column_config={"What to do": st.column_config.TextColumn(width="large")},
        )

    # ---------------- SOS ----------------
    st.divider()
    ui.section("Emergency: nearby hospitals", "Three ways to find your location - one of them always works.")

    gps = read_coords(st.query_params, "sos_lat", "sos_lon")

    if gps:
        st.session_state.setdefault("sos_source", SOS_OPTIONS[1])

    choice = st.radio("Locate me using", SOS_OPTIONS, horizontal=True, key="sos_source")

    point = None

    if choice == SOS_OPTIONS[0]:
        point = center
        st.caption(f"Using the centre of {dest_name}.")

    elif choice == SOS_OPTIONS[1]:
        if gps:
            point = gps
            ui.callout(f"<b>GPS location received:</b> {gps[0]:.4f}, {gps[1]:.4f} "
                       f"(near {ui.esc(nearest_city(*gps))}).", "good")
            st.button("Clear GPS location", on_click=clear_gps)
        else:
            st.html(
                gps_request_html("sos_lat", "sos_lon", "Share my live location"),
                unsafe_allow_javascript=True,
            )
            st.caption("The page reloads once with your location; your plan is restored automatically.")

    else:
        m1, m2 = st.columns(2)
        lat = m1.number_input("Latitude", value=float(center[0]), format="%.4f", key="sos_manual_lat")
        lon = m2.number_input("Longitude", value=float(center[1]), format="%.4f", key="sos_manual_lon")
        point = (lat, lon)

    if point is None:
        return

    if point == center:
        hospitals_df, source = trip["hospitals"], trip["sources"]["Hospitals"]
    else:
        with st.spinner("Searching for nearby hospitals..."):
            hospitals_df, source = cached_hospitals(point[0], point[1], trip["use_live"])

    if hospitals_df.empty:
        ui.callout("<b>No hospitals found in our data near this point.</b> "
                   "Call 108 (ambulance) or 112 now.", "critical")
        return

    st.caption(f"{len(hospitals_df)} found · source: {'live' if source == 'live' else 'offline guide'}")

    map_col, list_col = st.columns([3, 2], gap="medium")
    with map_col:
        st.map(hospitals_df, latitude="Latitude", longitude="Longitude", zoom=11, color=ui.RED)
    with list_col:
        for _, hospital in hospitals_df.head(6).iterrows():
            ui.card(
                hospital["Hospital / Clinic"],
                figure=f'{hospital["Distance (km)"]} km',
                note=hospital["Address"],
                link=("Directions", directions_url(hospital["Latitude"], hospital["Longitude"])),
            )


with tabs[0]:
    safe_section(render_itinerary)
with tabs[1]:
    safe_section(render_map)
with tabs[2]:
    safe_section(render_radar)
with tabs[3]:
    safe_section(render_stays)
with tabs[4]:
    safe_section(render_budget)
with tabs[5]:
    safe_section(render_briefings)

st.write("")
st.caption(
    "Estimates only - verify prices, timings and bookings before travel. "
    "Offline data is curated for demo purposes."
)
