"""
Curated offline travel data for Demo / Fallback Mode.

Why this file exists
--------------------
Live APIs can fail during a presentation (no Wi-Fi, rate limits, missing key).
When that happens the app quietly switches to this hand-curated data, so the
demo never shows a blank screen.

Each attraction also carries "insider" fields that a normal map search does
not give you. These drive the Fatigue Index and the Crowd Radar:

    visit_hours  typical time spent at the place
    effort       1 (sit & look) .. 5 (steep climb / long trek)
    walk_km      walking on site
    indoor       True if it still works on a rainy day
    crowd        1 (quiet) .. 5 (tourist-trap level crowds)
    peak         when the crowds are worst
    best_time    when to go instead
    smart_tip    an alternative angle / smarter way to visit
    entry_fee    approximate entry fee per person in rupees

All coordinates, prices and timings are approximate demo values.
Always verify hotels, prices and timings before booking.
"""

# ----------------------------------
# CITY COORDINATES (starting points + destinations)
# ----------------------------------

CITY_COORDS = {
    "Bengaluru": (12.9716, 77.5946),
    "Mysuru": (12.2958, 76.6394),
    "Mangaluru": (12.9141, 74.8560),
    "Hubballi": (15.3647, 75.1240),
    "Dharwad": (15.4589, 75.0078),
    "Udupi": (13.3409, 74.7421),
    "Hosapete": (15.2689, 76.3909),
    "Hampi": (15.3350, 76.4600),
    "Madikeri": (12.4244, 75.7382),
    "Gokarna": (14.5479, 74.3188),
    "Sullia": (12.5590, 75.3880),
    "Puttur": (12.7590, 75.2010),
    "Hassan": (13.0072, 76.0962),
    "Shivamogga": (13.9299, 75.5681),
    "Belagavi": (15.8497, 74.4977),
    "Davanagere": (14.4644, 75.9218),
    "Kalaburagi": (17.3297, 76.8343),
    "Chikkamagaluru": (13.3161, 75.7720),
    "Tumakuru": (13.3379, 77.1173),
    "Karwar": (14.8136, 74.1295),
    "Mandya": (12.5218, 76.8951),
    "Kundapura": (13.6269, 74.6906),
    "Ballari": (15.1394, 76.9214),
    "Vijayapura": (16.8302, 75.7100),
    "Kolar": (13.1360, 78.1292),
}

# Old / alternative spellings people commonly type.
CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mysore": "Mysuru",
    "mangalore": "Mangaluru",
    "coorg": "Madikeri",
    "kodagu": "Madikeri",
    "mercara": "Madikeri",
    "hubli": "Hubballi",
    "hospet": "Hosapete",
    "shimoga": "Shivamogga",
    "belgaum": "Belagavi",
    "gulbarga": "Kalaburagi",
    "chikmagalur": "Chikkamagaluru",
    "tumkur": "Tumakuru",
    "bellary": "Ballari",
    "bijapur": "Vijayapura",
}


def resolve_city(name):
    """Turn user text like 'mysore ' or 'Coorg' into a known city name."""

    if not name:
        return None

    key = " ".join(str(name).strip().lower().split())

    if key in CITY_ALIASES:
        return CITY_ALIASES[key]

    for city in CITY_COORDS:
        if city.lower() == key:
            return city

    return None


# ----------------------------------
# DESTINATION GUIDES
# ----------------------------------

