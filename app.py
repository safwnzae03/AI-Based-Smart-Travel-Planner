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
    initial_sidebar_state="expanded",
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
from insights import (  # noqa: E402
    budget_leaks,
    crowd_radar,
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

# Categorical colours for days (fixed order, dark-mode steps)
DAY_COLORS = ["#338ced", "#e76624", "#00a888", "#d28e05", "#e24d8b", "#0aac23", "#9887ef", "#eb6263"]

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


def restore_from_url():
    """
    Rebuild the last plan from the URL (?from=..&to=..). This makes plans
    shareable AND survives the page reload that browser GPS needs.
    """

    params = st.query_params

    if st.session_state.trip is not None or "to" not in params or st.session_state.get("restored"):
        return

    st.session_state.restored = True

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
# CHART HELPERS (Altair, dark theme)
# ----------------------------------

TEXT = "#c9d1e0"
MUTED = "#8b93a7"
GRID = "rgba(255,255,255,0.08)"


def style_chart(chart, height=alt.Step(40)):
    """height=alt.Step(n) gives every bar row n pixels, so bars never overlap."""
    return (
        chart.properties(height=height, background="transparent")
        .configure_view(strokeWidth=0)
        .configure_axis(labelColor=TEXT, titleColor=MUTED, gridColor=GRID, domainColor=GRID,
                        tickColor=GRID, labelFontSize=12)
        .configure_legend(labelColor=TEXT, titleColor=MUTED, orient="top")
    )


def fatigue_chart(fatigue):
    data = pd.DataFrame([
        {
            "Day": f"Day {d['day']}",
            "Score": d["score"],
            "Level": d["level"],
            "Label": f"{d['score']} · {d['level']}",
            "Walk (km)": d["walk_km"],
            "Stops": d["stops"],
        }
        for d in fatigue["days"]
    ])

    color = alt.Color(
        "Level:N",
        scale=alt.Scale(
            domain=["Easy", "Moderate", "Overpacked"],
            range=[ui.STATUS_COLORS["good"], ui.STATUS_COLORS["warning"], ui.STATUS_COLORS["critical"]],
        ),
        legend=alt.Legend(title=None),
    )

    bars = alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=26).encode(
        y=alt.Y("Day:N", title=None, sort=None),
        x=alt.X("Score:Q", scale=alt.Scale(domain=[0, 100]), title="Fatigue index (0-100)"),
        color=color,
        tooltip=["Day", "Score", "Level", "Walk (km)", "Stops"],
    )

    labels = bars.mark_text(align="left", dx=6, color=TEXT, fontWeight="bold").encode(
        text="Label:N", color=alt.value(TEXT)
    )

    threshold = alt.Chart(pd.DataFrame({"x": [70]})).mark_rule(
        strokeDash=[4, 4], color=ui.STATUS_COLORS["critical"]
    ).encode(x="x:Q")

    return style_chart(bars + labels + threshold)


def expense_chart(details):
    data = (
        pd.DataFrame({"Category": list(details), "Amount": list(details.values())})
        .sort_values("Amount", ascending=False)
    )
    data["Label"] = data["Amount"].map(lambda v: f"₹{v:,.0f}")

    bars = alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=22, color="#338ced").encode(
        y=alt.Y("Category:N", sort="-x", title=None),
        x=alt.X("Amount:Q", title="₹"),
        tooltip=["Category", alt.Tooltip("Amount:Q", format=",.0f")],
    )
    labels = bars.mark_text(align="left", dx=6, color=TEXT).encode(text="Label:N")

    return style_chart(bars + labels, height=alt.Step(34))


