"""
"Beyond Google" travel intelligence.

A map search tells you WHERE things are. This module answers the questions
travellers actually get wrong:

    * Is this day too exhausting?            -> Trip Fatigue & Pacing Index
    * Will I arrive in the middle of a crowd? -> Crowd & Tourist-Trap Radar
    * Where is my money leaking?              -> Budget Leak detector
    * What do I need to know on the ground?   -> Smart Micro-Briefings
    * Will my phone work there?               -> Network Coverage Forecast

Everything here is plain Python (no API calls), so it always works offline.
"""

import re


# ----------------------------------
# 1. PLACE ENRICHMENT (heuristics for live API places)
# ----------------------------------

# keyword -> (visit_hours, effort, walk_km, indoor, crowd, peak, best_time)
PLACE_PROFILES = [
    (("waterfall", "falls"), (1.0, 3, 1.2, False, 4, "11:00-15:00", "08:00-09:30")),
    (("trek", "peak", "mountain", "climbing"), (2.5, 5, 3.0, False, 2, "10:00-14:00", "06:00-08:00")),
    (("beach", "coast"), (1.5, 2, 1.5, False, 3, "16:00-19:00", "07:00-09:30")),
    (("museum", "gallery", "art"), (1.0, 1, 0.6, True, 2, "12:00-15:00", "10:00-12:00")),
    (("palace",), (1.5, 2, 1.2, True, 4, "11:00-15:00", "09:30-10:30")),
    (("fort", "ruins", "archaeological", "monument", "heritage", "historic", "memorial"),
     (1.5, 3, 1.8, False, 3, "11:00-15:00", "08:00-10:00")),
    (("temple", "church", "cathedral", "mosque", "monastery", "religion", "worship"),
     (1.0, 1, 0.5, True, 3, "08:00-11:00", "15:00-17:00")),
    (("zoo", "wildlife", "sanctuary", "safari"), (2.5, 3, 3.5, False, 4, "10:30-14:00", "08:30-10:00")),
    (("hill", "viewpoint", "view point"), (1.0, 3, 1.0, False, 3, "17:00-18:30", "06:30-08:00")),
    (("garden", "park", "lake", "natural", "nature", "forest"), (1.25, 2, 1.8, False, 3, "16:00-19:00", "07:00-09:30")),
    (("market", "bazaar", "mall", "shopping", "commercial"), (1.0, 2, 1.0, True, 3, "17:00-20:00", "10:00-12:00")),
]

DEFAULT_PROFILE = (1.25, 2, 1.0, False, 2, "11:00-15:00", "09:00-11:00")

FAMOUS_WORDS = ("palace", "falls", "zoo", "gardens", "fort", "beach")


def enrich_place(place):
    """
    Fill in visit_hours / effort / walk_km / indoor / crowd / peak /
    best_time / smart_tip / entry_fee if they are missing.
    Curated places already have them, so they are left untouched.
    """

    text = f"{place.get('name', '')} {place.get('category', '')}".lower()

    profile = DEFAULT_PROFILE
    for keywords, values in PLACE_PROFILES:
        if any(word in text for word in keywords):
            profile = values
            break

    visit_hours, effort, walk_km, indoor, crowd, peak, best_time = profile

    # Famous-sounding places attract more people.
    if any(word in str(place.get("name", "")).lower() for word in FAMOUS_WORDS):
        crowd = min(5, crowd + 1)

    defaults = {
        "visit_hours": visit_hours,
        "effort": effort,
        "walk_km": walk_km,
        "indoor": indoor,
        "crowd": crowd,
        "peak": peak,
        "best_time": best_time,
        "entry_fee": 0,
        "smart_tip": (
            f"Popular spot - arrive around {best_time.split('-')[0]} to beat the rush."
            if crowd >= 4 else
            "Usually calm - a good buffer stop if a busier place is packed."
        ),
        "description": place.get("description") or "Local attraction.",
        "category": place.get("category") or "",
    }

    for key, value in defaults.items():
        if place.get(key) in (None, ""):
            place[key] = value

    return place