DESTINATIONS = {

    # ============ MYSURU ============
    "Mysuru": {
        "tagline": "City of Palaces, silk and sandalwood",
        "best_season": "October - February (Dasara in Sept/Oct is spectacular but packed)",
        "attractions": [
            {
                "name": "Mysore Palace",
                "category": "heritage, palace, historic, royal, building.historic",
                "description": "Indo-Saracenic royal palace of the Wadiyar kings, lit by ~97,000 bulbs on Sunday evenings.",
                "lat": 12.3052, "lon": 76.6552,
                "visit_hours": 2.0, "effort": 2, "walk_km": 1.5, "indoor": True,
                "crowd": 5, "peak": "11:00-15:00", "best_time": "10:00 or after 17:30",
                "smart_tip": "Come back on Sunday 7-7:45 PM for the free illumination; enter by the south gate to skip tour-bus queues.",
                "entry_fee": 120,
            },
            {
                "name": "Chamundeshwari Temple, Chamundi Hills",
                "category": "temple, hill, heritage, religion",
                "description": "Hilltop temple with city views; 1,000 carved steps pass the giant Nandi monolith.",
                "lat": 12.2725, "lon": 76.6704,
                "visit_hours": 2.0, "effort": 4, "walk_km": 2.5, "indoor": False,
                "crowd": 4, "peak": "08:00-12:00 (weekends & Fridays)", "best_time": "07:00 or 16:30",
                "smart_tip": "Drive up, then walk DOWN the steps to the Nandi statue - half the effort, all the views.",
                "entry_fee": 0,
            },
            {
                "name": "Jaganmohan Palace Art Gallery",
                "category": "museum, palace, heritage, historic, art",
                "description": "1861 palace housing Raja Ravi Varma paintings and the famous 'Glow of Hope'.",
                "lat": 12.3066, "lon": 76.6487,
                "visit_hours": 1.0, "effort": 1, "walk_km": 0.5, "indoor": True,
                "crowd": 2, "peak": "Rarely crowded", "best_time": "Any time",
                "smart_tip": "Perfect rainy-hour or post-lunch stop - cool, quiet and 10 min from the main palace.",
                "entry_fee": 120,
            },
            {
                "name": "St. Philomena's Cathedral",
                "category": "cathedral, church, heritage, historic",
                "description": "Neo-Gothic cathedral with twin 53 m spires and stained-glass windows.",
                "lat": 12.3209, "lon": 76.6584,
                "visit_hours": 0.75, "effort": 1, "walk_km": 0.4, "indoor": True,
                "crowd": 2, "peak": "Sunday mornings (mass)", "best_time": "15:00-17:00",
                "smart_tip": "Visit the crypt under the altar - most tourists miss it.",
                "entry_fee": 0,
            },
            {
                "name": "Devaraja Market",
                "category": "market, bazaar, shopping, heritage",
                "description": "125-year-old market of jasmine, kumkum pyramids, betel leaves and Mysore pak.",
                "lat": 12.3117, "lon": 76.6517,
                "visit_hours": 1.0, "effort": 2, "walk_km": 1.0, "indoor": False,
                "crowd": 3, "peak": "17:00-20:00", "best_time": "08:00-10:00 (freshest flowers)",
                "smart_tip": "Morning light on the flower stalls is a photographer's dream; buy Mysore pak at Guru Sweets nearby.",
                "entry_fee": 0,
            },
            {
                "name": "Mysuru Zoo (Sri Chamarajendra Zoological Gardens)",
                "category": "wildlife, garden, nature, zoo",
                "description": "One of India's oldest zoos (1892) with gorillas, giraffes and a lakeside walk.",
                "lat": 12.3024, "lon": 76.6640,
                "visit_hours": 2.5, "effort": 3, "walk_km": 4.0, "indoor": False,
                "crowd": 4, "peak": "10:30-14:00, weekends", "best_time": "08:30 opening (animals active)",
                "smart_tip": "Closed on Tuesdays. Rent a battery car if you're short on energy.",
                "entry_fee": 150,
            },
            {
                "name": "Karanji Lake Nature Park",
                "category": "lake, nature, garden, birds",
                "description": "Lake with a walk-through aviary and butterfly park, right behind the zoo.",
                "lat": 12.3036, "lon": 76.6727,
                "visit_hours": 1.0, "effort": 2, "walk_km": 1.5, "indoor": False,
                "crowd": 1, "peak": "Rarely crowded", "best_time": "07:00-09:00 for birdwatching",
                "smart_tip": "The quiet alternative to the zoo - painted storks and pelicans for a fraction of the crowd.",
                "entry_fee": 50,
            },
            {
                "name": "Brindavan Gardens",
                "category": "garden, nature, fountain, dam",
                "description": "Terraced gardens below the KRS Dam, famous for the evening musical fountain.",
                "lat": 12.4216, "lon": 76.5724,
                "visit_hours": 2.0, "effort": 2, "walk_km": 2.0, "indoor": False,
                "crowd": 5, "peak": "18:30-20:00 (fountain show)", "best_time": "Arrive 17:30, leave before the last show",
                "smart_tip": "The fountain show is the trap: leave 10 min early to beat a 45-minute parking jam.",
                "entry_fee": 100,
            },
            {
                "name": "Srirangapatna - Daria Daulat Bagh",
                "category": "palace, historic, heritage, fort, monument",
                "description": "Tipu Sultan's teak summer palace with vivid battle murals, on a river island.",
                "lat": 12.4220, "lon": 76.6936,
                "visit_hours": 1.5, "effort": 2, "walk_km": 1.0, "indoor": True,
                "crowd": 2, "peak": "11:00-14:00", "best_time": "09:00-11:00",
                "smart_tip": "Combine with Brindavan Gardens on the same evening - they're on the same side of the city.",
                "entry_fee": 25,
            },
        ],
        "hotels": [
            {"name": "Hotel Roopa", "tier": "Budget", "area": "Bangalore-Nilgiri Rd", "price": 1600,
             "rating": 4.0, "lat": 12.3082, "lon": 76.6586, "highlight": "Clean, central, 5 min to palace"},
            {"name": "KSTDC Hotel Mayura Hoysala", "tier": "Budget", "area": "Jhansi Lakshmi Bai Rd", "price": 1900,
             "rating": 3.8, "lat": 12.3110, "lon": 76.6460, "highlight": "Govt-run heritage building, great value"},
            {"name": "Ginger Mysore", "tier": "Standard", "area": "Nazarbad", "price": 2900,
             "rating": 4.1, "lat": 12.3010, "lon": 76.6700, "highlight": "Reliable chain, near Karanji Lake"},
            {"name": "Royal Orchid Metropole", "tier": "Standard", "area": "JLB Road", "price": 4200,
             "rating": 4.3, "lat": 12.3115, "lon": 76.6470, "highlight": "Colonial-era mansion, heritage walk on site"},
            {"name": "Radisson Blu Plaza Hotel Mysore", "tier": "Premium", "area": "MG Road", "price": 7500,
             "rating": 4.5, "lat": 12.2960, "lon": 76.6560, "highlight": "Pool, palace-view rooms"},
            {"name": "Lalitha Mahal Palace Hotel", "tier": "Premium", "area": "Chamundi foothills", "price": 9500,
             "rating": 4.4, "lat": 12.2970, "lon": 76.6920, "highlight": "Sleep in an actual 1931 palace"},
        ],
        "restaurants": [
            {"name": "Vinayaka Mylari", "cuisine": "South Indian breakfast", "must_try": "Mylari dosa with butter",
             "price_for_two": 200, "veg": True, "lat": 12.3150, "lon": 76.6530, "tag": "Local legend"},
            {"name": "Hanumanthu Mess", "cuisine": "Old-Mysuru non-veg", "must_try": "Mutton pulao",
             "price_for_two": 500, "veg": False, "lat": 12.3070, "lon": 76.6540, "tag": "Since 1930"},
            {"name": "Hotel RRR", "cuisine": "Andhra meals", "must_try": "Unlimited meals on banana leaf",
             "price_for_two": 600, "veg": False, "lat": 12.3080, "lon": 76.6510, "tag": "Crowd favourite"},
            {"name": "Guru Sweets", "cuisine": "Sweets", "must_try": "Original Mysore pak",
             "price_for_two": 150, "veg": True, "lat": 12.3120, "lon": 76.6520, "tag": "Iconic sweet shop"},
            {"name": "Mahesh Prasad", "cuisine": "Udupi vegetarian", "must_try": "Ghee masala dosa",
             "price_for_two": 300, "veg": True, "lat": 12.3060, "lon": 76.6460, "tag": "Quick & budget"},
        ],
        "hospitals": [
            {"name": "K.R. Hospital (Govt)", "lat": 12.3127, "lon": 76.6491},
            {"name": "JSS Hospital", "lat": 12.2976, "lon": 76.6501},
            {"name": "Apollo BGS Hospital", "lat": 12.3203, "lon": 76.6263},
        ],
        "tips": [
            "Mysore Palace bans footwear and photography inside - carry socks for the hot marble floor.",
            "Auto drivers rarely use meters; agree on the fare first or use Namma Yatri.",
            "Buy silk only at government Cauvery Emporium / KSIC outlets to avoid fakes.",
            "Most attractions open 09:00-10:00; the zoo is closed on Tuesdays.",
        ],
    },

    # ============ HAMPI ============
    "Hampi": {
        "tagline": "Boulder-strewn ruins of the Vijayanagara Empire (UNESCO)",
        "best_season": "November - February (summer afternoons exceed 38°C)",
        "attractions": [
            {
                "name": "Virupaksha Temple",
                "category": "temple, heritage, historic, ancient, religion",
                "description": "Living 7th-century temple with a 50 m gopuram and the resident elephant Lakshmi.",
                "lat": 15.3350, "lon": 76.4600,
                "visit_hours": 1.25, "effort": 1, "walk_km": 0.8, "indoor": True,
                "crowd": 4, "peak": "10:00-13:00", "best_time": "06:30-08:00",
                "smart_tip": "Find the pinhole camera-obscura that projects the gopuram upside down inside the temple.",
                "entry_fee": 0,
            },
            {
                "name": "Vittala Temple & Stone Chariot",
                "category": "temple, heritage, archaeological, monument, stone chariot, ancient",
                "description": "Hampi's icon: the stone chariot on the ₹50 note and the 56 musical pillars.",
                "lat": 15.3424, "lon": 76.4747,
                "visit_hours": 2.0, "effort": 3, "walk_km": 2.5, "indoor": False,
                "crowd": 5, "peak": "10:30-15:00", "best_time": "08:30 opening",
                "smart_tip": "Walk the riverside trail from Virupaksha (2 km) instead of the battery-car queue - past King's Balance.",
                "entry_fee": 40,
            },
            {
                "name": "Hemakuta Hill",
                "category": "hill, temple, ruins, heritage, viewpoint",
                "description": "Granite hill dotted with early temples - the classic sunset spot.",
                "lat": 15.3330, "lon": 76.4585,
                "visit_hours": 1.0, "effort": 2, "walk_km": 1.0, "indoor": False,
                "crowd": 3, "peak": "17:30-18:30 (sunset)", "best_time": "Sunrise 06:15",
                "smart_tip": "Everyone goes at sunset - sunrise here is equally golden and nearly empty.",
                "entry_fee": 0,
            },
            {
                "name": "Matanga Hill",
                "category": "hill, trek, adventure, temple, nature",
                "description": "Highest point in central Hampi: a 30-minute scramble to a 360° panorama.",
                "lat": 15.3383, "lon": 76.4646,
                "visit_hours": 1.5, "effort": 5, "walk_km": 2.0, "indoor": False,
                "crowd": 2, "peak": "17:00-18:30", "best_time": "05:45 for sunrise",
                "smart_tip": "Take the steps from Achyutaraya side; carry a torch and 1 L of water.",
                "entry_fee": 0,
            },
            {
                "name": "Royal Enclosure & Mahanavami Dibba",
                "category": "royal enclosure, heritage, archaeological, ruins, historic",
                "description": "Royal platform with carved friezes and the geometric Stepped Tank.",
                "lat": 15.3180, "lon": 76.4650,
                "visit_hours": 1.25, "effort": 3, "walk_km": 1.8, "indoor": False,
                "crowd": 3, "peak": "11:00-14:00", "best_time": "08:00-10:00",
                "smart_tip": "Climb the Dibba's back stairway for the best photo of the Stepped Tank.",
                "entry_fee": 0,
            },
            {
                "name": "Lotus Mahal & Elephant Stables",
                "category": "palace, heritage, historic, monument, ruins",
                "description": "Indo-Islamic pavilion and the 11-domed royal elephant stables in the Zenana Enclosure.",
                "lat": 15.3193, "lon": 76.4713,
                "visit_hours": 1.25, "effort": 2, "walk_km": 1.2, "indoor": False,
                "crowd": 4, "peak": "11:00-15:00", "best_time": "08:30-10:00",
                "smart_tip": "Same ticket as Vittala Temple - keep it handy.",
                "entry_fee": 40,
            },
            {
                "name": "Queen's Bath",
                "category": "heritage, historic, palace, monument",
                "description": "Arched royal bathing hall with ornate balconies over a sunken pool.",
                "lat": 15.3160, "lon": 76.4708,
                "visit_hours": 0.5, "effort": 1, "walk_km": 0.3, "indoor": True,
                "crowd": 2, "peak": "12:00-14:00", "best_time": "Any time",
                "smart_tip": "Shaded and cool - ideal stop in the hottest part of the afternoon.",
                "entry_fee": 0,
            },
            {
                "name": "Archaeological Museum, Kamalapur",
                "category": "museum, archaeological, heritage, historic",
                "description": "Scale model of the entire ruined city plus sculptures and coins.",
                "lat": 15.3036, "lon": 76.4747,
                "visit_hours": 1.0, "effort": 1, "walk_km": 0.4, "indoor": True,
                "crowd": 1, "peak": "Rarely crowded", "best_time": "Day 1 - helps you understand the site",
                "smart_tip": "Closed Fridays. Visiting FIRST makes every ruin afterwards make sense.",
                "entry_fee": 10,
            },
            {
                "name": "Hampi Bazaar & Tungabhadra Coracle Ride",
                "category": "market, bazaar, river, boat, shopping, adventure",
                "description": "Ancient chariot street, then a round-basket coracle ride among the boulders.",
                "lat": 15.3360, "lon": 76.4620,
                "visit_hours": 1.5, "effort": 2, "walk_km": 1.0, "indoor": False,
                "crowd": 3, "peak": "16:00-18:00", "best_time": "07:30-09:30 (calm water)",
                "smart_tip": "Book the coracle at Kodandarama temple ghat, not the main ghat - longer ride, same price.",
                "entry_fee": 300,
            },
            {
                "name": "Anjanadri Hill (Hanuman's birthplace)",
                "category": "hill, temple, trek, adventure, religion",
                "description": "575 whitewashed steps to a temple with sweeping views of paddy fields and boulders.",
                "lat": 15.3530, "lon": 76.4440,
                "visit_hours": 2.0, "effort": 5, "walk_km": 1.6, "indoor": False,
                "crowd": 3, "peak": "16:30-18:30", "best_time": "06:00-08:00",
                "smart_tip": "Watch your snacks - the monkeys are expert thieves.",
                "entry_fee": 0,
            },
        ],
        "hotels": [
            {"name": "Gopi Guest House", "tier": "Budget", "area": "Hampi Bazaar", "price": 1200,
             "rating": 3.9, "lat": 15.3355, "lon": 76.4610, "highlight": "Rooftop cafe, walk to Virupaksha"},
            {"name": "KSTDC Hotel Mayura Bhuvaneshwari", "tier": "Budget", "area": "Kamalapur", "price": 2200,
             "rating": 3.7, "lat": 15.3040, "lon": 76.4760, "highlight": "Next to the museum, quiet"},
            {"name": "Clarks Inn Hampi", "tier": "Standard", "area": "Hosapete", "price": 3800,
             "rating": 4.1, "lat": 15.2700, "lon": 76.3950, "highlight": "Pool; near the railway station"},
            {"name": "Hyatt Place Hampi", "tier": "Standard", "area": "Hosapete", "price": 5200,
             "rating": 4.4, "lat": 15.2280, "lon": 76.4060, "highlight": "Modern comfort, 30 min drive"},
            {"name": "Evolve Back Hampi", "tier": "Premium", "area": "Kamalapur", "price": 22000,
             "rating": 4.8, "lat": 15.2960, "lon": 76.4870, "highlight": "Palace-style luxury, curated ruin tours"},
        ],
        "restaurants": [
            {"name": "The Mango Tree", "cuisine": "Thali & multi-cuisine", "must_try": "Banana-leaf thali",
             "price_for_two": 500, "veg": True, "lat": 15.3365, "lon": 76.4625, "tag": "Hampi institution"},
            {"name": "Gopi Rooftop Restaurant", "cuisine": "Israeli / Indian cafe", "must_try": "Shakshuka & lemon-mint",
             "price_for_two": 450, "veg": True, "lat": 15.3355, "lon": 76.4610, "tag": "Sunset views"},
            {"name": "Kamalapur Darshini", "cuisine": "North-Karnataka tiffin", "must_try": "Jolada rotti meals",
             "price_for_two": 200, "veg": True, "lat": 15.3040, "lon": 76.4750, "tag": "Budget local"},
            {"name": "Hampi Bazaar fruit & lassi stalls", "cuisine": "Street snacks", "must_try": "Banana lassi",
             "price_for_two": 120, "veg": True, "lat": 15.3360, "lon": 76.4630, "tag": "Quick refuel"},
        ],
        "hospitals": [
            {"name": "Kamalapur Community Health Centre", "lat": 15.3033, "lon": 76.4757},
            {"name": "Government District Hospital, Hosapete", "lat": 15.2671, "lon": 76.3915},
        ],
        "tips": [
            "Hampi is HOT and shade-less: plan monuments before 11:00 and after 16:00.",
            "One ₹40 ticket covers Vittala Temple, Lotus Mahal and the Elephant Stables on the same day.",
            "Rent a bicycle or e-bike in Hampi Bazaar (₹150-400/day) - the sites are 2-5 km apart.",
            "Very few ATMs: carry cash for coracles, autos and small eateries.",
        ],
    },

    # ============ MADIKERI / COORG ============
    "Madikeri": {
        "tagline": "Scotland of India: coffee estates, mist and waterfalls",
        "best_season": "October - March (monsoon Jun-Sep is lush but leech-y and slippery)",
        "attractions": [
            {
                "name": "Abbey Falls",
                "category": "waterfall, nature, forest, natural",
                "description": "70 ft waterfall reached through coffee and spice plantations.",
                "lat": 12.4560, "lon": 75.7180,
                "visit_hours": 1.0, "effort": 3, "walk_km": 1.2, "indoor": False,
                "crowd": 4, "peak": "11:00-15:00, weekends", "best_time": "08:00-09:30",
                "smart_tip": "Skip the selfie queue on the hanging bridge - the best view is from the lower steps on the right.",
                "entry_fee": 25,
            },
            {
                "name": "Raja's Seat",
                "category": "garden, hill, nature, viewpoint, heritage",
                "description": "Kings' sunset garden with views over misty valleys.",
                "lat": 12.4207, "lon": 75.7350,
                "visit_hours": 0.75, "effort": 1, "walk_km": 0.5, "indoor": False,
                "crowd": 4, "peak": "17:00-18:30 (sunset)", "best_time": "06:30 for mist-filled valleys",
                "smart_tip": "Morning fog rolling through the valley is far more magical than the crowded sunset.",
                "entry_fee": 10,
            },
            {
                "name": "Madikeri Fort & Museum",
                "category": "fort, historic, heritage, museum",
                "description": "17th-century fort with a palace, church-turned-museum and life-size elephant statues.",
                "lat": 12.4210, "lon": 75.7390,
                "visit_hours": 0.75, "effort": 1, "walk_km": 0.6, "indoor": True,
                "crowd": 2, "peak": "Rarely crowded", "best_time": "Any time",
                "smart_tip": "Good rainy-day backup, five minutes from Raja's Seat.",
                "entry_fee": 0,
            },
            {
                "name": "Omkareshwara Temple",
                "category": "temple, heritage, historic, religion",
                "description": "1820 temple blending Islamic domes with Kerala-style architecture, set around a tank.",
                "lat": 12.4231, "lon": 75.7370,
                "visit_hours": 0.5, "effort": 1, "walk_km": 0.3, "indoor": True,
                "crowd": 2, "peak": "07:00-09:00 (pooja)", "best_time": "10:00-12:00",
                "smart_tip": "Feed the fish in the temple tank - locals believe it brings luck.",
                "entry_fee": 0,
            },
            {
                "name": "Mandalpatti Viewpoint",
                "category": "mountain, hill, trek, adventure, nature, viewpoint",
                "description": "Grassland peak above the clouds, reached by a bumpy jeep track.",
                "lat": 12.5300, "lon": 75.6560,
                "visit_hours": 2.5, "effort": 4, "walk_km": 2.0, "indoor": False,
                "crowd": 3, "peak": "09:00-12:00", "best_time": "06:00 sunrise jeep",
                "smart_tip": "Book a shared jeep from Madikeri (~₹2,500/jeep) - private cars can't do the last 4 km.",
                "entry_fee": 50,
            },
            {
                "name": "Dubare Elephant Camp",
                "category": "wildlife, river, forest, nature, sanctuary",
                "description": "River-island camp where you watch (and help) mahouts bathe elephants.",
                "lat": 12.3681, "lon": 75.9022,
                "visit_hours": 2.0, "effort": 3, "walk_km": 1.5, "indoor": False,
                "crowd": 4, "peak": "10:00-12:00", "best_time": "08:30-09:30 (bathing time)",
                "smart_tip": "Bathing happens only in the morning - arrive late and you'll just see elephants eating.",
                "entry_fee": 100,
            },
            {
                "name": "Namdroling Monastery (Golden Temple)",
                "category": "monastery, heritage, religion, temple, culture",
                "description": "Golden 18 m Buddha statues in Bylakuppe, India's 2nd-largest Tibetan settlement.",
                "lat": 12.4308, "lon": 76.0938,
                "visit_hours": 1.25, "effort": 1, "walk_km": 0.8, "indoor": True,
                "crowd": 3, "peak": "12:00-15:00", "best_time": "Evening chant ~17:00",
                "smart_tip": "Have momos and butter tea at the Tibetan cafes right outside the gate.",
                "entry_fee": 0,
            },
            {
                "name": "Nisargadhama Bamboo Forest",
                "category": "forest, river, nature, island, wildlife",
                "description": "River island reached by a hanging bridge, with bamboo groves and deer park.",
                "lat": 12.4900, "lon": 75.9590,
                "visit_hours": 1.25, "effort": 2, "walk_km": 2.0, "indoor": False,
                "crowd": 3, "peak": "11:00-15:00", "best_time": "09:00-10:30",
                "smart_tip": "Combine with Dubare and the Golden Temple - all three sit on the Kushalnagar side.",
                "entry_fee": 30,
            },
            {
                "name": "Coffee Plantation Walk",
                "category": "nature, forest, estate, garden, coffee",
                "description": "Guided estate walk: coffee, pepper vines and a fresh filter-coffee tasting.",
                "lat": 12.4400, "lon": 75.7200,
                "visit_hours": 1.5, "effort": 2, "walk_km": 2.5, "indoor": False,
                "crowd": 1, "peak": "Rarely crowded", "best_time": "Nov-Feb (harvest season)",
                "smart_tip": "Homestays often include this free - ask your host before paying for a tour.",
                "entry_fee": 300,
            },
        ],
        "hotels": [
            {"name": "Coffee-estate homestay (Galibeedu Rd)", "tier": "Budget", "area": "Galibeedu", "price": 1800,
             "rating": 4.5, "lat": 12.4350, "lon": 75.7000, "highlight": "Home-cooked Kodava food included"},
            {"name": "KSTDC Hotel Mayura Valley View", "tier": "Budget", "area": "Near Raja's Seat", "price": 2500,
             "rating": 3.8, "lat": 12.4195, "lon": 75.7340, "highlight": "Valley-view rooms, walk to Raja's Seat"},
            {"name": "Hotel Coorg International", "tier": "Standard", "area": "Convent Rd", "price": 3500,
             "rating": 4.0, "lat": 12.4280, "lon": 75.7330, "highlight": "Central, easy parking"},
            {"name": "Club Mahindra Madikeri", "tier": "Premium", "area": "Galibeedu", "price": 9000,
             "rating": 4.3, "lat": 12.4380, "lon": 75.7050, "highlight": "Family resort, pool with valley view"},
            {"name": "Taj Madikeri Resort & Spa", "tier": "Premium", "area": "Galibeedu", "price": 18000,
             "rating": 4.7, "lat": 12.4420, "lon": 75.6900, "highlight": "Rainforest luxury, infinity pool"},
        ],
        "restaurants": [
            {"name": "Raintree Restaurant", "cuisine": "Kodava (Coorg)", "must_try": "Pandi curry & kadambuttu",
             "price_for_two": 700, "veg": False, "lat": 12.4250, "lon": 75.7360, "tag": "Authentic Coorg"},
            {"name": "Coorg Cuisinette", "cuisine": "Kodava home-style", "must_try": "Bamboo-shoot curry",
             "price_for_two": 600, "veg": False, "lat": 12.4240, "lon": 75.7400, "tag": "Local favourite"},
            {"name": "Hotel Udupi Krishna", "cuisine": "Udupi vegetarian", "must_try": "Neer dosa & filter coffee",
             "price_for_two": 250, "veg": True, "lat": 12.4245, "lon": 75.7385, "tag": "Budget & quick"},
            {"name": "Bylakuppe Tibetan cafes", "cuisine": "Tibetan", "must_try": "Momos & thukpa",
             "price_for_two": 300, "veg": False, "lat": 12.4305, "lon": 76.0930, "tag": "Near Golden Temple"},
        ],
        "hospitals": [
            {"name": "District Hospital, Madikeri", "lat": 12.4239, "lon": 75.7387},
            {"name": "Kushalnagar Government Hospital", "lat": 12.4570, "lon": 75.9600},
        ],
        "tips": [
            "Ghat roads are foggy after 18:00 - plan to reach your stay before dark.",
            "Carry a light rain jacket even in winter; mist can turn to drizzle quickly.",
            "Buy coffee and homemade wines from estate outlets, not highway shops.",
            "Mobile signal drops in plantations - download offline maps before leaving town.",
        ],
    },

    # ============ GOKARNA ============
    "Gokarna": {
        "tagline": "Temple town meets five crescent beaches",
        "best_season": "October - March",
        "attractions": [
            {
                "name": "Mahabaleshwar Temple",
                "category": "temple, heritage, historic, religion, ancient",
                "description": "4th-century Shiva temple holding the Atmalinga; dhoti/saree dress code.",
                "lat": 14.5430, "lon": 74.3170,
                "visit_hours": 1.0, "effort": 1, "walk_km": 0.5, "indoor": True,
                "crowd": 4, "peak": "08:00-12:00 & festivals", "best_time": "06:00 or 17:00",
                "smart_tip": "Men must remove shirts inside; carry a dhoti or rent one outside.",
                "entry_fee": 0,
            },
            {
                "name": "Om Beach",
                "category": "beach, coast, seaside, nature",
                "description": "Twin-crescent beach shaped like the Om symbol, with water sports.",
                "lat": 14.5195, "lon": 74.3170,
                "visit_hours": 2.0, "effort": 2, "walk_km": 1.5, "indoor": False,
                "crowd": 4, "peak": "15:00-18:30", "best_time": "07:00-10:00",
                "smart_tip": "Swim only in the flagged zone - rip currents are real here.",
                "entry_fee": 0,
            },
            {
                "name": "Kudle Beach",
                "category": "beach, coast, seaside, nature",
                "description": "Laid-back beach with cafes, yoga shacks and gentle sunsets.",
                "lat": 14.5268, "lon": 74.3150,
                "visit_hours": 1.5, "effort": 2, "walk_km": 1.0, "indoor": False,
                "crowd": 3, "peak": "17:00-19:00", "best_time": "Morning swim 08:00",
                "smart_tip": "Watch the sunset from the cliff path above Kudle - same view, no crowd.",
                "entry_fee": 0,
            },
            {
                "name": "Half Moon & Paradise Beach Cliff Trek",
                "category": "beach, trek, adventure, hiking, coast",
                "description": "Rocky coastal trail past secluded coves; boat back if tired.",
                "lat": 14.5115, "lon": 74.3170,
                "visit_hours": 3.0, "effort": 5, "walk_km": 6.0, "indoor": False,
                "crowd": 2, "peak": "11:00-15:00 (heat)", "best_time": "Start 07:00",
                "smart_tip": "Hike out, boat back (~₹300/person from Paradise to Om beach).",
                "entry_fee": 0,
            },
            {
                "name": "Gokarna Main Beach",
                "category": "beach, coast, religion, seaside",
                "description": "Pilgrims' beach beside the temple town, with chariot street close by.",
                "lat": 14.5470, "lon": 74.3150,
                "visit_hours": 0.75, "effort": 1, "walk_km": 0.8, "indoor": False,
                "crowd": 3, "peak": "17:00-19:00", "best_time": "Sunrise",
                "smart_tip": "Pair with Car Street's old houses and a Prema Restaurant gadbad ice cream.",
                "entry_fee": 0,
            },
            {
                "name": "Mirjan Fort",
                "category": "fort, historic, heritage, monument, ruins",
                "description": "Moss-covered 16th-century laterite fort with moats and secret tunnels.",
                "lat": 14.4870, "lon": 74.4200,
                "visit_hours": 1.0, "effort": 2, "walk_km": 1.0, "indoor": False,
                "crowd": 1, "peak": "Rarely crowded", "best_time": "Monsoon / early morning",
                "smart_tip": "Most visitors skip this - stunning in monsoon green and totally quiet.",
                "entry_fee": 25,
            },
        ],
        "hotels": [
            {"name": "Zostel Gokarna", "tier": "Budget", "area": "Kudle Beach Rd", "price": 1400,
             "rating": 4.4, "lat": 14.5300, "lon": 74.3160, "highlight": "Social hostel with private rooms"},
            {"name": "Namaste Cafe Cottages", "tier": "Budget", "area": "Om Beach", "price": 2000,
             "rating": 4.0, "lat": 14.5200, "lon": 74.3175, "highlight": "Sleep steps from the sand"},
            {"name": "Kudle Beach View Resort", "tier": "Standard", "area": "Kudle cliff", "price": 4500,
             "rating": 4.2, "lat": 14.5275, "lon": 74.3170, "highlight": "Infinity pool over the sea"},
            {"name": "SwaSwara", "tier": "Premium", "area": "Om Beach", "price": 16000,
             "rating": 4.7, "lat": 14.5180, "lon": 74.3200, "highlight": "Ayurveda & yoga retreat"},
        ],
        "restaurants": [
            {"name": "Prema Restaurant", "cuisine": "Coastal veg & sweets", "must_try": "Gadbad ice cream",
             "price_for_two": 250, "veg": True, "lat": 14.5435, "lon": 74.3165, "tag": "Temple-town classic"},
            {"name": "Namaste Cafe", "cuisine": "Beach cafe", "must_try": "Fish thali & sunset shake",
             "price_for_two": 600, "veg": False, "lat": 14.5200, "lon": 74.3175, "tag": "On Om Beach"},
            {"name": "Pai Restaurant", "cuisine": "Udupi vegetarian", "must_try": "Goli baje & masala dosa",
             "price_for_two": 200, "veg": True, "lat": 14.5440, "lon": 74.3180, "tag": "Budget & quick"},
        ],
        "hospitals": [
            {"name": "Gokarna Primary Health Centre", "lat": 14.5440, "lon": 74.3190},
            {"name": "Kumta Taluk Hospital", "lat": 14.4260, "lon": 74.4180},
        ],
        "tips": [
            "Beaches have no lifeguards outside Om Beach - never swim after dark.",
            "Carry cash: card machines fail often at beach shacks.",
            "Respect the temple dress code in town; beachwear only on beaches.",
            "Autos to Om Beach cost ~₹200; sharing with other travellers halves it.",
        ],
    },
}