def mode_chart(rows, budget):
    data = pd.DataFrame(rows)
    data["Choice"] = data["selected"].map({True: "Your choice", False: "Alternative"})
    data["Label"] = data["total"].map(lambda v: f"₹{v:,.0f}")

    bars = alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=22).encode(
        y=alt.Y("mode:N", sort=alt.EncodingSortField(field="total", order="ascending"), title=None),
        x=alt.X("total:Q", title="Total trip cost (₹)"),
        color=alt.Color(
            "Choice:N",
            scale=alt.Scale(domain=["Your choice", "Alternative"], range=["#338ced", "#4b5568"]),
            legend=alt.Legend(title=None),
        ),
        tooltip=[
            alt.Tooltip("mode:N", title="Mode"),
            alt.Tooltip("transport:Q", title="Transport ₹", format=",.0f"),
            alt.Tooltip("total:Q", title="Trip total ₹", format=",.0f"),
        ],
    )
    labels = bars.mark_text(align="left", dx=6, color=TEXT).encode(text="Label:N", color=alt.value(TEXT))
    rule = alt.Chart(pd.DataFrame({"x": [budget]})).mark_rule(
        strokeDash=[4, 4], color=ui.STATUS_COLORS["warning"]
    ).encode(x="x:Q", tooltip=[alt.Tooltip("x:Q", title="Your budget ₹", format=",.0f")])

    return style_chart(bars + labels + rule, height=alt.Step(34))


# ----------------------------------
# MAP
# ----------------------------------

def build_map(itinerary, hotels, restaurants, dest, use_live):

    # OpenStreetMap tiles need no API key. A CSS filter turns them into a
    # dark-mode map that matches the app theme.
    tourist_map = folium.Map(location=[dest["lat"], dest["lon"]], zoom_start=12, tiles="OpenStreetMap")
    tourist_map.get_root().header.add_child(folium.Element(
        "<style>.leaflet-tile-pane{filter:invert(1) hue-rotate(180deg) brightness(.9) contrast(.9);}</style>"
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
                    f"{ui.esc(activity['duration'])}",
                    max_width=240,
                ),
                icon=folium.DivIcon(
                    html=(
                        f'<div style="background:{color};color:#fff;width:28px;height:28px;'
                        f'border-radius:50%;display:flex;align-items:center;justify-content:center;'
                        f'font-weight:800;border:2px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.5);">'
                        f'{number}</div>'
                    ),
                    icon_size=(28, 28),
                    icon_anchor=(14, 14),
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
            tooltip=ui.esc(f"🏨 {hotel['name']} ({hotel['tier']})"),
            icon=folium.Icon(color="lightgray", icon="home"),
        ).add_to(tourist_map)

    for restaurant in restaurants:
        folium.CircleMarker(
            [restaurant["lat"], restaurant["lon"]],
            radius=6,
            color="#fbb315",
            fill=True,
            fill_opacity=0.9,
            tooltip=ui.esc(f"🍽️ {restaurant['name']} - {restaurant['must_try']}"),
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
            "This section hit an unexpected problem. Switch on **Demo Mode** in the "
            "sidebar for guaranteed offline data."
        )
        with st.expander("Technical details"):
            st.code(traceback.format_exc())


def maps_search_url(*parts):
    return "https://www.google.com/maps/search/?api=1&query=" + quote_plus(", ".join(map(str, parts)))


def source_chips(sources):
    html = ""
    for name, source in sources.items():
        icon = "🟢" if source == "live" else "🟡"
        label = "LIVE" if source == "live" else ("ESTIMATE" if source == "estimate" else "OFFLINE")
        html += f'<span class="chip">{icon} {ui.esc(name)}: {label}</span>'
    return html


# ----------------------------------
# SIDEBAR
# ----------------------------------

with st.sidebar:
    st.markdown("## ⚙️ Control Center")

    st.toggle(
        "🛡️ Demo Mode (offline-safe)",
        key="force_demo",
        help="Uses curated offline data only. Turn ON before presenting if Wi-Fi is unreliable.",
    )
    st.toggle(
        "🖼️ Load place photos",
        key="show_photos",
        help="Fetches photos from Wikimedia Commons (needs internet; skipped in Demo Mode).",
    )

    st.markdown("**API status**")
    st.markdown(
        f"{'✅' if geoapify_key() else '❌'} Geoapify (places, hotels, routes)  \n"
        f"{'✅' if fuel_api_key() else '❌'} APIMitra (live fuel price)  \n"
        "✅ OSRM routing & Wikimedia photos (no key)"
    )
    if not geoapify_key():
        st.caption("No Geoapify key found - the app runs on curated offline data. "
                   "Add keys in `.streamlit/secrets.toml` to go live.")

    st.divider()
    st.markdown("## 🎬 Demo Trips")

    for preset_name, preset in DEMO_PRESETS.items():
        st.button(
            preset_name,
            key=f"preset_{preset_name}",
            on_click=load_preset,
            args=(preset_name,),
            width="stretch",
            help=preset["pitch"],
        )

    st.caption("Offline guides: " + " · ".join(sorted(DESTINATIONS)))


# ----------------------------------
# HERO
# ----------------------------------

ui.inject_css()

ui.hero(
    "✈️ AI Smart Travel Planner",
    "Karnataka trips planned like a local: pacing, crowds, money leaks and safety - not just a list of places.",
    ["🧠 Fatigue Index", "📡 Crowd Radar", "🔀 What-If Pivots", "🏨 Stays & Eats", "🚨 SOS-ready"],
)


# ----------------------------------
# TRIP FORM
# ----------------------------------

with st.form("trip_form", border=True):

    ui.section("🌍 Plan Your Trip", "Pick a demo trip in the sidebar, or enter your own.")

    col1, col2, col3 = st.columns(3)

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
            "Vehicle mileage (km/l) - Car/Bike only",
            min_value=1.0, max_value=100.0, step=1.0, key="f_mileage",
        )
        st.selectbox("Fuel type - Car/Bike only", ["petrol", "diesel"], key="f_fuel")

    submitted = st.form_submit_button("🚀 Generate Smart Travel Plan", type="primary", width="stretch")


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

    with st.spinner("🧭 Scouting places, stays, eats and routes..."):
        try:
            trip, error = build_trip(inputs, use_live)
        except Exception:  # noqa: BLE001
            trip, error = None, "Unexpected error while planning. Switch on Demo Mode and try again."

        # Live mode failed completely? Retry once with offline data.
        if trip is None and use_live and error and "outside Karnataka" not in error:
            fallback_trip, _ = build_trip(inputs, use_live=False)
            if fallback_trip:
                trip, error = fallback_trip, None
                st.toast("Live services unavailable - switched to offline data.", icon="🛡️")

    if error:
        st.error(error)
        st.session_state.trip = None
    else:
        st.session_state.trip = trip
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


