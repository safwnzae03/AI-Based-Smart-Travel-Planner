# AI-Based Smart Travel Planner (Karnataka)

A Streamlit app that plans Karnataka trips **like a local**, going beyond a map search:

| Feature | What it does |
|---|---|
| **Trip Fatigue & Pacing Index** | Scores each day 0-100 from effort, walking, midday heat and transit, flags overpacked days and offers one-click fixes (auto-rebalance, relaxed pace, add a day). |
| **Crowd & Tourist-Trap Radar** | Compares your arrival time with each place's peak-crowd window, suggests better timing and quiet alternatives. |
| **What-If Pivot Controls** | Budget squeeze/boost, rain forecast, pace, crowd-dodging and veg-only food. Everything updates instantly with no API calls. |
| **Stays & Eats** | Hotel picks in the tier your budget allows, plus saver/splurge swaps. Restaurants are ranked by local fame and price fit. |
| **Budget Planner** | Expense breakdown, the same trip costed by every transport mode, and a budget-leak detector. |
| **Network Coverage Forecast** | Flags low-signal stops (waterfalls, plantations, cliff treks), shows signal per day, an offline-prep checklist, and a live check of your own connection. |
| **Micro-Briefings & SOS** | Local practicalities, emergency numbers, and nearby hospitals via destination, device GPS or manual coordinates. |

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Click a **Demo Trip** in the sidebar for an instant showcase.

## API keys (optional)

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and add your keys
(or set them as environment variables / in a `.env` file). **Without keys the app still
works** in *Demo / Fallback Mode* using curated offline data for Mysuru, Hampi,
Madikeri (Coorg) and Gokarna.

## Demo-proof design

Every external call (Geoapify, OSRM, APIMitra, Wikimedia) has a short timeout and a
fallback. The badge at the top shows **LIVE**, **HYBRID** or **DEMO / FALLBACK**, and
chips show the source of each data type. Turn on **Demo Mode** in the sidebar before
presenting on unreliable Wi-Fi.

## Files

| File | Role |
|---|---|
| `app.py` | UI: sidebar, form, What-If controls, tabs |
| `places_finder.py` | Geocoding, attractions, hotels, restaurants (live → offline fallback) |
| `recommender.py` | Interest scoring for places, hotel & restaurant ranking |
| `itinerary.py` | Day-by-day schedule, pace, rain/crowd ordering, auto-rebalance |
| `insights.py` | Fatigue Index, Crowd Radar, Network Coverage Forecast, budget leaks, What-If notes |
| `network_check.py` | Live browser check of the traveller's own connection (online / 4G / 3G) |
| `budget_planner.py` | Distance, fuel price, cost estimate, transport comparison |
| `safety_assistance.py` | Nearby hospitals + emergency numbers |
| `gps_test.py` | Browser GPS helpers (also runs standalone: `streamlit run gps_test.py`) |
| `demo_data.py` | Curated offline data + 3 preset demo trips |
| `config.py` | Safe API-key lookup (secrets → env → .env) |
| `ui.py` | CSS theme and card/KPI helpers |

*All prices and timings are estimates. Verify before booking.*

## Android app

The `android/` folder is a small Android app that opens the hosted planner
full-screen, with its own icon, splash screen, offline screen and GPS support.

1. Deploy the planner on [Streamlit Community Cloud](https://share.streamlit.io)
   (main file `app.py`). Put `GEOAPIFY_API_KEY` in the app's **Secrets**, never in the repo.
2. Put the app's web address in `appUrl` in `android/gradle.properties`
   (default: `https://karnataka-trip-planner.streamlit.app`).
3. GitHub Actions (**Build Android app**) builds the APK on every push to `android/`.
   You can also run it by hand from the Actions tab and type a different web address.
   Download `SmartTravelPlanner-apk` from the run's **Artifacts** and install it on the phone.