# ----------------------------------
# 2. TRIP FATIGUE & PACING INDEX
# ----------------------------------

def _hour_of(time_text):
    """'02:30 PM' -> 14.5"""

    match = re.match(r"(\d{1,2}):(\d{2})\s*([AP]M)", str(time_text).strip(), re.I)

    if not match:
        return None

    hour, minute, period = int(match.group(1)), int(match.group(2)), match.group(3).upper()

    if period == "PM" and hour != 12:
        hour += 12
    if period == "AM" and hour == 12:
        hour = 0

    return hour + minute / 60


def day_fatigue(day_plan):
    """
    Score one day from 0 (lazy) to 100 (exhausting).

    load =  time on site weighted by physical effort
          + walking distance
          + time spent travelling between stops
          + a small penalty per stop (parking, tickets, queues)
          + a heat penalty for hard outdoor stops at midday
    """

    load = 0.0
    walk_total = 0.0
    travel_total = 0
    reasons = []

    for activity in day_plan["activities"]:

        effort = float(activity.get("effort", 2))
        hours = float(activity.get("visit_hours", 1.5))
        walk = float(activity.get("walk_km", 1.0))

        load += hours * (0.6 + 0.25 * effort)
        load += walk * 0.8
        load += 0.5

        walk_total += walk
        travel_total += activity.get("travel_minutes", 0)

        start = _hour_of(activity.get("time"))
        if start is not None and 11.5 <= start <= 15 and not activity.get("indoor") and effort >= 3:
            load += 1.5
            reasons.append(f"{activity['place']} is a hard outdoor stop in the midday heat")

    load += travel_total / 30

    score = min(100, round(load / 20 * 100))

    if score >= 70:
        level, status = "Overpacked", "critical"
    elif score >= 45:
        level, status = "Moderate", "warning"
    else:
        level, status = "Easy", "good"

    if walk_total >= 6:
        reasons.append(f"{walk_total:.1f} km of walking")
    if travel_total >= 90:
        reasons.append(f"{travel_total} min in transit")
    if len(day_plan["activities"]) >= 4:
        reasons.append(f"{len(day_plan['activities'])} stops")

    return {
        "day": day_plan["day"],
        "score": score,
        "level": level,
        "status": status,
        "walk_km": round(walk_total, 1),
        "travel_minutes": travel_total,
        "stops": len(day_plan["activities"]),
        "reasons": reasons,
    }


def trip_fatigue(itinerary):
    """Fatigue for every day + an overall verdict."""

    days = [day_fatigue(day) for day in itinerary]

    if not days:
        return {"days": [], "average": 0, "peak_day": None, "overpacked": []}

    return {
        "days": days,
        "average": round(sum(d["score"] for d in days) / len(days)),
        "peak_day": max(days, key=lambda d: d["score"]),
        "overpacked": [d for d in days if d["status"] == "critical"],
    }


# ----------------------------------
# 3. CROWD & TOURIST-TRAP RADAR
# ----------------------------------

def _in_window(hour, window_text):
    """Is `hour` inside any 'HH:MM-HH:MM' window found in the text?"""

    if hour is None:
        return False

    windows = re.findall(r"(\d{1,2}:\d{2})\s*-\s*(\d{1,2}:\d{2})", str(window_text))

    for start, end in windows:
        s_h, s_m = map(int, start.split(":"))
        e_h, e_m = map(int, end.split(":"))
        if s_h + s_m / 60 <= hour < e_h + e_m / 60:
            return True

    return False