trip = st.session_state.trip

if trip is None:
    st.info("👈 Click a **Demo Trip** in the sidebar for an instant showcase, or fill the form and hit **Generate**.")
    st.stop()


# ----------------------------------
# WHAT-IF PIVOT CONTROLS
# ----------------------------------

inputs = trip["inputs"]
dest_name = trip["dest"]["name"]

status_col, share_col = st.columns([3, 1])
status_col.markdown(
    ui.mode_badge(overall_mode(trip["sources"])) + "&nbsp;&nbsp;" + source_chips(trip["sources"]),
    unsafe_allow_html=True,
)
share_col.caption("🔗 This plan is saved in the page URL - copy it to share.")

for note in trip["notes"]:
    st.info(note)

with st.container(border=True):
    ui.section("🔀 What-If Pivot Controls", "Change the scenario - every tab below updates instantly, no reload.")

    w1, w2, w3, w4 = st.columns([1.3, 1.5, 1, 1])
    w1.slider("💸 Budget squeeze / boost (%)", -50, 50, step=10, key="wi_budget")
    w2.radio("🚶 Pace", PACES, horizontal=True, key="wi_pace")
    w3.toggle("🌧️ Rain forecast", key="wi_rain")
    w3.toggle("👥 Dodge crowds", key="wi_crowds")
    w4.toggle("⚖️ Auto-rebalance days", key="wi_rebalance")
    w4.toggle("🥗 Veg-only food", key="wi_veg")


# ----------------------------------
# DERIVED PLAN (pure calculations - instant and offline-safe)
# ----------------------------------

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
clashes = sum(1 for row in radar if row["Status"].startswith("🔴"))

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
    notes.append("⚖️ Auto-rebalance on: hard stops moved off your most tiring day.")