# Generic tips used when a destination has no curated guide.
GENERIC_TIPS = [
    "Start sightseeing by 08:30 - Karnataka's monuments are coolest and quietest early.",
    "Carry small cash for parking, temples and autos; UPI usually works in towns.",
    "Dress modestly for temples; many require removing footwear.",
    "Download offline maps - signal drops on ghat roads and in forests.",
]

# Default fuel prices (₹/litre, Bengaluru, approximate) used when the
# live fuel API is unavailable.
DEFAULT_FUEL_PRICES = {
    "petrol": 102.9,
    "diesel": 88.9,
}

# Emergency numbers valid anywhere in India.
EMERGENCY_NUMBERS = [
    ("112", "All emergencies (police, fire, ambulance)"),
    ("108", "Ambulance"),
    ("1091", "Women's helpline"),
    ("1363", "Tourist helpline (India Tourism)"),
]


# ----------------------------------
# PRESET DEMO TRIPS
# ----------------------------------

DEMO_PRESETS = {
    "👑 Royal Mysuru Weekend": {
        "starting_point": "Bengaluru",
        "destination": "Mysuru",
        "budget": 18000,
        "people": 2,
        "days": 2,
        "interests": "Historical Places",
        "transport_mode": "Car",
        "vehicle_mileage": 18.0,
        "fuel_type": "petrol",
        "pitch": "Palaces, silk and Mysore pak - a classic heritage road trip.",
    },
    "🏛️ Hampi Ruins Expedition": {
        "starting_point": "Bengaluru",
        "destination": "Hampi",
        "budget": 30000,
        "people": 4,
        "days": 3,
        "interests": "Mixed",
        "transport_mode": "Train",
        "vehicle_mileage": None,
        "fuel_type": "petrol",
        "pitch": "UNESCO ruins, boulder sunrises and a coracle ride - packed on purpose to show the Fatigue Index.",
    },
    "☕ Coorg Coffee & Waterfalls": {
        "starting_point": "Mangaluru",
        "destination": "Madikeri",
        "budget": 6000,
        "people": 2,
        "days": 2,
        "interests": "Nature",
        "transport_mode": "Bike",
        "vehicle_mileage": 40.0,
        "fuel_type": "petrol",
        "pitch": "Misty hills on a tight budget - watch the Budget Leak detector work.",
    },
}