def crowd_radar(itinerary, all_places):
    """
    For every scheduled stop, check whether we arrive inside its peak-crowd
    window, and suggest a quieter unused alternative for tourist traps.
    """

    scheduled = {a["place"] for day in itinerary for a in day["activities"]}

    quiet_pool = [
        p for p in all_places
        if p.get("name") not in scheduled and int(p.get("crowd", 3)) <= 2
    ]

    rows = []

    for day in itinerary:
        for activity in day["activities"]:

            crowd = int(activity.get("crowd", 3))
            arrival = _hour_of(activity["time"])
            clash = _in_window(arrival, activity.get("peak", ""))

            if clash and crowd >= 4:
                status = "Peak clash"
            elif clash or crowd >= 4:
                status = "Busy"
            else:
                status = "Good timing"

            alternative = ""
            if crowd >= 4 and quiet_pool:
                alternative = quiet_pool[(len(rows)) % len(quiet_pool)]["name"]

            rows.append({
                "Day": day["day"],
                "Arrive": activity["time"],
                "Place": activity["place"],
                "Crowd": "●" * crowd + "○" * (5 - crowd),
                "crowd_level": crowd,
                "Status": status,
                "Peak window": activity.get("peak", "-"),
                "Go instead at": activity.get("best_time", "-"),
                "Smarter angle": activity.get("smart_tip", ""),
                "Quiet alternative": alternative,
            })

    return rows


def trap_score(radar_rows):
    """0-100: how 'touristy' the current plan is."""

    if not radar_rows:
        return 0

    points = 0
    for row in radar_rows:
        points += row["crowd_level"] * 12
        if row["Status"] == "Peak clash":
            points += 25

    return min(100, round(points / len(radar_rows)))


# ----------------------------------
# 4. BUDGET LEAK DETECTOR
# ----------------------------------

def budget_leaks(budget_plan, mode_comparison, itinerary_places, people):
    """Find the places where money silently disappears."""

    leaks = []
    total = max(budget_plan["total"], 1)
    details = budget_plan["details"]

    transport = details.get("Transportation", 0)
    share = transport / total

    if mode_comparison:
        cheapest = min(mode_comparison, key=lambda m: m["total"])
        saving = budget_plan["total"] - cheapest["total"]

        if cheapest["mode"] != budget_plan["transport_mode"] and saving > 300:
            leaks.append(
                f"Transport is {share:.0%} of your spend. Switching to "
                f"{cheapest['mode']} saves about ₹{saving:,.0f}."
            )

    real_fees = sum(int(p.get("entry_fee", 0) or 0) for p in itinerary_places) * people
    if real_fees:
        leaks.append(
            f"Entry tickets for your exact stops: ~₹{real_fees:,.0f} "
            f"(budgeted sightseeing: ₹{details.get('Sightseeing', 0):,.0f})."
        )

    traps = [p["name"] for p in itinerary_places if int(p.get("crowd", 0)) >= 5]
    if traps:
        leaks.append(
            f"Tourist-trap pricing likely near {', '.join(traps[:2])}: "
            "eat 300 m away from the gate to pay local prices."
        )

    if budget_plan["remaining"] < 0:
        leaks.append(
            f"You're ₹{abs(budget_plan['remaining']):,.0f} over budget - try the "
            "budget slider or a cheaper hotel tier."
        )
    elif budget_plan["remaining"] > 0.25 * budget_plan["budget"]:
        leaks.append(
            f"₹{budget_plan['remaining']:,.0f} unused - enough for a hotel upgrade "
            "or a premium experience."
        )

    if not leaks:
        leaks.append("No obvious leaks - this plan is well balanced.")

    return leaks


# ----------------------------------
# 5. WHAT-IF NOTES
# ----------------------------------

def what_if_notes(budget_shift, rainy, pace, avoid_crowds, dropped_places):
    """Plain-English explanation of what the What-If controls changed."""

    notes = []

    if budget_shift < 0:
        notes.append(f"Budget squeezed by {abs(budget_shift)}% - hotel tier and leaks recalculated.")
    elif budget_shift > 0:
        notes.append(f"Budget boosted by {budget_shift}% - upgrades unlocked where possible.")

    if rainy:
        if dropped_places:
            notes.append(
                "Rain plan: outdoor stops moved to the morning, indoor ones to the "
                "afternoon showers; postponed "
                + ", ".join(dropped_places[:3])
                + " (slippery / exposed)."
            )
        else:
            notes.append("Rain plan: outdoor stops in the morning, indoor ones for afternoon showers.")

    if pace == "Relaxed":
        notes.append("Relaxed pace: max 2 stops/day with longer breaks.")
    elif pace == "Packed":
        notes.append("Packed pace: up to 4 stops/day - watch the Fatigue Index.")

    if avoid_crowds:
        notes.append("Crowd-smart ordering: busiest places scheduled at opening time.")

    return notes