# ----------------------------------
# TRIP HEADER + KPI STRIP
# ----------------------------------

guide = trip["guide"] or {}

st.markdown(
    f'<div class="card"><h4>🧳 {ui.esc(trip["start"]["name"])} → {ui.esc(dest_name)}</h4>'
    f'<p>{ui.esc(guide.get("tagline", "Your Karnataka getaway"))}</p>'
    f'<span class="chip">📅 {days} day(s)</span><span class="chip">👥 {people} traveller(s)</span>'
    f'<span class="chip">🎯 {ui.esc(inputs["interests"])}</span>'
    f'<span class="chip">🚘 {ui.esc(inputs["transport_mode"])}</span>'
    f'<span class="chip">💰 ₹{effective_budget:,.0f}</span></div>',
    unsafe_allow_html=True,
)

peak_day = fatigue["peak_day"]
fatigue_status = peak_day["status"] if peak_day else "good"
trap_status = "good" if trap < 40 else ("warning" if trap < 65 else "critical")
money_status = "good" if budget_plan["within_budget"] else "critical"

ui.kpi_strip([
    (
        "Trip cost", f"₹{budget_plan['total']:,.0f}",
        f"₹{budget_plan['remaining']:,.0f} left" if budget_plan["within_budget"]
        else f"₹{abs(budget_plan['remaining']):,.0f} over",
        money_status,
    ),
    (
        "Fatigue index", f"{fatigue['average']}/100",
        f"Peak: Day {peak_day['day']} {peak_day['level']}" if peak_day else "-",
        fatigue_status,
    ),
    ("Tourist-trap score", f"{trap}/100", f"{clashes} peak-hour clash(es)", trap_status),
    (
        "Road distance", f"{budget_plan['distance_km']:,.0f} km",
        "one-way · " + ("live route" if trip["sources"]["Distance"] == "live" else "estimated"),
        "info",
    ),
    ("Stay tier", budget_plan["hotel_type"], f"₹{budget_plan['hotel_rate']:,}/room/night", "info"),
])

if notes:
    st.markdown("".join(f'<span class="chip">{ui.esc(n)}</span>' for n in notes), unsafe_allow_html=True)

st.write("")


# ----------------------------------
# TABS
# ----------------------------------

tabs = st.tabs([
    "🗓️ Itinerary & Fatigue",
    "🗺️ Map",
    "📡 Crowd Radar",
    "🏨 Stays & Eats",
    "💰 Budget",
    "🧭 Briefings & SOS",
])


