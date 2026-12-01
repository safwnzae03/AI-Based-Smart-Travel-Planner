"""
"Beyond Google" travel intelligence.

A map search tells you WHERE things are. This module answers the questions
travellers actually get wrong:

    * Is this day too exhausting?            -> Trip Fatigue & Pacing Index
    * Will I arrive in the middle of a crowd? -> Crowd & Tourist-Trap Radar
    * Where is my money leaking?              -> Budget Leak detector
    * What do I need to know on the ground?   -> Smart Micro-Briefings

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
                status = "🔴 Peak clash"
            elif clash or crowd >= 4:
                status = "🟠 Busy"
            else:
                status = "🟢 Smart timing"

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
        if row["Status"].startswith("🔴"):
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
                f"🚌 Transport is {share:.0%} of your spend. Switching to "
                f"{cheapest['mode']} saves about ₹{saving:,.0f}."
            )

    real_fees = sum(int(p.get("entry_fee", 0) or 0) for p in itinerary_places) * people
    if real_fees:
        leaks.append(
            f"🎟️ Entry tickets for your exact stops: ~₹{real_fees:,.0f} "
            f"(budgeted sightseeing: ₹{details.get('Sightseeing', 0):,.0f})."
        )

    traps = [p["name"] for p in itinerary_places if int(p.get("crowd", 0)) >= 5]
    if traps:
        leaks.append(
            f"🪤 Tourist-trap pricing likely near {', '.join(traps[:2])}: "
            "eat 300 m away from the gate to pay local prices."
        )

    if budget_plan["remaining"] < 0:
        leaks.append(
            f"🚨 You're ₹{abs(budget_plan['remaining']):,.0f} over budget - try the "
            "'Budget squeeze' slider or a cheaper hotel tier."
        )
    elif budget_plan["remaining"] > 0.25 * budget_plan["budget"]:
        leaks.append(
            f"💎 ₹{budget_plan['remaining']:,.0f} unused - enough for a hotel upgrade "
            "or a premium experience."
        )

    if not leaks:
        leaks.append("✅ No obvious leaks - this plan is well balanced.")

    return leaks


# ----------------------------------
# 5. WHAT-IF NOTES
# ----------------------------------

def what_if_notes(budget_shift, rainy, pace, avoid_crowds, dropped_places):
    """Plain-English explanation of what the What-If controls changed."""

    notes = []

    if budget_shift < 0:
        notes.append(f"💸 Budget squeezed by {abs(budget_shift)}% - hotel tier and leaks recalculated.")
    elif budget_shift > 0:
        notes.append(f"💰 Budget boosted by {budget_shift}% - upgrades unlocked where possible.")

    if rainy:
        if dropped_places:
            notes.append(
                "🌧️ Rain plan: outdoor stops moved to the morning, indoor ones to the "
                "afternoon showers; postponed "
                + ", ".join(dropped_places[:3])
                + " (slippery / exposed)."
            )
        else:
            notes.append("🌧️ Rain plan: outdoor stops in the morning, indoor ones for afternoon showers.")

    if pace == "Relaxed":
        notes.append("🐢 Relaxed pace: max 2 stops/day with longer breaks.")
    elif pace == "Packed":
        notes.append("⚡ Packed pace: up to 4 stops/day - watch the Fatigue Index.")

    if avoid_crowds:
        notes.append("👥 Crowd-smart ordering: busiest places scheduled at opening time.")

    return notes