# ----------------------------------
# 6. NETWORK COVERAGE FORECAST
# ----------------------------------
# Mobile signal in hills, forests, waterfalls and remote ruins is often weak.
# Ratings are curated estimates (3 = good 4G, 2 = patchy, 1 = weak / no signal),
# not live measurements - coverage varies by operator and weather.

SIGNAL_LEVELS = {
    3: {"label": "Good", "status": "good"},
    2: {"label": "Patchy", "status": "warning"},
    1: {"label": "Weak", "status": "critical"},
}

# Curated ratings for the offline guide's places: name -> (signal, note)
NETWORK_CURATED = {
    # Mysuru - a city, coverage is mostly strong
    "Mysore Palace": (3, ""),
    "Chamundeshwari Temple, Chamundi Hills": (3, "Good at the temple; can dip on the hill road bends."),
    "Jaganmohan Palace Art Gallery": (3, ""),
    "St. Philomena's Cathedral": (3, ""),
    "Devaraja Market": (3, ""),
    "Mysuru Zoo (Sri Chamarajendra Zoological Gardens)": (3, ""),
    "Karanji Lake Nature Park": (3, ""),
    "Brindavan Gardens": (2, "Signal drops in the evening fountain-show crowd."),
    "Srirangapatna - Daria Daulat Bagh": (3, ""),
    # Hampi - open ruins spread over 25 sq km, towers are sparse
    "Virupaksha Temple": (2, "Works in the bazaar; fades inside the temple halls."),
    "Vittala Temple & Stone Chariot": (1, "Little to no data near the chariot - agree a meeting point."),
    "Hemakuta Hill": (2, "Patchy on the rocks; calls usually work at the top."),
    "Matanga Hill": (1, "No reliable signal on the climb - tell someone before you go."),
    "Royal Enclosure & Mahanavami Dibba": (2, "Patchy between the ruins."),
    "Lotus Mahal & Elephant Stables": (2, "Patchy - load your ticket QR before entering."),
    "Queen's Bath": (3, "On the Kamalapur road - signal is reliable."),
    "Archaeological Museum, Kamalapur": (3, ""),
    "Hampi Bazaar & Tungabhadra Coracle Ride": (2, "Fine in the bazaar, drops on the river."),
    "Anjanadri Hill (Hanuman's birthplace)": (1, "Across the river - expect no data on the 575 steps."),
    # Madikeri / Coorg - hills and plantations
    "Abbey Falls": (1, "Valley floor with no signal - download the route before the descent."),
    "Raja's Seat": (3, ""),
    "Madikeri Fort & Museum": (3, ""),
    "Omkareshwara Temple": (3, ""),
    "Mandalpatti Viewpoint": (1, "No signal on the last 4 km jeep track - fix the jeep pickup time in advance."),
    "Dubare Elephant Camp": (2, "Patchy at the river crossing; card payments may fail - carry cash."),
    "Namdroling Monastery (Golden Temple)": (3, ""),
    "Nisargadhama Bamboo Forest": (2, "Weakens deeper inside the forest."),
    "Coffee Plantation Walk": (1, "Estates are mostly dead zones - share your live location before you start."),
    # Gokarna - cliffs between beaches
    "Mahabaleshwar Temple": (3, ""),
    "Om Beach": (2, "Patchy on the sand; better near the cafes up top."),
    "Kudle Beach": (2, "Patchy - shack Wi-Fi is often the only option."),
    "Half Moon & Paradise Beach Cliff Trek": (1, "No signal on the cliff trail or at Paradise Beach - start before 3 PM."),
    "Gokarna Main Beach": (3, ""),
    "Mirjan Fort": (3, ""),
}