def render_itinerary():
    ui.section("🧠 Trip Fatigue & Pacing Index", "How hard each day really is - time on feet, walking, heat and transit.")

    if fatigue["days"]:
        st.altair_chart(fatigue_chart(fatigue), width="stretch")

    if fatigue["overpacked"]:
        worst = fatigue["overpacked"][0]
        reasons = "; ".join(worst["reasons"]) or "too many demanding stops"
        st.error(f"🚨 Day {worst['day']} is overpacked ({worst['score']}/100): {reasons}. Quick fixes:")

        b1, b2, b3 = st.columns(3)
        b1.button("⚖️ Auto-rebalance days", on_click=enable_rebalance, width="stretch",
                  disabled=st.session_state.wi_rebalance)
        b2.button("🐢 Switch to Relaxed pace", on_click=set_pace, args=("Relaxed",), width="stretch",
                  disabled=st.session_state.wi_pace == "Relaxed")
        b3.button("➕ Add a day", on_click=add_day, width="stretch", disabled=days >= 10)
    elif fatigue["days"]:
        st.success("✅ Pacing looks healthy - no overpacked days.")

    for day in itinerary:
        day_score = next(d for d in fatigue["days"] if d["day"] == day["day"])
        color = DAY_COLORS[(day["day"] - 1) % len(DAY_COLORS)]

        st.markdown(
            f'<div class="section-title" style="margin-top:18px">'
            f'<span style="color:{color}">●</span> Day {day["day"]} '
            f'<span class="chip">{ui.STATUS_ICONS[day_score["status"]]} {day_score["level"]} '
            f'· {day_score["score"]}/100</span>'
            f'<span class="chip">🚶 {day_score["walk_km"]} km</span>'
            f'<span class="chip">🚗 {day_score["travel_minutes"]} min transit</span></div>',
            unsafe_allow_html=True,
        )

        if not day["activities"]:
            st.info("Free day - explore at your own pace, or add places by choosing a busier pace.")
            continue

        for activity in day["activities"]:

            if activity["after_lunch"]:
                lunch = nearest_restaurant(
                    trip["restaurants"], activity["lat"], activity["lon"], st.session_state.wi_veg
                )
                lunch_text = (
                    f"Nearby pick: <b>{ui.esc(lunch['name'])}</b> - try the {ui.esc(lunch['must_try'])}"
                    if lunch else "Grab a local meals plate nearby."
                )
                st.markdown(
                    f'<div class="connector">🍽️ 12:30 PM · Lunch break · {lunch_text}</div>',
                    unsafe_allow_html=True,
                )
            elif activity["travel_minutes"]:
                st.markdown(
                    f'<div class="connector">↓ 🚗 ~{activity["travel_minutes"]} min to next stop</div>',
                    unsafe_allow_html=True,
                )

            crowd = int(activity["crowd"])
            tags = (
                f'<span class="chip">{"🏠 Indoor" if activity["indoor"] else "🌤️ Outdoor"}</span>'
                f'<span class="chip">💪 Effort {ui.meter(activity["effort"])}</span>'
                f'<span class="chip">👥 Crowd {ui.meter(crowd)}</span>'
                f'<span class="chip">⏱️ {ui.esc(activity["duration"])}</span>'
            )
            if activity.get("entry_fee"):
                tags += f'<span class="chip">🎟️ ₹{int(activity["entry_fee"])}</span>'

            body = (
                f'<div class="stop"><div class="time">{ui.esc(activity["time"])}</div><div>'
                f'<h4>{ui.esc(activity["place"])}</h4>'
                f'<p>{ui.esc(activity["description"])}</p>{tags}'
                f'<p class="muted" style="margin-top:6px">💡 {ui.esc(activity["smart_tip"])}</p>'
                f'</div></div>'
            )

            image = None
            if st.session_state.show_photos and trip["use_live"]:
                image = get_place_image(activity["place"], dest_name)

            if image:
                photo_col, card_col = st.columns([1, 3])
                photo_col.image(image["url"], width="stretch")
                photo_col.caption(f"Photo: {image['license']}")
                card_col.markdown(f'<div class="card card-accent" style="--accent:{color}">{body}</div>',
                                  unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="card card-accent" style="--accent:{color}">{body}</div>',
                            unsafe_allow_html=True)


def render_map():
    ui.section("🗺️ Interactive Trip Map", "Numbered stops per day, hotels (🏠) and food spots (🟡).")

    legend = "".join(
        f'<span class="chip" style="border-color:{DAY_COLORS[(d["day"] - 1) % len(DAY_COLORS)]}">'
        f'<span style="color:{DAY_COLORS[(d["day"] - 1) % len(DAY_COLORS)]}">●</span> Day {d["day"]}</span>'
        for d in itinerary
    )
    st.markdown(legend, unsafe_allow_html=True)

    tourist_map = build_map(itinerary, hotel_picks["best"], restaurant_picks, trip["dest"], trip["use_live"])
    st.iframe(tourist_map.get_root().render(), height=540)

    st.caption("Map tiles load from the internet. Dashed lines = straight-line links (road routes need Live mode).")

    with st.expander("📋 Stop coordinates (works offline)"):
        st.dataframe(
            pd.DataFrame([
                {"Day": d["day"], "Time": a["time"], "Place": a["place"], "Lat": a["lat"], "Lon": a["lon"]}
                for d in itinerary for a in d["activities"]
            ]),
            hide_index=True,
            width="stretch",
        )


