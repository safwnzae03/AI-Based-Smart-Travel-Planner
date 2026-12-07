"""
Builds a day-by-day itinerary.

Steps:
    1. Pick how many places fit (depends on the chosen pace).
    2. Order them geographically (nearest-neighbour) so we don't zig-zag.
    3. Split them across days.
    4. (Optional) Auto-rebalance: move hard stops from exhausting days to
       easy days, using the Fatigue Index from insights.py.
    5. Give every stop a start time, including travel time and a lunch break.
"""

from datetime import datetime, timedelta
from math import atan2, ceil, cos, radians, sin, sqrt

from insights import day_fatigue


PACE_STOPS_PER_DAY = {
    "Relaxed": 2,
    "Balanced": 3,
    "Packed": 4,
}


def format_time(time_value):
    return time_value.strftime("%I:%M %p")


def format_duration(hours):
    minutes = round(float(hours) * 60)
    if minutes < 60:
        return f"{minutes} min"
    if minutes % 60 == 0:
        return f"{minutes // 60} hr"
    return f"{minutes // 60} hr {minutes % 60} min"


def calculate_distance(place1, place2):
    """Straight-line distance in km using coordinates."""

    try:
        lat1 = radians(float(place1["lat"]))
        lon1 = radians(float(place1["lon"]))
        lat2 = radians(float(place2["lat"]))
        lon2 = radians(float(place2["lon"]))
    except (TypeError, ValueError, KeyError):
        return float("inf")

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2

    return 6371 * 2 * atan2(sqrt(a), sqrt(1 - a))


def get_travel_distance(place1, place2, route_lookup):
    """Prefer real road distance when known; otherwise use coordinates."""

    route = route_lookup.get((place1.get("name", ""), place2.get("name", "")))

    if route and route.get("distance_km") is not None:
        return float(route["distance_km"])

    return calculate_distance(place1, place2)


def estimate_travel_minutes(place1, place2, route_lookup):
    """Road time if known, else ~1.3x straight line at 25 km/h + parking."""

    route = route_lookup.get((place1.get("name", ""), place2.get("name", "")))

    if route and route.get("duration_minutes") is not None:
        return max(5, round(route["duration_minutes"]))

    km = calculate_distance(place1, place2)

    if km == float("inf"):
        return 20

    return max(5, round(km * 1.3 / 25 * 60 + 10))


def optimize_place_order(places, route_lookup):
    """Greedy nearest-neighbour route optimization."""

    if len(places) <= 1:
        return list(places)

    remaining = list(places)
    optimized = [remaining.pop(0)]

    while remaining:
        current = optimized[-1]
        nearest = min(
            remaining,
            key=lambda place: get_travel_distance(current, place, route_lookup),
        )
        optimized.append(nearest)
        remaining.remove(nearest)

    return optimized


# ----------------------------------
# SCHEDULING ONE DAY
# ----------------------------------

def schedule_day(day_number, places, route_lookup, start="09:00 AM"):
    """Turn an ordered list of places into timed activities."""

    current_time = datetime.strptime(start, "%I:%M %p")
    lunch_start = current_time.replace(hour=12, minute=30)
    lunch_end = current_time.replace(hour=13, minute=30)
    lunch_taken = False

    activities = []

    for index, place in enumerate(places):

        travel_minutes = 0

        if index > 0:
            travel_minutes = estimate_travel_minutes(places[index - 1], place, route_lookup)
            current_time += timedelta(minutes=travel_minutes)

        visit_hours = float(place.get("visit_hours", 1.5) or 1.5)
        visit = timedelta(hours=visit_hours)

        # Lunch break: if this visit would run into lunch time, eat first.
        after_lunch = False
        if not lunch_taken and current_time < lunch_end and current_time + visit > lunch_start:
            current_time = max(current_time, lunch_end)
            lunch_taken = True
            after_lunch = True

        activities.append({
            "time": format_time(current_time),
            "end_time": format_time(current_time + visit),
            "place": place.get("name", "Unknown Place"),
            "description": place.get("description", "Explore this destination."),
            "duration": format_duration(visit_hours),
            "visit_hours": visit_hours,
            "travel_minutes": travel_minutes,
            "after_lunch": after_lunch,
            # Insider metadata used by the Fatigue Index and Crowd Radar
            "lat": place.get("lat"),
            "lon": place.get("lon"),
            "effort": place.get("effort", 2),
            "walk_km": place.get("walk_km", 1.0),
            "indoor": bool(place.get("indoor", False)),
            "crowd": place.get("crowd", 3),
            "peak": place.get("peak", ""),
            "best_time": place.get("best_time", ""),
            "smart_tip": place.get("smart_tip", ""),
            "entry_fee": place.get("entry_fee", 0),
            "category": place.get("category", ""),
            "signal": place.get("signal"),
        })

        current_time += visit

    return {"day": day_number, "activities": activities}


