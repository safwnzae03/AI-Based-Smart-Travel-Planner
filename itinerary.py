
from math import ceil, radians, sin, cos, sqrt, atan2
from datetime import datetime, timedelta


def format_time(time_value):
    return time_value.strftime("%I:%M %p")


def calculate_distance(place1, place2):
    """Calculate straight-line distance using coordinates."""

    try:
        lat1 = radians(float(place1["lat"]))
        lon1 = radians(float(place1["lon"]))
        lat2 = radians(float(place2["lat"]))
        lon2 = radians(float(place2["lon"]))

        dlat = lat2 - lat1
        dlon = lon2 - lon1

        a = (
            sin(dlat / 2) ** 2
            + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
        )

        return 6371 * 2 * atan2(
            sqrt(a), sqrt(1 - a)
        )

    except (TypeError, ValueError, KeyError):
        return float("inf")


def get_travel_distance(place1, place2, route_lookup):
    """Prefer road distance when available; otherwise use coordinates."""

    key = (
        place1.get("name", ""),
        place2.get("name", "")
    )

    route = route_lookup.get(key)

    if route:
        distance = route.get("distance_km")

        if distance is not None:
            return float(distance)

    return calculate_distance(place1, place2)


def optimize_place_order(places, route_lookup):
    """Greedy nearest-neighbour route optimization."""

    if len(places) <= 1:
        return places

    remaining = places.copy()
    optimized = [remaining.pop(0)]

    while remaining:
        current = optimized[-1]

        nearest = min(
            remaining,
            key=lambda place: get_travel_distance(
                current, place, route_lookup
            )
        )

        optimized.append(nearest)
        remaining.remove(nearest)

    return optimized


def generate_itinerary(
    recommendations,
    days,
    route_distance_lookup=None
):
    if days <= 0:
        return []

    if hasattr(recommendations, "to_dict"):
        places = recommendations.to_dict("records")
    else:
        places = list(recommendations or [])

    if not places:
        return []

    route_lookup = route_distance_lookup or {}

    # Maximum four attractions per day
    places = places[:days * 4]

    # Optimize all selected attractions geographically
    places = optimize_place_order(
        places, route_lookup
    )

    # Distribute optimized attractions across days
    places_per_day = ceil(len(places) / days)

    itinerary = []

    for day in range(days):

        start_index = day * places_per_day
        end_index = start_index + places_per_day

        daily_places = places[start_index:end_index]

        activities = []

        current_time = datetime.strptime(
            "09:00 AM", "%I:%M %p"
        )

        for index, place in enumerate(daily_places):

            name = place.get("name", "Unknown Place")

            if index > 0:
                previous = daily_places[index - 1]

                route = route_lookup.get(
                    (previous.get("name", ""), name)
                )

                travel_minutes = (
                    max(5, round(route["duration_minutes"]))
                    if route else 20
                )

                current_time += timedelta(
                    minutes=travel_minutes
                )

            # Lunch break from 12:30 PM to 1:30 PM
            lunch_start = current_time.replace(
                hour=12, minute=30, second=0
            )

            lunch_end = current_time.replace(
                hour=13, minute=30, second=0
            )

            if (
                current_time < lunch_end
                and current_time + timedelta(minutes=90) > lunch_start
            ):
                current_time = lunch_end

            activities.append({
                "time": format_time(current_time),
                "place": name,
                "description": place.get(
                    "description",
                    "Explore this destination."
                ),
                "duration": "1.5 hours"
            })

            current_time += timedelta(minutes=90)

        itinerary.append({
            "day": day + 1,
            "activities": activities
        })

    return itinerary