def render_radar():
    ui.section(
        "📡 Crowd & Tourist-Trap Radar",
        "We compare your arrival time with each place's peak-crowd window - and suggest smarter timing.",
    )

    c1, c2, c3 = st.columns(3)
    c1.markdown(ui.kpi("Trap score", f"{trap}/100", "lower is better", trap_status), unsafe_allow_html=True)
    c2.markdown(ui.kpi("Peak clashes", clashes, "arrivals during rush hour",
                       "critical" if clashes else "good"), unsafe_allow_html=True)
    c3.markdown(
        ui.kpi("Quiet gems used", sum(1 for r in radar if r["crowd_level"] <= 2), "low-crowd stops", "info"),
        unsafe_allow_html=True,
    )

    if clashes and not st.session_state.wi_crowds:
        st.warning("You'll hit rush hour at some stops. Flip **👥 Dodge crowds** above to auto-fix the timing.")
    elif clashes:
        st.info("Some clashes remain even with crowd-smart ordering - see the smarter angles below.")

    if radar:
        st.dataframe(
            pd.DataFrame(radar).drop(columns=["crowd_level"]),
            hide_index=True,
            width="stretch",
            column_config={
                "Smarter angle": st.column_config.TextColumn(width="large"),
                "Crowd": st.column_config.TextColumn(help="●●●●● = tourist-trap level"),
            },
        )

    hot = [r for r in radar if r["crowd_level"] >= 4]
    if hot:
        st.markdown("#### 🎯 Smarter angles for the busiest spots")
        cols = st.columns(2)
        for index, row in enumerate(hot):
            alternative = (
                f"<p>🌿 Quiet alternative nearby: <b>{ui.esc(row['Quiet alternative'])}</b></p>"
                if row["Quiet alternative"] else ""
            )
            with cols[index % 2]:
                ui.card(
                    row["Place"],
                    f"<p>{row['Status']} · arriving {ui.esc(row['Arrive'])} · peak {ui.esc(row['Peak window'])}</p>"
                    f"<p>⏰ Go at <b>{ui.esc(row['Go instead at'])}</b></p>"
                    f"<p>💡 {ui.esc(row['Smarter angle'])}</p>{alternative}",
                    accent=ui.STATUS_COLORS["critical" if row["Status"].startswith("🔴") else "warning"],
                    icon="📍",
                )


def hotel_card(hotel, label, extra=""):
    rating = f"⭐ {hotel['rating']}" if hotel.get("rating") else "⭐ n/a"
    stay_cost = hotel["price"] * budget_plan["rooms"] * budget_plan["nights"]
    ui.card(
        f"{hotel['name']}",
        f'<span class="chip">{ui.esc(label)}</span><span class="chip">{ui.esc(hotel["tier"])}</span>'
        f'<span class="chip">{rating}</span>'
        f'<p>📍 {ui.esc(hotel["area"])} · ₹{hotel["price"]:,.0f}/night</p>'
        f'<p>✨ {ui.esc(hotel["highlight"])}</p>'
        f'<p class="muted">Your stay: {budget_plan["rooms"]} room(s) × {budget_plan["nights"]} night(s) '
        f'≈ ₹{stay_cost:,.0f}{ui.esc(extra)}</p>'
        f'<p><a href="{maps_search_url(hotel["name"], dest_name)}" target="_blank">View on map ↗</a></p>',
        accent="#9887ef",
        icon="🏨",
    )