# ----------------------------------
# REBALANCING
# ----------------------------------

def _schedule_all(day_lists, route_lookup, start):
    return [
        schedule_day(index + 1, places, route_lookup, start)
        for index, places in enumerate(day_lists)
    ]


def heat_smart_order(places, route_lookup, start):
    """
    Try two orders for one day and keep the less tiring one:
      a) the geographic order we already have
      b) hard outdoor stops first (cool morning), indoor ones at midday
    """

    morning_first = sorted(
        places,
        key=lambda p: (bool(p.get("indoor")), -float(p.get("effort", 2))),
    )

    def score(order):
        return day_fatigue(schedule_day(1, order, route_lookup, start))["score"]

    return min([list(places), morning_first], key=score)


def rebalance_days(day_lists, route_lookup, start, max_stops, rounds=6):
    """
    1. Re-order each day so hard outdoor stops avoid the midday heat.
    2. Repeatedly move the most demanding stop from the most tiring day to
       the easiest day - but only if that actually lowers the worst score.
    """

    day_lists = [heat_smart_order(day, route_lookup, start) for day in day_lists]

    for _ in range(rounds):

        scores = [day_fatigue(d)["score"] for d in _schedule_all(day_lists, route_lookup, start)]

        worst = scores.index(max(scores))
        easiest = scores.index(min(scores))

        if worst == easiest or len(day_lists[worst]) <= 1 or len(day_lists[easiest]) >= max_stops + 1:
            break

        hardest = max(
            day_lists[worst],
            key=lambda p: float(p.get("effort", 2)) * float(p.get("visit_hours", 1.5)),
        )

        trial = [list(day) for day in day_lists]
        trial[worst].remove(hardest)
        trial[easiest].append(hardest)
        trial[easiest] = heat_smart_order(
            optimize_place_order(trial[easiest], route_lookup), route_lookup, start
        )
        trial[worst] = heat_smart_order(trial[worst], route_lookup, start)

        new_scores = [day_fatigue(d)["score"] for d in _schedule_all(trial, route_lookup, start)]

        if max(new_scores) >= max(scores):
            break

        day_lists = trial

    return day_lists


# ----------------------------------
# MAIN ENTRY POINT
# ----------------------------------

def generate_itinerary(
    recommendations,
    days,
    route_distance_lookup=None,
    pace="Balanced",
    rainy=False,
    avoid_crowds=False,
    rebalance=False,
):
    """
    recommendations: DataFrame or list of place dicts (best first)
    days:            number of days
    pace:            "Relaxed" | "Balanced" | "Packed"
    rainy:           skip exposed hard-effort places, outdoor stops first
    avoid_crowds:    busiest stop of each day goes first, start at 08:30
    rebalance:       spread hard stops evenly using the Fatigue Index
    """

    days = int(days or 0)

    if days <= 0:
        return []

    if hasattr(recommendations, "to_dict"):
        places = recommendations.to_dict("records")
    else:
        places = list(recommendations or [])

    if not places:
        return [{"day": d + 1, "activities": []} for d in range(days)]

    route_lookup = route_distance_lookup or {}
    max_stops = PACE_STOPS_PER_DAY.get(pace, 3)

    # Rain plan: steep / exposed outdoor places are unsafe when wet.
    if rainy:
        places = [
            p for p in places
            if p.get("indoor") or float(p.get("effort", 2)) < 4
        ] or places

    places = places[:days * max_stops]
    places = optimize_place_order(places, route_lookup)

    per_day = max(1, ceil(len(places) / days))
    day_lists = [places[d * per_day:(d + 1) * per_day] for d in range(days)]

    start = "08:30 AM" if avoid_crowds else "09:00 AM"

    if rebalance:
        day_lists = rebalance_days(day_lists, route_lookup, start, max_stops)

    # Re-order stops inside each day.
    for index, day_places in enumerate(day_lists):

        if avoid_crowds:
            # Busiest place at opening time, quieter ones later.
            day_places = sorted(day_places, key=lambda p: -int(p.get("crowd", 3)))

        if rainy:
            # Karnataka rain usually arrives in the afternoon:
            # do outdoor stops in the morning, keep indoor ones for later.
            day_places = sorted(day_places, key=lambda p: bool(p.get("indoor")))

        day_lists[index] = day_places

    return _schedule_all(day_lists, route_lookup, start)