# keyword -> signal, for live API places (first match wins)
NETWORK_KEYWORDS = [
    (("trek", "peak", "mountain", "falls", "waterfall", "plantation", "estate",
      "forest", "wildlife", "sanctuary", "safari", "national park", "cave"), 1),
    (("hill", "viewpoint", "view point", "beach", "camp", "ruins", "island",
      "dam", "river", "lake", "natural", "nature"), 2),
]

SIGNAL_NOTES = {
    1: "Likely no data here - download maps and tickets before you leave.",
    2: "Coverage comes and goes - keep things you need offline.",
    3: "",
}


def network_signal(place):
    """
    Estimate mobile coverage for a place (an attraction or itinerary activity).
    Returns {"signal": 1-3, "label", "status", "note"}.
    """

    name = str(place.get("place") or place.get("name") or "")
    curated = NETWORK_CURATED.get(name)

    if place.get("signal") in (1, 2, 3):
        signal, note = int(place["signal"]), (curated[1] if curated else "")
    elif curated:
        signal, note = curated
    else:
        text = f"{name} {place.get('category', '')}".lower()
        signal = 3
        for keywords, value in NETWORK_KEYWORDS:
            if any(word in text for word in keywords):
                signal = value
                break
        note = ""

    return {
        "signal": signal,
        "label": SIGNAL_LEVELS[signal]["label"],
        "status": SIGNAL_LEVELS[signal]["status"],
        "note": note or SIGNAL_NOTES[signal],
    }


def network_forecast(itinerary):
    """
    Per-day coverage forecast.

    Returns:
        {
          "days":  [{"day", "weakest", "status", "label", "weak": [...], "patchy": [...]}],
          "rows":  table rows for every low-signal stop,
          "weak_total", "patchy_total",
          "worst_day": the day with the most weak stops (or None),
        }
    """

    days, rows = [], []

    for day in itinerary:
        weak, patchy = [], []

        for activity in day["activities"]:
            info = network_signal(activity)
            if info["signal"] == 1:
                weak.append(activity["place"])
            elif info["signal"] == 2:
                patchy.append(activity["place"])

            if info["signal"] < 3:
                rows.append({
                    "Day": day["day"],
                    "Arrive": activity["time"],
                    "Place": activity["place"],
                    "Signal": info["label"],
                    "status": info["status"],
                    "What to do": info["note"],
                })

        weakest = 1 if weak else (2 if patchy else 3)
        days.append({
            "day": day["day"],
            "weakest": weakest,
            "label": SIGNAL_LEVELS[weakest]["label"],
            "status": SIGNAL_LEVELS[weakest]["status"],
            "weak": weak,
            "patchy": patchy,
        })

    with_weak = [d for d in days if d["weak"]]
    worst_day = max(with_weak, key=lambda d: (len(d["weak"]), len(d["patchy"]))) if with_weak else None

    return {
        "days": days,
        "rows": rows,
        "weak_total": sum(len(d["weak"]) for d in days),
        "patchy_total": sum(len(d["patchy"]) for d in days),
        "worst_day": worst_day,
    }


def offline_checklist(forecast, destination):
    """Practical prep list that scales with how bad coverage will be."""

    items = []
    if forecast["weak_total"] or forecast["patchy_total"]:
        items.append(f"Download the offline Google Maps area for {destination} on hotel Wi-Fi.")
        items.append("Screenshot hotel bookings, tickets and this itinerary.")
    if forecast["weak_total"]:
        items.append("Share your live location with someone before entering a no-signal zone, "
                     "and agree a meeting point and time.")
        items.append("Carry enough cash - UPI and card payments fail without data.")
        items.append("Pre-book the return auto or jeep; you can't call one from a dead zone.")
    items.append("Emergency calls (112) can connect through any operator's tower, even without your own signal.")
    items.append("Pack a charged power bank - phones drain faster hunting for signal.")
    return items