def render_stays():
    ui.section(
        "🏨 Where to Stay",
        f"Budget planner picked the {budget_plan['hotel_type']} tier for ₹{effective_budget:,.0f}. "
        "Try the budget slider to see picks change.",
    )

    best = hotel_picks["best"]
    if not best:
        st.info("No hotel data available for this destination.")
    else:
        cols = st.columns(min(3, len(best)))
        for index, hotel in enumerate(best):
            with cols[index % len(cols)]:
                hotel_card(hotel, "🏆 Top pick" if index == 0 else "Good option")

        s1, s2 = st.columns(2)
        with s1:
            if hotel_picks["saver"]:
                saver = hotel_picks["saver"]
                saving = (budget_plan["hotel_rate"] - saver["price"]) * budget_plan["rooms"] * budget_plan["nights"]
                hotel_card(saver, "💸 Saver swap",
                           f" · saves ~₹{saving:,.0f}" if saving > 0 else "")
        with s2:
            if hotel_picks["splurge"]:
                splurge = hotel_picks["splurge"]
                extra = (splurge["price"] - budget_plan["hotel_rate"]) * budget_plan["rooms"] * budget_plan["nights"]
                affordable = budget_plan["remaining"] >= extra
                hotel_card(splurge, "💎 Splurge",
                           f" · +₹{extra:,.0f} " + ("(you can afford it!)" if affordable else "(over budget)"))

    ui.section("🍽️ Where to Eat", "Ranked by local fame, price fit and distance - not by ad spend.")

    if not restaurant_picks:
        st.info("No restaurant matches - try turning off Veg-only.")
    else:
        cols = st.columns(3)
        for index, restaurant in enumerate(restaurant_picks):
            with cols[index % 3]:
                veg = "🟢 Veg" if restaurant.get("veg") else "🔴 Non-veg"
                ui.card(
                    restaurant["name"],
                    f'<span class="chip">{ui.esc(restaurant["tag"])}</span><span class="chip">{veg}</span>'
                    f'<p>🍛 {ui.esc(restaurant["cuisine"])}</p>'
                    f'<p>⭐ Must-try: <b>{ui.esc(restaurant["must_try"])}</b></p>'
                    f'<p class="muted">≈ ₹{restaurant["price_for_two"]:,.0f} for two</p>'
                    f'<p><a href="{maps_search_url(restaurant["name"], dest_name)}" target="_blank">'
                    f'View on map ↗</a></p>',
                    accent="#fbb315",
                    icon="🍽️",
                )


def render_budget():
    ui.section("💰 AI Budget Planner", budget_plan["price_type"] + " - adjust with the What-If slider.")

    ui.kpi_strip([
        ("Total", f"₹{budget_plan['total']:,.0f}", f"budget ₹{effective_budget:,.0f}", money_status),
        ("Per person", f"₹{budget_plan['per_person']:,.0f}", "", None),
        ("Per day", f"₹{budget_plan['per_day']:,.0f}", "", None),
        ("Round trip", f"{budget_plan['round_trip_km']:,.0f} km", inputs["transport_mode"], "info"),
    ])
    st.write("")

    if budget_plan["within_budget"]:
        st.success(f"✅ Within budget - ₹{budget_plan['remaining']:,.0f} to spare.")
    else:
        st.error(f"🚨 Over budget by ₹{abs(budget_plan['remaining']):,.0f}. Try the saver hotel or a cheaper mode.")

    left, right = st.columns(2)
    with left:
        st.markdown("#### 📊 Where the money goes")
        st.altair_chart(expense_chart(budget_plan["details"]), width="stretch")
    with right:
        st.markdown("#### 🚦 Same trip, every transport mode")
        st.altair_chart(mode_chart(modes, effective_budget), width="stretch")
        st.caption("Dashed line = your budget.")

    st.markdown("#### 🕳️ Budget leak detector")
    for leak in leaks:
        st.markdown(f"- {leak}")

    for suggestion in budget_plan["suggestions"]:
        st.markdown(f"- 🤖 {suggestion}")

    fuel_info = budget_plan["fuel_info"]
    if fuel_info:
        st.markdown("#### ⛽ Fuel calculation")
        f1, f2, f3, f4 = st.columns(4)
        f1.metric(f"{budget_plan['fuel_type'].title()} price", f"₹{fuel_info['price']:.2f}/L")
        f2.metric("Mileage", f"{budget_plan['vehicle_mileage']:.0f} km/L")
        f3.metric("Fuel needed", f"{budget_plan['fuel_required']} L")
        f4.metric("Fuel cost", f"₹{budget_plan['fuel_cost']:,.0f}")
        st.caption(
            f"{budget_plan['vehicles']} vehicle(s) · price source: "
            + (f"live ({fuel_info['city']}, {fuel_info['updated_at'] or 'date n/a'})"
               if fuel_info["source"] == "live" else "typical Bengaluru price (offline estimate)")
        )


def render_briefings():
    ui.section("🧭 Smart Micro-Briefings", "Everything you'd normally learn the hard way, on one screen.")

    tips = guide.get("tips") or GENERIC_TIPS
    hospitals = trip["hospitals"]
    nearest_hospital = (
        f"{hospitals.iloc[0]['Hospital / Clinic']} ({hospitals.iloc[0]['Distance (km)']} km from centre)"
        if not hospitals.empty else "Dial 108 for the nearest ambulance"
    )

    ground_tips = []
    if peak_day:
        ground_tips.append(f"Day {peak_day['day']} is your hardest ({peak_day['score']}/100) - book an auto for the last stop.")
    if clashes:
        ground_tips.append(f"Start by 08:30 to dodge {clashes} rush-hour clash(es).")
    if st.session_state.wi_rain:
        ground_tips.append("Rain plan on: pack a poncho, quick-dry footwear and a dry bag for your phone.")
    ground_tips.append(f"Best season: {guide.get('best_season', 'October - February')}.")
    ground_tips.append("Keep ₹500-1,000 in cash for autos, temples and parking.")

    c1, c2 = st.columns(2)
    with c1:
        ui.card("Local practicalities", ui.bullet_list(tips), accent="#338ced", icon="🧭")
        ui.card("Budget leaks", ui.bullet_list(leaks), accent="#fbb315", icon="💸")
    with c2:
        numbers = [f"{number} - {label}" for number, label in emergency_numbers()]
        ui.card(
            "Safety & GPS readiness",
            ui.bullet_list(numbers + [
                f"Nearest hospital: {nearest_hospital}",
                "GPS: works on https / localhost; destination-based fallback is always ready ✅",
            ]),
            accent="#dc3c3d",
            icon="🛡️",
        )
        ui.card("On-the-ground quick tips", ui.bullet_list(ground_tips), accent="#00a888", icon="⚡")

    # ---------------- SOS ----------------
    st.divider()
    ui.section("🚨 Emergency SOS - Nearby Hospitals", "Three ways to locate you - one of them always works.")

    gps = read_coords(st.query_params, "sos_lat", "sos_lon")

    options = ["📍 Near my destination", "🛰️ Device GPS", "✍️ Enter coordinates"]
    if gps:
        st.session_state.setdefault("sos_source", options[1])

    choice = st.radio("Locate me using", options, horizontal=True, key="sos_source")

    point = None

    if choice == options[0]:
        point = center
        st.caption(f"Using the centre of {dest_name}.")

    elif choice == options[1]:
        if gps:
            point = gps
            st.success(f"GPS fix received: {gps[0]:.4f}, {gps[1]:.4f} (near {nearest_city(*gps)}).")
            st.button("Clear GPS location", on_click=clear_gps)
        else:
            st.html(
                gps_request_html("sos_lat", "sos_lon", "🛰️ Share my live location"),
                unsafe_allow_javascript=True,
            )
            st.caption("The page reloads once with your location - your plan is restored automatically.")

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
        st.warning("No hospitals found in our data near this point. **Call 108 (ambulance) or 112 now.**")
        return

    st.caption(f"{len(hospitals_df)} found · source: {'LIVE' if source == 'live' else 'offline guide'}")

    map_col, list_col = st.columns([3, 2])
    with map_col:
        st.map(hospitals_df, latitude="Latitude", longitude="Longitude", zoom=11, color="#dc3c3d")
    with list_col:
        for _, hospital in hospitals_df.head(6).iterrows():
            ui.card(
                hospital["Hospital / Clinic"],
                f'<p>{ui.esc(hospital["Address"])}</p>'
                f'<p>📏 {hospital["Distance (km)"]} km · '
                f'<a href="{directions_url(hospital["Latitude"], hospital["Longitude"])}" target="_blank">'
                f'Directions ↗</a></p>',
                accent="#dc3c3d",
                icon="🏥",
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

st.caption(
    "Estimates only - verify prices, timings and bookings before travel. "
    "Offline data is curated for demo purposes. Built with Streamlit."
)
